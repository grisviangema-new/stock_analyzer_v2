"""Impor otomatis file laporan keuangan resmi IDX (FinancialStatement-<tahun>-<periode>-<KODE>.xlsx) ke database.

Letakkan file xlsx hasil unduhan IDX di folder "../file import/file lk excel" (sejajar folder proyek), lalu:

  python manage.py import_laporan_idx                 # impor semua file baru / yang berubah
  python manage.py import_laporan_idx --kering        # simulasi: tampilkan hasil baca, tidak menyimpan
  python manage.py import_laporan_idx --pantau        # terus memantau folder; file baru langsung diimpor
  python manage.py import_laporan_idx --ulang         # abaikan catatan, impor ulang semua file
  python manage.py import_laporan_idx --folder "D:\\data\\laporan"

Yang disimpan per file: LaporanKeuangan + laba rugi + neraca + arus kas + ringkasan (dalam mata uang & satuan asli
laporan, mis. USD ribuan). Laporan periode yang sama dengan data lama (mis. dari Cheat Sheet) DITIMPA karena file IDX
adalah sumber resmi; pakai --tanpa-timpa untuk melewatinya. File PDF belum didukung (unduh versi Excel dari IDX).
"""
import json
import os
import time
import traceback
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from stock_app.management import idx_laporan as I
from stock_app.management.klasifikasi_rapi import nama_indonesia
from stock_app.management.folder_impor import folder_impor
from stock_app.models import (
    KlasifikasiIndustri, LaporanArusKas, LaporanKeuangan, LaporanLabaRugi, Neraca, ProfilPerusahaan,
    RingkasanKeuangan,
)

NAMA_LOG = '.import_laporan_idx.json'
CATATAN = "Impor laporan IDX"
# Naikkan bila pembacaan file bertambah (mis. pos neraca baru): file yang sudah diimpor otomatis diimpor ulang pada jalan berikutnya.
VERSI_BACA = 3   # 2 = + aset tetap & goodwill; 3 = asuransi, bank syariah, properti/infrastruktur, tahun buku non-Desember, kurs laporan
PAPAN = {'utama': 'UTAMA', 'main': 'UTAMA', 'pengembangan': 'PENGEMBANGAN', 'development': 'PENGEMBANGAN',
         'akselerasi': 'AKSELERASI', 'acceleration': 'AKSELERASI', 'ekonomi baru': 'NEW_ECONOMY',
         'new economy': 'NEW_ECONOMY'}
KELOMPOK_JENIS = {'BANK': 'PERBANKAN', 'PEMBIAYAAN': 'PEMBIAYAAN', 'ASURANSI': 'ASURANSI', 'EFEK': 'SEKURITAS'}
URUT = {'Q1': 1, 'Q2': 2, 'Q3': 3, 'Q4': 4}


def D(v, d=2):
    return None if v is None else Decimal(str(round(float(v), d)))


class Command(BaseCommand):
    help = "Impor file laporan keuangan IDX (xlsx) dari folder '../file import/file lk excel' ke database."

    def add_arguments(self, parser):
        parser.add_argument('--folder', help="Folder berisi file (default: <induk proyek>/file import/file lk excel).")
        parser.add_argument('--file', help="Hanya satu file xlsx (diimpor ulang walau sudah pernah diimpor).")
        parser.add_argument('--pantau', action='store_true', help="Terus memantau folder (Ctrl+C untuk berhenti).")
        parser.add_argument('--interval', type=int, default=10, help="Detik antar pemeriksaan saat --pantau (default 10).")
        parser.add_argument('--ulang', action='store_true', help="Abaikan catatan; impor ulang semua file.")
        parser.add_argument('--kering', action='store_true', help="Simulasi: baca & laporkan, tidak menyimpan.")
        parser.add_argument('--tanpa-timpa', action='store_true', help="Lewati laporan periode yang sudah ada di database.")

    # ------------------------------------------------------------------
    def handle(self, *a, **o):
        folder = o['folder'] or folder_impor('file lk excel', alias=('file laporan keuangan',))
        self.hanya = None
        if o.get('file'):
            if not os.path.isfile(o['file']):
                raise CommandError(f"File tidak ditemukan: {o['file']}")
            folder, self.hanya = os.path.dirname(os.path.abspath(o['file'])), os.path.basename(o['file'])
        if not os.path.isdir(folder):
            raise CommandError(f"Folder tidak ditemukan: {folder}")
        self.folder, self.o = folder, o
        self.log_path = os.path.join(folder, NAMA_LOG)
        self.log = {} if o['ulang'] else self._baca_log()
        if self.hanya:
            self.log.pop(self.hanya, None)      # satu file yang diminta selalu diproses
        self.stdout.write(f"Folder: {folder}")
        self._putaran()
        if not o['pantau']:
            return
        self.stdout.write(self.style.SUCCESS(f"Memantau folder tiap {o['interval']} detik. Tekan Ctrl+C untuk berhenti."))
        try:
            while True:
                time.sleep(max(2, o['interval']))
                self._putaran(diam=True)
        except KeyboardInterrupt:
            self.stdout.write("Pemantauan dihentikan.")

    # ------------------------------------------------------------------
    def _baca_log(self):
        try:
            with open(self.log_path, encoding='utf-8') as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def _simpan_log(self):
        if self.o['kering']:
            return
        try:
            with open(self.log_path, 'w', encoding='utf-8') as f:
                json.dump(self.log, f, indent=1)
        except OSError:
            pass

    def _putaran(self, diam=False):
        berkas = sorted(f for f in os.listdir(self.folder)
                        if not f.startswith(('~$', '.')) and f.lower().endswith(('.xlsx', '.xlsm', '.pdf'))
                        and (not getattr(self, 'hanya', None) or f == self.hanya))
        baru = []
        for nama in berkas:
            p = os.path.join(self.folder, nama)
            try:
                st = os.stat(p)
            except OSError:
                continue
            tanda = [st.st_mtime, st.st_size]
            catat = self.log.get(nama, {})
            # file yang sudah diimpor ATAU dulu tidak dikenali dibaca ulang bila pembaca file diperbarui
            if catat.get('tanda') != tanda or (catat.get('status') in ('ok', 'tidak dikenal') and catat.get('versi') != VERSI_BACA):
                baru.append((nama, p, tanda))
        if not baru:
            if not diam:
                self.stdout.write("Tidak ada file baru atau yang berubah.")
            return
        ok = gagal = 0
        for nama, p, tanda in baru:
            # file yang sedang disalin/diunduh: tunggu sampai ukurannya stabil
            try:
                if os.stat(p).st_size != tanda[1]:
                    continue
            except OSError:
                continue
            if nama.lower().endswith('.pdf'):
                self.stdout.write(self.style.WARNING(f"[lewati] {nama}: PDF belum didukung; unduh versi Excel (.xlsx) dari IDX."))
                self.log[nama] = {'tanda': tanda, 'status': 'pdf'}
                continue
            try:
                ringkas = self._impor(p)
                self.stdout.write(self.style.SUCCESS(f"[ok] {nama}: {ringkas}"))
                self.log[nama] = {'tanda': tanda, 'status': 'ok', 'versi': VERSI_BACA}
                ok += 1
            except I.FileTidakDikenal as e:
                self.stdout.write(self.style.WARNING(f"[lewati] {nama}: {e}"))
                self.log[nama] = {'tanda': tanda, 'status': 'tidak dikenal', 'versi': VERSI_BACA}
                gagal += 1
            except Exception as e:   # satu file bermasalah tidak boleh menghentikan yang lain
                self.stdout.write(self.style.ERROR(f"[gagal] {nama}: {type(e).__name__}: {e}"))
                if self.o.get('verbosity', 1) >= 2:
                    traceback.print_exc()
                gagal += 1
        self._simpan_log()
        self.stdout.write(f"Selesai: {ok} berhasil, {gagal} gagal/dilewati" + (" (SIMULASI)" if self.o['kering'] else "") + ".")

    # ------------------------------------------------------------------
    def _impor(self, path):
        h = I.baca_file(path)
        if self.o['kering']:
            n, lr = h['neraca'], h['laba_rugi']
            return (f"{h['kode']} {h['tahun']} {h['periode']} {h['mata_uang']} skala {h['skala']} ({h['jenis']}): "
                    f"pendapatan {lr['penjualan']:,.0f}, laba {lr['laba_bersih']:,.0f}, aset {n['total_aset']:,.0f}")
        with transaction.atomic():
            e, info = self._emiten(h)
            lap = LaporanKeuangan.objects.filter(emiten=e, tahun=h['tahun'], periode=h['periode']).first()
            pindah = ''
            if lap is None:
                # laporan yang sama pernah tersimpan dengan tahun/periode lain (mis. tahun buku April-Maret dulu tercatat
                # sebagai tahun tanggal akhirnya): pindahkan ke tahun/periode yang benar, jangan buat duplikat
                lap = LaporanKeuangan.objects.filter(emiten=e, periode_laporan=h['periode_laporan']).first()
                if lap is not None:
                    pindah = f" [dipindah dari {lap.tahun} {lap.periode}]"
                    lap.tahun, lap.periode = h['tahun'], h['periode']
            if lap and self.o['tanpa_timpa']:
                return f"{h['kode']} {h['tahun']} {h['periode']} sudah ada (dilewati)"
            baru = lap is None
            vals = dict(periode_laporan=h['periode_laporan'], tanggal_rilis=h['tanggal_rilis'], mata_uang=h['mata_uang'],
                        skala=h['skala'], sudah_diaudit=h['diaudit'], is_konsolidasi=True,
                        kurs_laporan=D(h.get('kurs'), 6))
            if baru:
                lap = LaporanKeuangan.objects.create(emiten=e, tahun=h['tahun'], periode=h['periode'], **vals)
            else:
                for k, v in vals.items():
                    setattr(lap, k, v)
                lap.save()
            # salinan laporan yang sama (tanggal akhir periode sama) di tahun/periode lain = hasil impor lama yang salah tahun
            dup = LaporanKeuangan.objects.filter(emiten=e, periode_laporan=h['periode_laporan']).exclude(pk=lap.pk)
            if dup.exists():
                pindah += f" [duplikat {', '.join(f'{d.tahun} {d.periode}' for d in dup)} dihapus]"
                dup.delete()

            saham = self._saham(e, h)
            n, x, c = h['neraca'], h['laba_rugi'], h['arus_kas']
            LaporanLabaRugi.objects.update_or_create(laporan_keuangan=lap, defaults=dict(
                penjualan=D(x['penjualan']), cogs=D(x['cogs']), beban_operasional=D(x['beban_operasional']),
                beban_keuangan=D(x['beban_keuangan']), penghasilan_lainnya=D(x['penghasilan_lainnya']),
                beban_lainnya=D(x['beban_lainnya']), laba_sebelum_pajak=D(x['laba_sebelum_pajak']),
                beban_pajak=D(x['beban_pajak']), laba_bersih=D(x['laba_bersih']), laba_bersih_induk=D(x['laba_bersih_induk'])))
            # aset tetap & goodwill hanya ditimpa bila file IDX memuatnya (nilai isian manual tidak dikosongkan)
            tambahan = {k: D(n[k]) for k in ('aset_tetap', 'goodwill') if n.get(k) is not None}
            Neraca.objects.update_or_create(laporan_keuangan=lap, defaults=dict(
                **tambahan,
                kas=D(n['kas']), piutang_usaha=D(n['piutang_usaha']), persediaan=D(n['persediaan']),
                aset_lancar=D(n['aset_lancar']), total_aset=D(n['total_aset']),
                utang_jangka_pendek=D(n['utang_jangka_pendek']), liabilitas_jangka_panjang=D(n['liabilitas_jangka_panjang']),
                utang_berbunga=D(n['utang_berbunga']), total_utang=D(n['total_utang']), total_ekuitas=D(n['total_ekuitas']),
                ekuitas_induk=D(n['ekuitas_induk']), jumlah_lembar_saham=D(saham)))
            ak_obj, _ = LaporanArusKas.objects.update_or_create(laporan_keuangan=lap, defaults=dict(
                arus_kas_operasi=D(c['arus_kas_operasi']), arus_kas_investasi=D(c['arus_kas_investasi']),
                arus_kas_pendanaan=D(c['arus_kas_pendanaan']), capex=D(c.get('capex')), dividen_dibayar=D(c.get('dividen_dibayar')),
                arus_kas_bebas=None))
            ak_obj.save()     # hitung ulang arus kas bebas = CFO - capex
            self._ringkasan(e, lap, h, saham)
        # catatan segmen (Breakdown) dibaca terpisah: kegagalannya tidak boleh membatalkan laporan utama
        seg = ''
        try:
            from stock_app.management import idx_segmen as S
            from stock_app.management.commands.import_segmen_idx import simpan_segmen
            rows = S.baca_segmen(path)
            if rows:
                dibuat, _ = simpan_segmen(lap, rows)
                seg = f" [Breakdown: {dibuat} baris]"
        except Exception as ex:
            seg = f" [Breakdown dilewati: {type(ex).__name__}: {ex}]"
        catatan = ''.join(f" [{c}]" for c in h.get('catatan') or [])
        if h['mata_uang'] != 'IDR':
            catatan += f" [kurs Rp {h['kurs']:,.0f}]" if h.get('kurs') else " [kurs tidak dicantumkan di laporan]"
        jenis = f" ({h['jenis']})" if h['jenis'] in ('BANK', 'ASURANSI', 'PEMBIAYAAN', 'EFEK') else ''
        return (f"{h['kode']} {h['tahun']} {h['periode']} {h['mata_uang']} (satuan {h['skala']:,}){jenis} "
                f"{'baru' if baru else 'diperbarui'}{pindah}{info}{catatan}{seg}")

    def _emiten(self, h):
        p = h['profil']
        e = ProfilPerusahaan.objects.filter(emiten=h['kode']).first()
        info = ''
        klas = None
        if p['sektor']:
            sk, sub, ind, subind = nama_indonesia(
                p['sektor'], p['subsektor'] or p['sektor'], p['industri'] or p['subsektor'] or p['sektor'],
                p['subindustri'] or p['industri'] or p['sektor'])
            klas, _ = KlasifikasiIndustri.objects.get_or_create(sektor=sk, subsektor=sub, industri=ind, subindustri=subind)
        kelompok = KELOMPOK_JENIS.get(h['jenis'])
        if e is None:
            papan = next((v for k, v in PAPAN.items() if k in p['papan'].lower()), 'UTAMA')
            e = ProfilPerusahaan.objects.create(
                emiten=h['kode'], nama=(p['nama'] or h['kode'])[:200], klasifikasi=klas, papan_pencatatan=papan,
                bidang_usaha_utama=p['subindustri'] or p['industri'], kelompok_usaha=kelompok or 'UMUM')
            return e, ' [emiten baru dibuat]'
        ubah = []
        if e.klasifikasi_id is None and klas:
            e.klasifikasi = klas
            ubah.append('klasifikasi')
        if kelompok and e.kelompok_usaha == 'UMUM':
            e.kelompok_usaha = kelompok
            ubah.append('kelompok_usaha')
        if ubah:
            e.save(update_fields=ubah)
            info = f" [profil dilengkapi: {', '.join(ubah)}]"
        return e, info

    def _saham(self, e, h):
        """Jumlah saham beredar (lembar asli): dari laporan terdekat di database; cadangan: laba induk / EPS."""
        ada = (Neraca.objects.filter(laporan_keuangan__emiten=e, jumlah_lembar_saham__gt=0)
               .exclude(laporan_keuangan__tahun=h['tahun'], laporan_keuangan__periode=h['periode'])
               .select_related('laporan_keuangan'))
        ada = sorted(ada, key=lambda nr: (abs(nr.laporan_keuangan.tahun - h['tahun']),
                                          abs(URUT[nr.laporan_keuangan.periode] - URUT[h['periode']])))
        if ada:
            return float(ada[0].jumlah_lembar_saham)
        eps, laba = h['eps'], h['laba_rugi']['laba_bersih_induk']
        if eps and eps > 0 and laba:
            est = laba * h['skala'] / eps
            if 1e6 <= est <= 5e12:
                return round(est)
        lama = Neraca.objects.filter(laporan_keuangan__emiten=e, laporan_keuangan__tahun=h['tahun'],
                                     laporan_keuangan__periode=h['periode']).first()
        return float(lama.jumlah_lembar_saham) if lama else 0.0

    def _ringkasan(self, e, lap, h, saham):
        n, x, c = h['neraca'], h['laba_rugi'], h['arus_kas']
        if e.tipe_laporan == 'STANDAR':
            RingkasanKeuangan.sinkronkan(lap)
            return
        r = RingkasanKeuangan.objects.filter(laporan_keuangan=lap).first()
        if r and r.sumber == 'MANUAL' and not r.catatan.startswith(('Impor Cheat Sheet', CATATAN)):
            return      # hasil edit manual Anda tidak ditimpa
        RingkasanKeuangan.objects.update_or_create(laporan_keuangan=lap, defaults=dict(
            pendapatan_total=D(x['penjualan']), laba_sebelum_pajak=D(x['laba_sebelum_pajak']),
            laba_bersih=D(x['laba_bersih']), laba_bersih_induk=D(x['laba_bersih_induk']),
            total_aset=D(n['total_aset']), total_liabilitas=D(n['total_utang']), total_ekuitas_induk=D(n['ekuitas_induk']),
            arus_kas_operasi=D(c['arus_kas_operasi']), jumlah_lembar_saham=D(saham), sumber='MANUAL', catatan=CATATAN))
