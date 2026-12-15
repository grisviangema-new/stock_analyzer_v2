"""Menyeragamkan nama sektor pada klasifikasi industri ke nama IDX-IC berbahasa Indonesia.

  python manage.py rapikan_klasifikasi --kering   # lihat dulu apa yang akan diubah, tidak menyimpan
  python manage.py rapikan_klasifikasi            # terapkan

Impor lama menyimpan sektor yang sama dengan tiga ejaan: kode IDX ("IDXENERGY"), bahasa Inggris ("Energy"), dan
bahasa Indonesia ("Energi"), sehingga pilihan sektor di Screener/Bandingkan dobel dan "Panas sektor" terpecah.
Cheat Sheet juga menaruh nama industri berbahasa Inggris di kolom sub-sektor ("Textiles", "Software").
Perintah ini mengganti nama sektor dan sub-sektor ke versi Indonesia (IDX-IC). Bila klasifikasi dengan nama baru sudah ada, emiten dan
relasi lain dipindahkan ke klasifikasi itu lalu yang lama dihapus. Industri/sub-industri tidak diubah.
Aman diulang.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from stock_app.management.klasifikasi_rapi import rapikan
from stock_app.models import AnalisisSektor, KlasifikasiIndustri, PeristiwaMakro, ProfilPerusahaan


class Command(BaseCommand):
    help = "Seragamkan nama sektor & sub-sektor klasifikasi industri (kode IDX / Inggris -> Indonesia)."

    def add_arguments(self, parser):
        parser.add_argument('--kering', action='store_true', help="Simulasi: tampilkan ringkasan, tidak menyimpan.")

    def handle(self, *a, **o):
        with transaction.atomic():
            ganti, gabung, emiten_pindah = self._rapikan()
            if o['kering']:
                transaction.set_rollback(True)
        awal = "SIMULASI: " if o['kering'] else "Selesai: "
        self.stdout.write(self.style.SUCCESS(
            f"{awal}{ganti} klasifikasi diganti nama, {gabung} digabung ke klasifikasi yang sudah ada "
            f"({emiten_pindah} emiten dipindahkan)."))

    def _rapikan(self):
        return rapikan(KlasifikasiIndustri, ProfilPerusahaan, PeristiwaMakro, AnalisisSektor, tulis=self.stdout.write)
