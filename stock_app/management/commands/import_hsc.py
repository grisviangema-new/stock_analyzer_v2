"""Impor pengumuman High Shareholding Concentration (HSC) BEI/KSEI (pdf) ke database.

  python manage.py import_hsc                 # semua pdf di "../file import/file hsc"
  python manage.py import_hsc --kering        # simulasi: tampilkan hasil baca, tidak menyimpan
  python manage.py import_hsc --file "D:\\unduhan\\pengumuman-hsc.pdf"

Emiten yang tidak ada di database dilaporkan (jalankan sync_profiles dulu). Aman diulang: kunci = emiten + tanggal data.
"""
import os

from django.core.management.base import BaseCommand, CommandError

from stock_app.management import idx_hsc
from stock_app.management.folder_impor import folder_impor
from stock_app.management.hsc_impor import impor_hsc_dari_path


class Command(BaseCommand):
    help = "Impor pengumuman HSC (pdf) dari '../file import/file hsc' ke tabel Konsentrasi Kepemilikan."

    def add_arguments(self, parser):
        parser.add_argument('--folder', help="Folder berisi pdf (default: <induk proyek>/file import/file hsc).")
        parser.add_argument('--file', help="Satu file pdf.")
        parser.add_argument('--kering', action='store_true', help="Simulasi: baca & laporkan, tidak menyimpan.")

    def handle(self, *a, **o):
        if o['file']:
            berkas = [o['file']]
        else:
            folder = o['folder'] or folder_impor('file hsc')
            if not os.path.isdir(folder):
                raise CommandError(f"Folder tidak ditemukan: {folder}")
            berkas = [os.path.join(folder, f) for f in sorted(os.listdir(folder))
                      if f.lower().endswith('.pdf') and not f.startswith(('~$', '.'))]
        if not berkas:
            self.stdout.write("Tidak ada file pdf HSC.")
            return
        for p in berkas:
            nama = os.path.basename(p)
            try:
                r = impor_hsc_dari_path(p, o['kering'])
            except idx_hsc.GagalBacaPdf as e:
                raise CommandError(str(e))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"[gagal] {nama}: {type(e).__name__}: {e}"))
                continue
            tag = '[simulasi]' if o['kering'] else '[ok]'
            self.stdout.write(self.style.SUCCESS(
                f"{tag} {nama}: {r['nomor']} per {r['tanggal_data']}: {r['jumlah_baris']} baris, "
                f"{r['tersimpan']} baru, {r['diperbarui']} diperbarui, {len(r['tidak_dikenal'])} emiten tidak ada di database"))
            if r['tidak_dikenal']:
                self.stdout.write("    Tidak dikenal: " + ", ".join(r['tidak_dikenal'][:40]) + (" ..." if len(r['tidak_dikenal']) > 40 else ""))
            for w in r['peringatan']:
                self.stdout.write(self.style.WARNING(f"    ! {w}"))
