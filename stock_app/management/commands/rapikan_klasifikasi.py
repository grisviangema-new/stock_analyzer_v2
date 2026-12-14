"""Menyeragamkan nama sektor pada klasifikasi industri ke nama IDX-IC berbahasa Indonesia.

  python manage.py rapikan_klasifikasi --kering   # lihat dulu apa yang akan diubah, tidak menyimpan
  python manage.py rapikan_klasifikasi            # terapkan

Impor lama menyimpan sektor yang sama dengan tiga ejaan: kode IDX ("IDXENERGY"), bahasa Inggris ("Energy"), dan
bahasa Indonesia ("Energi"), sehingga pilihan sektor di Screener/Bandingkan dobel dan "Panas sektor" terpecah.
Perintah ini mengganti nama sektor ke versi Indonesia. Bila klasifikasi dengan nama baru sudah ada, emiten dan
relasi lain dipindahkan ke klasifikasi itu lalu yang lama dihapus. Sub-sektor/industri tidak diubah.
Aman diulang.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from stock_app.management.cheatsheet_xlsx import SEKTOR_IDX, SEKTOR_INGGRIS
from stock_app.models import AnalisisSektor, KlasifikasiIndustri, PeristiwaMakro, ProfilPerusahaan

PETA = {**SEKTOR_IDX, **SEKTOR_INGGRIS}


class Command(BaseCommand):
    help = "Seragamkan nama sektor klasifikasi industri (kode IDX / Inggris -> Indonesia)."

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
        ganti = gabung = emiten_pindah = 0
        for k in KlasifikasiIndustri.objects.filter(sektor__in=PETA.keys()).order_by('id'):
            baru = PETA[k.sektor]
            sama = KlasifikasiIndustri.objects.filter(
                sektor=baru, subsektor=k.subsektor, industri=k.industri, subindustri=k.subindustri).first()
            if sama is None:
                self.stdout.write(f"  ganti nama  {k.sektor} -> {baru}  ({k.subsektor} / {k.industri})")
                k.sektor = baru
                k.save(update_fields=['sektor'])
                ganti += 1
                continue
            n = ProfilPerusahaan.objects.filter(klasifikasi=k).update(klasifikasi=sama)
            for model, fields in ((PeristiwaMakro, ('sektor_diuntungkan', 'sektor_dirugikan')),
                                  (AnalisisSektor, ('klasifikasi_idx',))):
                for nama in fields:
                    for obj in model.objects.filter(**{nama: k}):
                        getattr(obj, nama).add(sama)
            self.stdout.write(f"  gabung      {k} -> #{sama.pk} ({n} emiten)")
            k.delete()
            gabung += 1
            emiten_pindah += n
        return ganti, gabung, emiten_pindah
