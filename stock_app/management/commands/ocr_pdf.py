"""OCR dokumen PDF (pengganti AI lokal): membaca PDF hasil pindai / gambar menjadi teks.

  python manage.py ocr_pdf --cek                              # mesin OCR yang tersedia
  python manage.py ocr_pdf --file scan.pdf                    # tampilkan teks semua halaman
  python manage.py ocr_pdf --file scan.pdf --keluar scan.txt  # simpan teks ke file
  python manage.py ocr_pdf --file scan.pdf --halaman 1 3 5    # hanya halaman tertentu
  python manage.py ocr_pdf --dokumen 12                       # baca ulang dokumen yang sudah diimpor: halaman tanpa teks di-OCR
  python manage.py ocr_pdf --dokumen 12 --semua               # semua halaman dokumen itu dibaca dengan OCR

Untuk --dokumen, file aslinya dicari di folder file import (berdasarkan nama & sidik jari SHA-256), lalu diimpor ulang
sehingga catatan, halaman, dan segmen ikut diperbarui.
"""
import os

from django.core.management.base import BaseCommand, CommandError

from stock_app.management import ocr_pdf
from stock_app.management.folder_impor import folder_impor

FOLDER_JENIS = {'annual_report': 'file annual report', 'laporan_keuangan': 'file lk pdf', 'surat': 'file lk pdf'}


def cari_berkas(dok):
    """Path file asli sebuah DokumenPdf di folder file import (nama sama + hash sama), atau None."""
    from stock_app.management.idx_pdf import hash_berkas
    urutan = [FOLDER_JENIS.get(dok.jenis, 'file lk pdf')] + [f for f in ('file lk pdf', 'file annual report')
                                                              if f != FOLDER_JENIS.get(dok.jenis)]
    calon = []
    for nama_folder in urutan:
        for akar, _dirs, files in os.walk(folder_impor(nama_folder)):
            for f in files:
                if f == dok.nama_berkas:
                    calon.append(os.path.join(akar, f))
    for p in calon:
        if not dok.hash_berkas or hash_berkas(p) == dok.hash_berkas:
            return p
    return calon[0] if calon else None


class Command(BaseCommand):
    help = "OCR dokumen PDF (hasil pindai) menjadi teks."

    def add_arguments(self, parser):
        parser.add_argument('--cek', action='store_true', help="Tampilkan mesin OCR yang tersedia.")
        parser.add_argument('--file', help="File PDF yang dibaca.")
        parser.add_argument('--halaman', type=int, nargs='+', help="Nomor halaman (1-based). Default: semua.")
        parser.add_argument('--keluar', help="Simpan teks ke file ini (default: tampilkan di layar).")
        parser.add_argument('--dokumen', type=int, help="ID DokumenPdf yang sudah diimpor: impor ulang dengan OCR.")
        parser.add_argument('--semua', action='store_true', help="Dengan --dokumen: OCR semua halaman, bukan hanya yang tanpa teks.")

    def handle(self, *a, **o):
        mesin = ocr_pdf.mesin_ocr()
        if o['cek']:
            if mesin:
                self.stdout.write(self.style.SUCCESS(f"Mesin OCR: {mesin}"))
            else:
                raise CommandError("Mesin OCR belum terpasang. Jalankan: pip install rapidocr-onnxruntime")
            return
        if not mesin:
            raise CommandError("Mesin OCR belum terpasang. Jalankan: pip install rapidocr-onnxruntime  (atau pasang Tesseract-OCR).")
        if o['dokumen']:
            return self._dokumen(o['dokumen'], o['semua'])
        if not o['file']:
            raise CommandError("Pakai --file <pdf> atau --dokumen <id>.")
        if not os.path.isfile(o['file']):
            raise CommandError(f"File tidak ditemukan: {o['file']}")

        def maju(i, n):
            self.stderr.write(f"  OCR halaman {i}/{n}")
        hasil = ocr_pdf.ocr_halaman(o['file'], o['halaman'], mesin, kemajuan=maju)
        teks = '\n\n'.join(f"===== Halaman {n} =====\n{t}" for n, t in sorted(hasil.items()))
        if o['keluar']:
            with open(o['keluar'], 'w', encoding='utf-8') as f:
                f.write(teks)
            self.stdout.write(self.style.SUCCESS(f"{len(hasil)} halaman -> {o['keluar']}"))
        else:
            self.stdout.write(teks)

    def _dokumen(self, pk, semua):
        from stock_app.management.impor_pdf import Galat, impor_pdf
        from stock_app.models import DokumenPdf
        dok = DokumenPdf.objects.select_related('emiten').filter(pk=pk).first()
        if not dok:
            raise CommandError(f"Dokumen {pk} tidak ada.")
        path = cari_berkas(dok)
        if not path:
            raise CommandError(f"File asli '{dok.nama_berkas}' tidak ditemukan di folder file import. "
                               "Letakkan kembali filenya lalu ulangi.")
        self.stdout.write(f"Membaca {os.path.basename(path)} dengan OCR ({'semua halaman' if semua else 'halaman tanpa teks'})...")
        jenis = 'annual_report' if dok.jenis == 'annual_report' else 'laporan_keuangan'
        try:
            r = impor_pdf(path, jenis, dok.emiten.emiten, ulang=True, ocr_semua=semua)
        except Galat as e:
            raise CommandError(str(e))
        self.stdout.write(f"{r['kode']} {r['jenis']} {r['tahun']} {r['periode'] or '-'}: {r['halaman']} hlm, "
                          f"{r['catatan']} catatan -> {r['status']}")
        if r.get('halaman_ocr'):
            self.stdout.write(f"Halaman dibaca OCR: {', '.join(map(str, r['halaman_ocr']))}")
        else:
            self.stdout.write("Tidak ada halaman yang perlu/berhasil dibaca OCR.")
        if r.get('halaman_kosong'):
            self.stdout.write(self.style.WARNING(f"Masih tanpa teks: {', '.join(map(str, r['halaman_kosong']))}"))
