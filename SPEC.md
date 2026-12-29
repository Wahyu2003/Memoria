# Spesifikasi Metode Peta Konsep

## 1. Struktur file

```
~/MEMORY.md            KANONIK: fakta inti, aturan, keputusan pengguna
~/AGENTS.md            KANONIK: cara AI beroperasi, pelajaran kerja
~/memory/topics/*.md   DETAIL: satu file per topik besar
~/memory/YYYY-MM-DD.md harian: catatan bertanggal per hari
~/workspace/goals/*/GOAL.md  GOAL: catatan proyek berjalan
dokumen proyek         DOK-PROYEK
```

MEMORY.md dijaga ringkas: hanya yang harus selalu terbaca. Detailnya
hidup di file topik dan ditunjuk dari MEMORY.md.

## 2. Format catatan

Setiap fakta yang bisa berubah ditulis dengan tanggal dan, bila perlu,
sumbernya:

- `Saldo X 1.250 pada 2026-12-29 21:14 WIB.`
- `Pengguna memutuskan berhenti pada 2026-12-29: "skip aja".`
- Koreksi: `Koreksi 2026-12-30: angka kemarin salah baca; yang benar
  1.518 ≈ $1,11, bukan $46,07. Menggantikan catatan 2026-12-29.`

Kutipan persis kata pengguna disimpan untuk keputusan penting, karena
parafrase menggeser makna.

## 3. Presedensi

KANONIK > DETAIL > GOAL > DOK-PROYEK. Di tingkat yang sama, entri
bertanggal paling baru menang. Bila dua sumber bertentangan, yang kalah
diperbaiki saat itu juga supaya arsip yang salah tidak menang lagi
nanti.

## 4. Siklus kerja AI

Sebelum menjawab soal status, aturan, keputusan, atau riwayat:

1. Query peta: `python3 map.py query "<topik + aspek>"`.
2. Baca bukti berlabel presedensi dan tanggalnya; perhatikan peringatan
   konflik.
3. Buka file asli sebelum mengedit, memutuskan, atau mengklaim.
4. Bila query kosong, cari dengan grep/pencarian biasa. Kosong bukan
   bukti tidak ada.
5. Setelah belajar hal baru yang tahan lama, tulis ke tingkat yang
   tepat sebelum membalas pengguna. Koreksi mengikuti semua tempat
   yang terdampak.

## 5. Snapshot riwayat

Secara berkala (mis. harian) simpan snapshot isi file memori beserta
diff-nya, seperti riwayat Git. Riwayat hanya sebaik tanggal yang
ditulis di dalamnya; karena itu koreksi selalu entri baru bertanggal,
tidak pernah mengubah tanggal kejadian secara diam-diam.

Catatan jujur: riwayat sebelum sistem ini dipasang adalah rekonstruksi,
dan harus disebut sebagai rekonstruksi, bukan fakta.

## 6. Yang tidak boleh masuk

- Kata sandi, seed phrase, private key, token, kode verifikasi.
- Data pribadi orang lain yang tidak perlu untuk pekerjaan.
- Klaim tanpa tanggal untuk hal yang bisa berubah.
- Progres rutin dan log alat; itu milik file kerja proyek, bukan memori.

## 7. Ukuran keberhasilan

Pengguna tidak perlu mengulang hal yang sama, tidak perlu mengoreksi
kesalahan yang sama dua kali, dan setiap jawaban soal masa lalu bisa
ditunjuk buktinya: file apa, baris berapa, tanggal berapa.
