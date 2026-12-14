"""Impor PDF laporan keuangan (lengkap dengan seluruh catatannya) + surat penjelasan BEI dari '../file import/file lk pdf'.

  python manage.py import_laporan_pdf                 # semua .pdf di folder itu (subfolder = kode emiten, opsional)
  python manage.py import_laporan_pdf --kering        # simulasi: tampilkan apa yang terbaca
  python manage.py import_laporan_pdf --file "D:\\unduhan\\LK.pdf" --kode ADHI
  python manage.py import_laporan_pdf --ulang         # impor ulang walau file yang sama sudah pernah diimpor
  python manage.py import_laporan_pdf --file scan.pdf --ocr-semua   # PDF hasil pindai: semua halaman dibaca OCR

Setiap catatan (nomor, judul Indonesia/Inggris, halaman, teks, kolom Indonesia & Inggris terpisah bila halaman dua kolom,
baris-baris angka tabel) disimpan; emiten dikenali dari nama di sampul. File berisi <= 5 halaman dengan 'Perihal/Subject'
dianggap surat penjelasan. Bila ada file lain untuk emiten+periode yang sama (mis. versi koreksi), versi lama diganti.
"""
import glob
import os

from django.core.management.base import BaseCommand

from stock_app.management.folder_impor import folder_impor
from stock_app.management.impor_pdf import Galat, impor_pdf


def cari_pdf(folder):
    """[(path, kode_dari_subfolder|None)] - .pdf langsung di folder, dan di subfolder (nama subfolder = kode emiten)."""
    hasil = []
    for p in sorted(glob.glob(os.path.join(folder, '*.pdf'))):
        hasil.append((p, None))
    for sub in sorted(d for d in glob.glob(os.path.join(folder, '*')) if os.path.isdir(d)):
        for p in sorted(glob.glob(os.path.join(sub, '*.pdf'))):
            hasil.append((p, os.path.basename(sub).upper()))
    return hasil


class Command(BaseCommand):
    help = "Impor PDF laporan keuangan (semua catatan) dan surat penjelasan ke database."
    jenis_folder = 'laporan_keuangan'
    nama_folder = 'file lk pdf'
    alias_folder = ()

    def add_arguments(self, parser):
        parser.add_argument('--folder', help=f"Folder berisi pdf (default: <induk proyek>/file import/{self.nama_folder}).")
        parser.add_argument('--file', help="Satu file pdf.")
        parser.add_argument('--kode', help="Kode emiten (bila tidak dapat dikenali dari isi file).")
        parser.add_argument('--ulang', action='store_true', help="Impor ulang walau file yang sama sudah ada.")
        parser.add_argument('--kering', action='store_true', help="Simulasi: baca & laporkan, tidak menyimpan.")
        parser.add_argument('--ocr-semua', action='store_true',
                            help="Baca SEMUA halaman dengan OCR (untuk PDF hasil pindai / lapisan teks rusak). Lebih lambat.")

    def handle(self, *a, **o):
        if o['file']:
            berkas = [(o['file'], None)]
        else:
            folder = o['folder'] or folder_impor(self.nama_folder, alias=self.alias_folder)
            berkas = cari_pdf(folder)
            if not berkas:
                self.stdout.write(f"Tidak ada file .pdf di {folder}.")
                return
        gagal = 0
        for p, kode_sub in berkas:
            nama = os.path.basename(p)
            try:
                r = impor_pdf(p, self.jenis_folder, o['kode'] or kode_sub, o['ulang'], o['kering'], o['ocr_semua'])
            except Galat as e:
                gagal += 1
                self.stderr.write(f"{nama}: GAGAL - {e}")
                continue
            except Exception as e:   # satu PDF bermasalah (mis. PDF rusak/terenkripsi) tidak boleh menghentikan yang lain
                gagal += 1
                self.stderr.write(f"{nama}: GALAT {type(e).__name__}: {e}")
                continue
            self.stdout.write(f"{nama}: {r['kode']} {r['jenis']} {r['tahun']} {r['periode'] or '-'} "
                              f"({r['halaman']} hlm, {r['catatan']} catatan) -> {r['status']}")
            if r.get('segmen_pdf'):
                self.stdout.write(f"   segmen -> Breakdown: {r['segmen_pdf']}")
            if r.get('halaman_ocr'):
                self.stdout.write(f"   halaman hasil pindai dibaca dengan OCR: {', '.join(map(str, r['halaman_ocr']))}")
            if r.get('halaman_kosong'):
                self.stdout.write(self.style.WARNING(
                    f"   halaman gambar tanpa teks (belum terbaca): {', '.join(map(str, r['halaman_kosong']))}. "
                    "Pastikan OCR terpasang (pip install rapidocr-onnxruntime), lalu jalankan lagi dengan --ulang."))
        if gagal:
            self.stderr.write(f"{gagal} file gagal.")
