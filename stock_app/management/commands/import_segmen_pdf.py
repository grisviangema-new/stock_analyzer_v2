"""Simpan catatan segmen dari PDF laporan keuangan yang SUDAH diimpor ke tabel Breakdown.

  python manage.py import_segmen_pdf                 # semua dokumen PDF laporan keuangan
  python manage.py import_segmen_pdf --kode ADHI     # satu emiten
  python manage.py import_segmen_pdf --kering        # simulasi

Hanya menyimpan bila laporan periode itu ada di database dan angkanya cocok (lihat simpan_segmen_pdf.py).
Selain itu segmen & mata uang asing tetap tampil langsung dari catatan PDF di tab Segmen & kurs.
"""
from django.core.management.base import BaseCommand

from stock_app.models import DokumenPdf
from stock_app.management.simpan_segmen_pdf import simpan_segmen_pdf


class Command(BaseCommand):
    help = "Simpan segmen dari PDF laporan keuangan ke Breakdown (bila aman)."

    def add_arguments(self, parser):
        parser.add_argument('--kode', help="Kode emiten.")
        parser.add_argument('--kering', action='store_true', help="Simulasi: tidak menyimpan.")

    def handle(self, *a, **o):
        qs = DokumenPdf.objects.filter(jenis='laporan_keuangan').select_related('emiten', 'laporan_keuangan')
        if o['kode']:
            qs = qs.filter(emiten__emiten=o['kode'].upper())
        n = 0
        for dok in qs.order_by('emiten__emiten', '-tanggal_periode'):
            n += 1
            try:
                _, pesan = simpan_segmen_pdf(dok, o['kering'])
            except Exception as e:
                self.stderr.write(f"{dok.emiten.emiten} {dok.periode} {dok.tahun}: GALAT {type(e).__name__}: {e}")
                continue
            self.stdout.write(f"{dok.emiten.emiten} {dok.periode} {dok.tahun}: {pesan}")
        if not n:
            self.stdout.write("Tidak ada dokumen PDF laporan keuangan.")
