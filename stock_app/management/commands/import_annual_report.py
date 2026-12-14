"""Impor laporan tahunan (annual report) PDF + surat penjelasan dari '../file import/file annual report/<KODE>/'.

  python manage.py import_annual_report                # semua pdf di subfolder berkode emiten
  python manage.py import_annual_report --kode BULL    # hanya satu emiten
  python manage.py import_annual_report --file "D:\\unduhan\\AR2025.pdf" --kode BULL

Setiap halaman disimpan (dengan label bab: ikhtisar, laporan manajemen, profil, analisis manajemen, tata kelola, laporan
keuangan) agar dapat dicari. Halaman hasil pindai dibaca dengan OCR (lihat: python manage.py ocr_pdf).
"""
from stock_app.management.commands.import_laporan_pdf import Command as _Dasar


class Command(_Dasar):
    help = "Impor laporan tahunan PDF (per halaman, berlabel bab) dan surat penjelasan terkait."
    jenis_folder = 'annual_report'
    nama_folder = 'file annual report'
    alias_folder = ()

    def handle(self, *a, **o):
        if o.get('kode') and not o.get('file'):
            import os
            from stock_app.management.folder_impor import folder_impor
            folder = o['folder'] or folder_impor(self.nama_folder)
            sub = os.path.join(folder, o['kode'].upper())
            if not os.path.isdir(sub):
                self.stderr.write(f"Folder {sub} tidak ada.")
                return
            o['folder'] = sub
        return super().handle(*a, **o)
