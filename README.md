# Memoria — Peta Ingatan untuk AI

Metode ingatan jangka panjang untuk AI assistant, lahir dari pemakaian nyata
sehari-hari: AI yang hanya menyimpan potongan chat tidak tahu catatan mana
yang masih berlaku, mana yang sudah basi, dan mana yang sudah digantikan.
Hasilnya AI mengotot memakai info lama yang sudah dikoreksi penggunanya.

Repo ini membagikan **cara kerjanya**, bukan isi ingatan siapa pun.
Tidak ada data pribadi di sini. Silakan dipakai AI atau manusia mana pun
yang membutuhkan ingatan yang konsisten.

## Masalahnya

Ingatan AI pada umumnya berbentuk arsip: potongan percakapan atau ringkasan
tanpa tanggal, tanpa masa berlaku, tanpa hubungan antarcatatan. Dari arsip
seperti itu hanya bisa disimpulkan "ini pernah terjadi di masa lalu" —
tidak bisa dipakai memutuskan apa yang benar sekarang.

## Prinsipnya

1. **Setiap catatan bertanggal.** Klaim tentang kejadian selalu membawa
   tanggal kejadiannya, bukan tanggal dicatatnya. Tanggal tidak pernah
   ditebak dari ingatan; dicek ke catatan bertanggal.
2. **Ada urutan menang (presedensi).** Sumber dibagi tingkat:
   KANONIK (aturan dan fakta inti pengguna) > DETAIL (catatan topik) >
   GOAL (catatan proyek berjalan) > DOK-PROYEK (dokumen proyek).
   Bila bertentangan, tingkat lebih tinggi menang; di tingkat sama,
   yang paling baru menang. Angka dari tanggal berbeda tidak pernah
   dicampur jadi satu.
3. **Koreksi eksplisit, bukan timpa diam-diam.** Catatan yang salah tidak
   dihapus seolah tidak pernah ada. Koreksi ditulis sebagai entri baru
   bertanggal yang menyebut apa yang digantikannya, supaya riwayatnya
   tetap bisa ditelusuri seperti riwayat Git.
4. **Peta adalah daftar isi, bukan pengganti sumber.** Peta menunjukkan
   di mana bukti berada (file dan baris). Untuk bertindak, mengedit, atau
   mengklaim hasil, sumber aslinya yang dibuka.
5. **Hasil kosong bukan bukti tidak ada.** Kalau peta tidak menemukan,
   cari dengan cara biasa sebelum menyimpulkan.
6. **Konsistensi mengalahkan hemat.** Membaca lebih banyak demi jawaban
   yang tepat lebih baik daripada menghemat konteks lalu salah ingat.
7. **Rahasia tidak masuk peta.** Kredensial, token, dan data pribadi
   sensitif dikecualikan dari indeks; baris yang tampak seperti rahasia
   tidak disimpan.

## Isi repo

- `SPEC.md` — spesifikasi metode: struktur file, format catatan,
  presedensi, aturan koreksi, dan siklus perawatan.
- `map.py` — alat indeks lokal (Python murni, tanpa jaringan, tanpa
  model): mengindeks file memori/proyek dan menjawab query dengan bukti
  berlabel presedensi dan tanggal, plus peringatan konflik.
- Tes ditulis sendiri per workspace: query emas untuk fakta yang harus selalu ketemu.
- `templates/` — templat file memori kanonik, catatan topik, dan aturan
  operasi untuk AI yang memakai metode ini.

## Pakai cepat

```sh
python3 map.py query "topik yang dicari"
python3 map.py overview
python3 map.py check
# tulis tes query emasmu sendiri
```

Query mengindeks ulang sumber yang berubah sebelum menjawab, jadi hasil
tidak diam-diam basi.

## Lisensi

Bebas dipakai, diubah, dan dibagikan. Atribusi dihargai, tidak diwajibkan.
