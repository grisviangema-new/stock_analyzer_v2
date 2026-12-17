# Instalasi Monitor Saham

## Susunan folder

```
<induk>\
  stock_analyzer_v2\      <- proyek (git)
  file import\            <- file sumber: lk excel, lk pdf, annual report, hsc, cheat sheet, ringkasan saham, kepemilikan
  backup database\        <- cadangan database SQLite (dibuat otomatis tiap hari oleh mulai.bat / mulai_lengkap.bat)
  dokumen riset\          <- dokumen yang Anda unggah sendiri (riset sekuritas, public expose, model Excel, ...)
```

Folder `file import`, `backup database`, dan `dokumen riset` berada **satu tingkat di atas** folder proyek, jadi tidak ikut git
dan tidak terhapus bila folder proyek diganti. Lokasinya bisa diubah lewat `IMPORT_DIR` / `BACKUP_DIR` / `DOKUMEN_DIR` di `.env`.
Catatan: backup database hanya menyalin database; salin juga folder `dokumen riset` bila pindah komputer.

## Komputer baru

1. Di komputer lama: klik dua kali `kelola.bat` -> menu **4. Backup database**. Salin file `.sqlite3` terbaru
   dari folder `backup database` (dan folder `file import` bila perlu) ke komputer baru.
2. Di komputer baru: ambil proyek (`git clone` atau salin folder), letakkan file cadangan di `<induk>\backup database\`.
3. Klik dua kali `kelola.bat` -> menu **1. Instal lengkap**. Menu ini:
   - memasang Python 3.13 dan Node.js bila belum ada (lewat winget, dengan konfirmasi),
   - membuat `.venv` dan memasang paket Python (`requirements.txt`, termasuk OCR) serta paket frontend,
   - membuat `.env` dari `.env.contoh`,
   - menyiapkan folder `file import` / `backup database` (memindahkan folder `file import` lama dari dalam proyek),
   - **mengimpor database** dari file cadangan (cadangan terbaru di folder backup ditawarkan otomatis),
   - memeriksa OCR dan (opsional) membuat pintasan di Desktop.
4. Jalankan aplikasi dengan `mulai.bat` (langsung jalan) atau `mulai_lengkap.bat` (sinkron & impor data dulu).

`kelola.bat` dulu bernama `instal.bat`.

## Menu kelola.bat

| Menu | Fungsi |
|---|---|
| 1 | Instal lengkap (komputer baru) |
| 2 | Pasang / perbarui paket Python + frontend |
| 3 | Impor database dari file cadangan (`.sqlite3`, atau `.json` hasil dumpdata) |
| 4 | Backup database sekarang |
| 5 | Pindahkan data dari PostgreSQL lama ke SQLite (sekali saja) |
| 6 | Pindahkan folder `file import` lama ke luar proyek |
| 7 | Cek OCR |
| 8 | Buat pintasan Desktop |
| 9 | Mulai server saja (tanpa sinkron/impor, sama dengan `mulai.bat`) |
| 10 | Sinkron data saja: makro, harga, impor file (server tidak dijalankan) |
| 11 | Mulai lengkap: sinkron + impor + server (sama dengan `mulai_lengkap.bat`) |

## Perintah yang setara (PowerShell di folder proyek)

```
.venv\Scripts\python manage.py backup_database
.venv\Scripts\python manage.py pulihkan_database "D:\cadangan\stock_analyzer_20261214-120000.sqlite3"
.venv\Scripts\python manage.py pulihkan_database --terbaru
.venv\Scripts\python manage.py pindahkan_ke_sqlite --uji        # dari PostgreSQL lama (butuh .env DB_ENGINE=postgresql)
.venv\Scripts\python manage.py ocr_pdf --file scan.pdf --keluar scan.txt
.venv\Scripts\python manage.py import_laporan_pdf --file scan.pdf --ocr-semua
```

## Database: SQLite

Satu file (`db.sqlite3`, bisa diubah lewat `DB_PATH`). Cocok untuk aplikasi satu pengguna di satu komputer.
Batasan: hanya satu proses yang menulis pada satu waktu (proses lain menunggu sampai 30 detik; mode WAL membuat
pembacaan tidak terhalang), dan tidak cocok dipakai banyak orang lewat jaringan. Backup = salin satu file
(pakai menu 4 agar aman walau aplikasi sedang jalan).

## OCR PDF

AI lokal (Ollama) sudah dihapus dan diganti OCR. Halaman PDF yang berupa gambar (hasil pindai) dibaca otomatis
saat impor; PDF yang seluruhnya hasil pindai juga bisa diimpor. Di halaman emiten, tab dokumen PDF punya tombol
**Baca ulang dengan OCR**. Mesin bawaan RapidOCR (terpasang dari `requirements.txt`, tanpa program tambahan);
Tesseract-OCR bisa dipakai dengan `OCR_MESIN=tesseract` di `.env`.

## Pengujian (pengembang)

```
python -I stock_app\management\alat_cek\uji_cheatsheet.py stock_app
python -I stock_app\management\alat_cek\cek_statis.py stock_app
node --experimental-strip-types stock_app\management\alat_cek\uji_rencana_hitung.mjs
```
