#!/usr/bin/env python3
"""Peta workspace Muse: indeks kecil untuk navigasi, bukan pengganti sumber.

Prinsip:
- Query mengembalikan potongan relevan + path:baris, bukan seluruh file.
- Sebelum query, file sumber yang berubah diindeks ulang (incremental),
  jadi peta tidak diam-diam basi.
- Kode diindeks lokal dari simbol/import saja; tidak ada model yang
  membaca ulang dokumen/gambar, dan tidak ada data yang keluar mesin.
- Baris yang tampak seperti rahasia tidak disimpan di indeks.
- Peta adalah daftar isi. Untuk edit/keputusan/klaim, buka sumber aslinya.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HOME = Path.home()
ROOT = Path(__file__).resolve().parent
INDEX_PATH = ROOT / "index.json"
VERSION = 5  # mode konsistensi: ketepatan ingatan di atas hemat kuota

STOP = set(
    "yang dan di ke dari untuk dengan adalah ini itu atau tidak ada pada "
    "the a an and or of to in for with is are be as at by it this that".split()
)
TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_.\-]*")
SECRET_RE = re.compile(
    r"(?i)(password|passwd|api[_-]?key|secret|private[_-]?key|access[_-]?token|"
    r"refresh[_-]?token|seed phrase|mnemonic)\s*[:=]\s*\S+"
)
LONG_TOKEN_RE = re.compile(r"\b[A-Za-z0-9_\-]{40,}\b")
PATH_RE = re.compile(r"(?:~?/[\w.\-]+(?:/[\w.\-]+)+|[\w.\-]+/[\w.\-/]+)")
URL_RE = re.compile(r"https?://[^\s)>\]\"']+")

EXCLUDE_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", ".venv-rembg",
    "muse2gate-venv", "muse2gate-data", ".hatch-browser", "agents",
    "imagine_media", "voices", "browser_downloads", "self_improvement",
    "scheduler", "cron.d", "proactivity", "space-deps", "space-inspections",
    "android-toolchain", "your_files", "goals", "custom-skills",
    "custom-connectors", "tools",
}
CODE_EXT = {".py", ".js", ".ts", ".tsx", ".jsx", ".kt", ".java", ".html"}
MAX_BYTES = 2_000_000


def rel(p: Path) -> str:
    try:
        return "~/" + str(p.relative_to(HOME))
    except ValueError:
        return str(p)


def clean_line(line: str) -> str:
    if SECRET_RE.search(line):
        return ""
    return LONG_TOKEN_RE.sub("[token-disembunyikan]", line).strip()


def tokens(text: str) -> list[str]:
    out = []
    for t in TOKEN_RE.findall(text.lower()):
        t = t.strip(".-")
        if t and t not in STOP:
            out.append(t)
            # pecah snake/kebab agar "zero-trace" ketemu query "zero trace"
            for part in re.split(r"[_\-.]", t):
                if part and part not in STOP and part != t:
                    out.append(part)
    return out


def discover() -> list[tuple[Path, str]]:
    """(path, kind) untuk semua sumber yang diindeks."""
    found: dict[Path, str] = {}

    def add(p: Path, kind: str):
        if p.is_file() and p.stat().st_size <= MAX_BYTES:
            found[p.resolve()] = kind

    add(HOME / "MEMORY.md", "memory")
    add(HOME / "AGENTS.md", "memory")
    for p in sorted((HOME / "memory/topics").glob("*.md")):
        add(p, "topic")
    for p in sorted((HOME / "workspace/goals").glob("*/GOAL.md")):
        add(p, "goal")
    for p in sorted((HOME / "workspace/custom-skills").glob("*/SKILL.md")):
        add(p, "skill")

    ws = HOME / "workspace"
    for top in sorted(ws.iterdir()):
        if not top.is_dir() or top.name in EXCLUDE_DIRS or top.name.startswith("."):
            continue
        for dirpath, dirnames, filenames in os.walk(top):
            dirnames[:] = [
                d for d in dirnames
                if d not in EXCLUDE_DIRS and not d.startswith(".")
                and "venv" not in d and d != "node_modules"
            ]
            depth = len(Path(dirpath).relative_to(top).parts)
            if depth > 4:
                dirnames[:] = []
                continue
            for name in filenames:
                p = Path(dirpath) / name
                suffix = p.suffix.lower()
                if suffix == ".md" and depth <= 2:
                    add(p, "project-doc")
                elif suffix in CODE_EXT:
                    add(p, "code")
    return sorted(found.items(), key=lambda kv: str(kv[0]))


def refs_in(text: str) -> list[str]:
    refs = []
    for m in URL_RE.findall(text):
        refs.append(m.rstrip(".,"))
    for m in PATH_RE.findall(text):
        m = m.rstrip(".,)")
        # hanya path yang meyakinkan, bukan frasa "menang/kalah"
        if m.startswith(("~/", "/")) or re.search(
            r"\.(md|py|js|ts|tsx|kt|java|html|json|apk|zip)$", m
        ) or m.split("/")[0] in {"workspace", "memory", "goals"}:
            refs.append(m)
    seen, out = set(), []
    for r in refs:
        if r not in seen and len(r) < 160:
            seen.add(r)
            out.append(r)
    return out[:8]


def chunk_markdown(path: Path, kind: str, text: str) -> list[dict]:
    lines = text.splitlines()
    title = path.stem
    for line in lines[:10]:
        if line.startswith("# "):
            title = line[2:].strip()
            break
    chunks = []
    heading = title
    start = 1
    buf: list[str] = []

    def flush(end: int):
        # Unit semantik: tiap bullet tingkat-atas adalah satu fakta/keputusan,
        # jangan dicampur dengan bullet proyek lain dalam section yang sama.
        # Ini kunci konsistensi: status Relic tidak tenggelam di section Games.
        units: list[tuple[int, list[str]]] = []
        cur_start, cur = start, []
        for off, raw in enumerate(buf):
            if re.match(r"^- ", raw) and cur and len("\n".join(cur)) > 40:
                units.append((cur_start, cur))
                cur_start, cur = start + off, [raw]
            else:
                cur.append(raw)
        if cur:
            units.append((cur_start, cur))
        for ustart, ulines in units:
            body = "\n".join(
                x for x in (clean_line(b) for b in ulines) if x
            ).strip()
            if len(body) < 40:
                continue
            pieces, piece = [], ""
            for para in body.split("\n"):
                if len(piece) + len(para) > 1400 and piece:
                    pieces.append(piece)
                    piece = para
                else:
                    piece = f"{piece}\n{para}" if piece else para
            if piece:
                pieces.append(piece)
            for piece in pieces:
                chunks.append({
                    "path": rel(path), "kind": kind, "title": title,
                    "heading": heading, "start": ustart,
                    "end": ustart + len(ulines) - 1,
                    "text": piece, "refs": refs_in(piece),
                })

    for i, line in enumerate(lines, 1):
        if re.match(r"^#{1,3}\s", line) and buf:
            flush(i - 1)
            heading = line.lstrip("#").strip()
            start = i
            buf = [line]
        else:
            if re.match(r"^#{1,3}\s", line):
                heading = line.lstrip("#").strip()
                start = i
            buf.append(line)
    flush(len(lines))
    return chunks


def code_symbols(path: Path, text: str) -> tuple[list[str], list[str]]:
    symbols, imports = [], []
    suffix = path.suffix.lower()
    if suffix == ".py":
        try:
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    symbols.append(f"{node.name}@{node.lineno}")
                elif isinstance(node, ast.Import):
                    imports += [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.append(node.module)
        except SyntaxError:
            pass
    if not symbols:
        for i, line in enumerate(text.splitlines(), 1):
            m = re.search(
                r"(?:function|class|fun|def)\s+([A-Za-z_$][\w$]*)|"
                r"(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(",
                line,
            )
            if m:
                symbols.append(f"{m.group(1) or m.group(2)}@{i}")
            m2 = re.search(r"""(?:from|import|require\()\s*['"]([^'"]+)['"]""", line)
            if m2:
                imports.append(m2.group(1))
            m3 = re.match(r"\s*import\s+([\w.]+)", line)
            if m3 and suffix in {".kt", ".java"}:
                imports.append(m3.group(1))
    return symbols[:120], sorted(set(imports))[:60]


def chunk_code(path: Path, text: str) -> list[dict]:
    symbols, imports = code_symbols(path, text)
    head = []
    for line in text.splitlines()[:25]:
        c = clean_line(line)
        if c and not c.startswith(("<!", "<html", "<head", "<meta", "<link")):
            head.append(c)
        if len(" ".join(head)) > 400:
            break
    title = path.name
    m = re.search(r"<title>([^<]+)</title>", text, re.I)
    if m:
        title = m.group(1).strip()
    body = (
        f"File kode {path.name}. Simbol: {', '.join(symbols) or '-'}. "
        f"Import: {', '.join(imports) or '-'}. Awal file: {' '.join(head)[:400]}"
    )
    return [{
        "path": rel(path), "kind": "code", "title": title,
        "heading": path.name, "start": 1,
        "end": text.count("\n") + 1, "text": body,
        "refs": imports[:8], "symbols": symbols,
    }]


def index_one(path: Path, kind: str) -> tuple[dict, list[dict]]:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="ignore")
    meta = {
        "kind": kind,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "mtime": path.stat().st_mtime,
        "size": len(raw),
    }
    chunks = chunk_code(path, text) if kind == "code" else chunk_markdown(path, kind, text)
    for c in chunks:
        c["mtime"] = meta["mtime"]
        # heading section tidak masuk TF: bullet di bawah heading besar
        # tidak boleh mewarisi semua kata heading-nya
        c["tf"] = dict(Counter(tokens(f"{c['title']} {c['path']} {c['text']}")))
    return meta, chunks


def build() -> dict:
    t0 = time.time()
    sources, chunks = {}, []
    for path, kind in discover():
        try:
            meta, cs = index_one(path, kind)
        except OSError:
            continue
        sources[rel(path)] = meta
        chunks.extend(cs)
    df = Counter()
    for c in chunks:
        df.update(c["tf"].keys())
    index = {
        "version": VERSION, "built_at": time.time(),
        "sources": sources, "chunks": chunks, "df": dict(df),
        "build_seconds": round(time.time() - t0, 2),
    }
    INDEX_PATH.write_text(json.dumps(index, ensure_ascii=False))
    return index


def load() -> dict:
    if not INDEX_PATH.exists():
        return build()
    try:
        idx = json.loads(INDEX_PATH.read_text())
        if idx.get("version") != VERSION:
            return build()
        return idx
    except (json.JSONDecodeError, OSError):
        return build()


def refresh(idx: dict) -> tuple[dict, int]:
    """Indeks ulang hanya sumber yang berubah/baru/hilang."""
    current = {rel(p): (p, k) for p, k in discover()}
    old = idx["sources"]
    changed = []
    for name, (path, kind) in current.items():
        meta = old.get(name)
        st = path.stat()
        if meta is None or meta["mtime"] != st.st_mtime or meta["size"] != st.st_size:
            changed.append(name)
    removed = [n for n in old if n not in current]
    if not changed and not removed:
        return idx, 0
    drop = set(changed) | set(removed)
    chunks = [c for c in idx["chunks"] if c["path"] not in drop]
    sources = {n: m for n, m in old.items() if n not in drop}
    for name in changed:
        path, kind = current[name]
        try:
            meta, cs = index_one(path, kind)
        except OSError:
            continue
        sources[name] = meta
        chunks.extend(cs)
    df = Counter()
    for c in chunks:
        df.update(c["tf"].keys())
    idx.update({"sources": sources, "chunks": chunks, "df": dict(df),
                "built_at": time.time()})
    INDEX_PATH.write_text(json.dumps(idx, ensure_ascii=False))
    return idx, len(changed) + len(removed)


# Presedensi kanonik untuk fakta/status/aturan: ringkasan memori terkini
# menang atas detail, detail menang atas goal, goal atas dokumen proyek lama.
# Untuk implementasi kode, file kode tetap sumber aslinya.
KIND_BOOST = {"memory": 2.0, "topic": 1.6, "goal": 1.1, "skill": 1.15,
              "project-doc": 0.75, "code": 0.85}
# Sinonim ID<->EN untuk istilah status yang sering beda bahasa antarfile
SYNONYMS = {
    "terbaru": ["latest", "current", "sekarang", "v"],
    "versi": ["v", "version"],
    "sekarang": ["current", "latest", "now"],
    "status": ["state", "kondisi"],
    "terjadwal": ["scheduled", "jadwal", "schedule"],
    "jadwal": ["scheduled", "schedule"],
    "tutup": ["closed", "ditutup"],
    "ditutup": ["closed", "tutup"],
    "asisten": ["assistant"],
    "jaga": ["guards", "guarding", "menjaga"],
    "berhenti": ["stopped", "stop"],
    "skip": ["closed", "ditutup", "unsuitable"],
    "utama": ["main"],
    "akun": ["account"],
    "jam": ["12:30", "18:30", "wib"],
    "janji": ["promise"],
    "malam": ["tonight"],
    "tayang": ["airs", "scheduled"],
    "dibangunkan": ["wakes", "wake", "membangunkan"],
    "transparan": ["transparent", "png"],
    "boleh": ["never", "only"],
    "teruji": ["tested", "untested", "verified"],
    "connect": ["connecting", "connection"],
}
KIND_LABEL = {"memory": "KANONIK", "topic": "DETAIL", "goal": "GOAL",
              "skill": "SKILL", "project-doc": "DOK-PROYEK", "code": "KODE"}
STALE_MARK = re.compile(
    r"(?i)\b(superseded|digantikan|replaced by|stopped|dihentikan|"
    r"do not reopen|jangan dibuka lagi|closed|ditutup|skip aja)\b"
)


def chunk_date(text: str, heading: str = ""):
    """Tanggal isi yang tegas: dari heading atau awal potongan saja.

    Tanggal yang cuma disebut di tengah paragraf panjang tidak boleh
    membuat arsip lama tampak baru. Jadwal masa depan diabaikan.
    """
    import datetime as _dt
    today = _dt.date.today()
    for scope in (text[:280], heading):
        for y, mo, d in re.findall(r"(20\d\d)-(\d\d)-(\d\d)", scope):
            try:
                dt = _dt.date(int(y), int(mo), int(d))
            except ValueError:
                continue
            if dt <= today:
                return dt
    return None


def query(idx: dict, q: str, limit: int, budget: int) -> str:
    """Pertanyaan multi-aspek dipecah per klausa.

    Satu query gabungan mengencerkan peringkat: aspek yang kata-katanya
    paling umum menang dan aspek lain tenggelam. Tiap klausa dicari
    sendiri, hasilnya digabung per aspek.
    """
    clauses = [c.strip(" ?") for c in re.split(r",|\?|\blalu\b", q) if c.strip(" ?")]
    clauses = [c for c in clauses if len(tokens(c)) >= 3]
    if len(clauses) >= 2:
        parts = [f"Pertanyaan multi-aspek ({len(clauses)} aspek), dicari per aspek:"]
        for clause in clauses:
            parts.append("\n### Aspek: " + clause)
            parts.append(query_single(idx, clause, 3, max(2800, budget // len(clauses))))
        return "\n".join(parts)
    return query_single(idx, q, limit, budget)


def query_single(idx: dict, q: str, limit: int, budget: int) -> str:
    q_tokens = tokens(q)
    if not q_tokens:
        return "Query kosong."
    n = max(len(idx["chunks"]), 1)
    df = idx["df"]
    phrase = q.lower().strip()
    # ekspansi sinonim berbobot lebih rendah dari kata asli query
    weighted: dict[str, float] = {}
    for t in q_tokens:
        weighted[t] = max(weighted.get(t, 0), 1.0)
        for syn in SYNONYMS.get(t, []):
            for st in tokens(syn):
                weighted[st] = max(weighted.get(st, 0), 0.55)
    scored = []
    for c in idx["chunks"]:
        score = 0.0
        covered = 0
        heading_tokens = set(tokens(c["title"] + " " + c["heading"] + " " + c["path"]))
        for t, w in weighted.items():
            tf = c["tf"].get(t, 0)
            if tf:
                idf = math.log(1 + n / (1 + df.get(t, 0)))
                score += w * (1 + math.log(tf)) * idf
                if t in heading_tokens:
                    score += w * 0.8 * idf
        for t in set(q_tokens):
            if t in c["tf"] or any(s in c["tf"] for s in SYNONYMS.get(t, [])):
                covered += 1
        if phrase and phrase in (c["title"] + " " + c["heading"]).lower():
            score += 4.0
        elif phrase and phrase in c["text"].lower():
            score += 2.0
        if score:
            # normalisasi panjang (gaya BM25): dokumen panjang yang
            # mengulang kata umum tidak boleh mengalahkan fakta ringkas
            clen = max(sum(c["tf"].values()), 1)
            score /= (clen / 80) ** 0.35 if clen > 80 else 1.0
            # cakupan kata query: potongan yang menjawab semua aspek menang
            score *= 0.45 + 0.55 * (covered / max(len(set(q_tokens)), 1))
        if score:
            # angka/tanggal persis di query adalah jangkar ketepatan:
            # potongan yang memuatnya naik kuat, yang tidak turun
            numeric = [t for t in q_tokens if any(ch.isdigit() for ch in t)]
            if numeric:
                if any(t in c["tf"] for t in numeric):
                    score *= 1.8
                else:
                    score *= 0.65
            age_days = max(0.0, (time.time() - c.get("mtime", 0)) / 86400)
            fresh = 1.3 if age_days < 2 else 1.12 if age_days < 7 else 1.0
            cdate = chunk_date(c["text"], c["heading"])
            if cdate:
                import datetime as _dt
                dage = (_dt.date.today() - cdate).days
                dfresh = 1.5 if dage == 0 else 1.3 if dage <= 2 else 1.12 if dage <= 7 else 1.0
                fresh = max(fresh, dfresh)
            # section yang dinyatakan superseded/diganti tidak boleh menang
            # atas status sekarang, tapi tetap tampil sebagai arsip berlabel
            if re.search(r"(?i)superseded|digantikan|replaced by",
                         c["heading"] + " " + c["text"][:200]):
                score *= 0.5
            scored.append((score * KIND_BOOST.get(c["kind"], 1.0) * fresh, c))
    scored.sort(key=lambda x: -x[0])

    picked, per_file, seen_heading = [], Counter(), set()
    for score, c in scored:
        key = (c["path"], c["heading"])
        if per_file[c["path"]] >= 2 or key in seen_heading:
            continue
        seen_heading.add(key)
        per_file[c["path"]] += 1
        picked.append((score, c))
        if len(picked) >= limit:
            break
    if not picked:
        return f"Tidak ada potongan relevan untuk: {q}"

    dates = [d for d in (chunk_date(c["text"], c["heading"]) for _, c in picked) if d]
    out = [
        f"Bukti ingatan untuk: {q}",
        "Urutan percaya: KANONIK > DETAIL > GOAL > DOK-PROYEK; "
        "untuk status saat ini tanggal isi terbaru menang. "
        "Jangan campur angka dari tanggal berbeda.",
    ]
    if dates and (max(dates) - min(dates)).days > 2:
        out.append(
            f"PERHATIAN KONFLIK TANGGAL: potongan berasal dari "
            f"{min(dates)} s.d. {max(dates)} — yang lama adalah arsip, "
            f"bukan status sekarang, kecuali pertanyaannya soal sejarah."
        )
    used = sum(len(x) for x in out)
    for score, c in picked:
        snippet = re.sub(r"\s+", " ", c["text"]).strip()
        if len(snippet) > 950:
            low = snippet.lower()
            # jendela di sekitar kata query paling langka, bukan kata pertama:
            # kata langka biasanya inti aspek yang ditanyakan
            present = [t for t in set(q_tokens) if low.find(t) >= 0]
            rarest = min(present, key=lambda t: df.get(t, 0)) if present else None
            pos = low.find(rarest) if rarest else 0
            start = max(0, pos - 200)
            snippet = ("…" if start else "") + snippet[start:start + 850] + "…"
        cdate = chunk_date(c["text"], c["heading"])
        label = KIND_LABEL.get(c["kind"], c["kind"].upper())
        when = f"tanggal isi {cdate}" if cdate else "tanpa tanggal isi"
        warn = " | MENGANDUNG STATUS TUTUP/GANTI — cek konteksnya" \
            if STALE_MARK.search(c["heading"] + " " + c["text"][:300]) else ""
        block = (
            f"\n[{label} | {when}{warn}] {c['path']}:{c['start']}-{c['end']} "
            f"— {c['heading']}\n{snippet}"
        )
        if c.get("refs"):
            block += f"\n  rujukan: {', '.join(c['refs'][:5])}"
        if used + len(block) > budget and len(out) > 1:
            break
        out.append(block)
        used += len(block)
    return "\n".join(out)


def stats(idx: dict) -> str:
    kinds = Counter(m["kind"] for m in idx["sources"].values())
    src_bytes = sum(m["size"] for m in idx["sources"].values())
    symbols = sum(len(c.get("symbols", [])) for c in idx["chunks"])
    return (
        f"sumber: {len(idx['sources'])} file ({src_bytes/1024:.0f} KB) "
        f"{dict(kinds)}\n"
        f"potongan terindeks: {len(idx['chunks'])}, simbol kode: {symbols}\n"
        f"ukuran indeks: {INDEX_PATH.stat().st_size/1024:.0f} KB, "
        f"build terakhir: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(idx['built_at']))}"
    )


def overview(idx: dict) -> str:
    recent = sorted(idx["sources"].items(), key=lambda kv: -kv[1]["mtime"])
    lines = ["Sumber paling baru berubah (bukan klaim status proyek):"]
    for name, meta in recent[:15]:
        when = time.strftime("%m-%d %H:%M", time.localtime(meta["mtime"]))
        lines.append(f"- {when} [{meta['kind']}] {name}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    sub.add_parser("check")
    sub.add_parser("stats")
    sub.add_parser("overview")
    qp = sub.add_parser("query")
    qp.add_argument("text", nargs="+")
    qp.add_argument("--limit", type=int, default=8)
    qp.add_argument("--budget", type=int, default=8000,
                    help="maks karakter keluaran (longgar: konsistensi > hemat)")
    args = ap.parse_args()

    if args.cmd == "build":
        idx = build()
        print("Peta dibangun ulang.\n" + stats(idx))
        return 0
    idx = load()
    if args.cmd == "check":
        idx, changed = refresh(idx)
        print(f"cek basi: {changed} sumber diperbarui.\n" + stats(idx))
    elif args.cmd == "stats":
        print(stats(idx))
    elif args.cmd == "overview":
        idx, _ = refresh(idx)
        print(overview(idx))
    elif args.cmd == "query":
        idx, changed = refresh(idx)
        if changed:
            print(f"(peta diperbarui dulu: {changed} sumber berubah)")
        print(query(idx, " ".join(args.text), args.limit, args.budget))
    return 0


if __name__ == "__main__":
    sys.exit(main())
