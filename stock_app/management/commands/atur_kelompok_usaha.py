"""Mengisi kelompok usaha emiten dari klasifikasi industri IDX yang sudah ada di database.

  python manage.py atur_kelompok_usaha --kering            # lihat dulu hasilnya, tidak menyimpan
  python manage.py atur_kelompok_usaha                     # isi emiten yang masih 'Umum' (non-keuangan saja)
  python manage.py atur_kelompok_usaha --termasuk-keuangan # sekalian bank/asuransi/pembiayaan/sekuritas
  python manage.py atur_kelompok_usaha --semua             # hitung ulang juga emiten yang sudah punya kelompok

Kelompok usaha menentukan laporan sektoral apa yang tampil di halaman emiten (tab Laporan sektoral) dan KPI yang
relevan. Kelompok keuangan juga mengubah tipe laporan (perbankan/asuransi/pembiayaan), jadi default-nya TIDAK disentuh.
Kelompok yang sudah Anda atur manual tidak ditimpa kecuali memakai --semua.
"""
from collections import Counter, defaultdict

from django.core.management.base import BaseCommand

from stock_app.management.kelompok_klasifikasi import KEUANGAN, tebak_kelompok
from stock_app.models import ProfilPerusahaan


class Command(BaseCommand):
    help = "Isi kelompok usaha emiten dari klasifikasi industri IDX."

    def add_arguments(self, parser):
        parser.add_argument('--kering', action='store_true', help="Simulasi: tampilkan ringkasan, tidak menyimpan.")
        parser.add_argument('--termasuk-keuangan', action='store_true', help="Terapkan juga kelompok keuangan.")
        parser.add_argument('--semua', action='store_true', help="Hitung ulang juga emiten yang kelompoknya sudah bukan 'Umum'.")

    def handle(self, *a, **o):
        qs = ProfilPerusahaan.objects.select_related('klasifikasi')
        if not o['semua']:
            qs = qs.filter(kelompok_usaha='UMUM')
        per_kelompok, tidak_dikenal, dilewati_keuangan = defaultdict(list), Counter(), Counter()
        for e in qs:
            k = e.klasifikasi
            kel = tebak_kelompok(k.sektor, k.subsektor, k.industri) if k else None
            if kel is None:
                tidak_dikenal[(k.sektor, k.industri) if k else ('(tanpa klasifikasi)', '')] += 1
                continue
            if kel in KEUANGAN and not o['termasuk_keuangan']:
                dilewati_keuangan[kel] += 1
                continue
            if kel != e.kelompok_usaha:
                per_kelompok[kel].append(e.pk)
        total = sum(len(v) for v in per_kelompok.values())
        nama = dict(ProfilPerusahaan.KELOMPOK_USAHA_CHOICES)
        for kel, ids in sorted(per_kelompok.items(), key=lambda kv: -len(kv[1])):
            self.stdout.write(f"  {kel:<16} {len(ids):>4}  {nama.get(kel, '')}")
        if dilewati_keuangan:
            self.stdout.write(self.style.WARNING(
                "Dilewati (keuangan, pakai --termasuk-keuangan): " + ', '.join(f"{k} {n}" for k, n in dilewati_keuangan.items())))
        if tidak_dikenal:
            self.stdout.write(f"Tidak dikenali / dibiarkan Umum: {sum(tidak_dikenal.values())} emiten")
            for (s, i), n in tidak_dikenal.most_common(5):
                self.stdout.write(f"    {s} / {i}: {n}")
        if o['kering']:
            self.stdout.write(self.style.SUCCESS(f"SIMULASI: {total} emiten akan diubah."))
            return
        for kel, ids in per_kelompok.items():
            ProfilPerusahaan.objects.filter(pk__in=ids).update(kelompok_usaha=kel)
        self.stdout.write(self.style.SUCCESS(f"Selesai: {total} emiten diperbarui."))
