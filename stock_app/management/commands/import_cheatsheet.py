"""Impor data workbook "Cheat Sheet" (xlsx, boleh berkata sandi) ke database.

Yang diimpor (semua dalam Rp miliar -> skala 1_000_000_000):
  * Laporan keuangan tahunan (Q4) 2011..tahun lalu + laporan terkini (mis. Q2 2026): laba rugi, neraca, arus kas,
    serta RingkasanKeuangan. Kolom "ANLZ" (dianualisasi) otomatis dikembalikan ke angka periode.
  * Harga saham: penutupan akhir tiap tahun + harga terbaru (tanggal dari nama file / --tanggal-harga).
  * Dividen per saham (RiwayatDividen) dan rasio bank CAR/NIM/NPL/LDR/CASA/BOPO (NilaiKPI).
  * Emiten yang belum ada dibuat; emiten yang sudah ada TIDAK diubah (klasifikasi, alamat, tanggal & papan
    pencatatan dipertahankan), kecuali kelompok_usaha UMUM -> PERBANKAN untuk bank.

Aman dijalankan berulang. Laporan yang sudah ada dilewati kecuali:
  * datanya minim (laba_bersih_induk & ekuitas_induk kosong, ciri impor lama) -> dilengkapi otomatis;
  * --timpa (semua)  atau  --timpa-tahun 2026 (hanya tahun tertentu).

Contoh:
  python manage.py import_cheatsheet --password joinsmm --kering          # simulasi, tidak menyimpan
  python manage.py import_cheatsheet --password joinsmm
  python manage.py import_cheatsheet --file "D:\\data\\cs.xlsx" --timpa-tahun 2026
"""
import datetime as dt
import getpass
import glob
import os
import re
import sys
import threading
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Max, Q

from stock_app.management import cheatsheet_xlsx as cs
from stock_app.management.klasifikasi_rapi import subsektor_id
from stock_app.management.kpi_seed import KPI_AWAL
from stock_app.management.makro_seed import muat_indikator_makro
from stock_app.models import (
    DefinisiKPI, HargaSaham, IndikatorMakro, NilaiMakro, KlasifikasiIndustri, LaporanArusKas, LaporanKeuangan, LaporanLabaRugi, Neraca,
    NilaiKPI, ProfilPerusahaan, RingkasanKeuangan, RiwayatDividen,
)
from stock_app.management.office_dekripsi import DekripsiGagal, KataSandiSalah, buka_buffer

CATATAN = "Impor Cheat Sheet"
KODE_KPI_BANK = ('CAR', 'NIM', 'NPL_GROSS', 'NPL_NET', 'LDR', 'CASA', 'BOPO')


def D(v, d=2):
    if v is None:
        return None
    return Decimal(str(round(float(v), d)))


def potong(daftar, n=400):
    for i in range(0, len(daftar), n):
        yield daftar[i:i + n]


class Command(BaseCommand):
    help = "Impor laporan keuangan, harga, dividen, dan rasio bank dari workbook Cheat Sheet."

    def add_arguments(self, parser):
        parser.add_argument('--file', help="Path xlsx (default: file 'Q* Cheat Sheet*.xlsx' di folder file import/file cheat sheet).")
        parser.add_argument('--password', default=os.environ.get('CHEATSHEET_PASSWORD'),
                            help="Kata sandi file (atau variabel lingkungan CHEATSHEET_PASSWORD).")
        parser.add_argument('--periode', default=None, choices=['Q1', 'Q2', 'Q3', 'Q4'],
                            help="Periode laporan terkini (kolom ANLZ). Bila kosong dibaca dari nama file ('Q3 2026_Cheat Sheet...').")
        parser.add_argument('--tanggal-harga', help="YYYY-MM-DD untuk harga terbaru (default: dari nama file).")
        parser.add_argument('--emiten', help="Batasi ke kode tertentu, contoh BBCA,TLKM.")
        parser.add_argument('--timpa', action='store_true', help="Timpa SEMUA laporan yang sudah ada.")
        parser.add_argument('--timpa-tahun', type=int, nargs='*', default=[], help="Timpa laporan tahun tertentu.")
        parser.add_argument('--tanpa-harga', action='store_true')
        parser.add_argument('--tanpa-dividen', action='store_true')
        parser.add_argument('--tanpa-kpi', action='store_true')
        parser.add_argument('--tanpa-makro', action='store_true', help="Lewati data makro bulanan (sheet Reference).")
        parser.add_argument('--tanpa-cadangan', action='store_true', help="Jangan salin db.sqlite3 sebelum menulis.")
        parser.add_argument('--kering', action='store_true', help="Simulasi: hitung & laporkan, lalu batalkan.")

    # ------------------------------------------------------------------
    def handle(self, *a, **o):
        path = self._cari_file(o['file'])
        pw = o['password'] or self._sandi_dari_env()
        if not o['periode']:
            m = re.search(r'(?<![A-Za-z0-9])Q([1-4])(?![0-9])', os.path.basename(path), re.I)
            if not m:
                raise CommandError("Periode tidak terbaca dari nama file; tambahkan --periode Q1/Q2/Q3/Q4.")
            o['periode'] = 'Q' + m.group(1)
            self.stdout.write(f"Periode dibaca dari nama file: {o['periode']}")
        self.stdout.write(f"Membaca {path} ...")
        try:
            try:
                buf = buka_buffer(path, pw)
            except KataSandiSalah:
                if pw or not sys.stdin or not sys.stdin.isatty() or threading.current_thread() is not threading.main_thread():
                    # tanpa terminal (mis. dijalankan dari menu Impor Data) tidak boleh menunggu ketikan: berhenti dengan pesan jelas
                    raise KataSandiSalah("File bersandi. Isi CHEATSHEET_PASSWORD di berkas .env (lihat .env.contoh) atau pakai --password."
                                         if not pw else "Kata sandi salah.")
                pw = getpass.getpass("Kata sandi file Excel: ")
                buf = buka_buffer(path, pw)
            data = cs.baca_workbook(buf)
        except (KataSandiSalah, DekripsiGagal) as e:
            raise CommandError(str(e))
        db, bank, ref = data['database'], data['perbankan'], data['reference']
        if o['emiten']:
            pilih = {k.strip().upper() for k in o['emiten'].split(',')}
            db = {k: v for k, v in db.items() if k in pilih}
        if not db:
            raise CommandError("Tidak ada emiten yang terbaca dari sheet Database.")

        tahun_terkini = max((t for r in db.values() for t in r['anlz'].values()), default=None)
        tgl_harga = (dt.date.fromisoformat(o['tanggal_harga']) if o['tanggal_harga']
                     else cs.tanggal_dari_nama(os.path.basename(path), dt.date.today()))
        self.stdout.write(
            f"{len(db)} emiten di sheet Database, {len(bank)} bank di sheet Perbankan. "
            f"Periode terkini: {tahun_terkini} {o['periode']} (harga per {tgl_harga})."
        )
        if not o['kering'] and not o['tanpa_cadangan']:
            self._cadangan()

        ringkas = {}
        with transaction.atomic():
            ringkas['emiten'] = self._emiten(db, bank)
            peta = {e.emiten: e for e in ProfilPerusahaan.objects.filter(emiten__in=db.keys()).select_related('klasifikasi')}
            ringkas.update(self._laporan(db, peta, o, tahun_terkini))
            if not o['tanpa_harga']:
                ringkas['harga'] = self._harga(db, peta, tgl_harga, tahun_terkini)
            if not o['tanpa_dividen']:
                ringkas['dividen'] = self._dividen(db, peta, tahun_terkini)
            if not o['tanpa_kpi']:
                ringkas['kpi_bank'] = self._kpi_bank(bank, peta, o['periode'], tahun_terkini)
            if not o['tanpa_makro']:
                ringkas['makro'] = self._makro(data.get('makro') or {})
            if o['kering']:
                transaction.set_rollback(True)

        self.stdout.write(self.style.SUCCESS("\nRingkasan" + (" (SIMULASI, tidak disimpan)" if o['kering'] else "") + ":"))
        for k, v in ringkas.items():
            self.stdout.write(f"  {k}: {v}")
        if not o['kering']:
            self.stdout.write(
                "\nSaran berikutnya:\n"
                "  python manage.py sync_profiles      # lengkapi profil (klasifikasi, alamat, tanggal & papan pencatatan)\n"
                "  python manage.py muat_kpi_awal      # (jika belum) katalog KPI\n"
                "  python manage.py sinkron_harga      # harga mingguan tahun berjalan"
            )

    # ------------------------------------------------------------------
    def _sandi_dari_env(self):
        """CHEATSHEET_PASSWORD dari lingkungan atau berkas .env di folder proyek (bukan dicetak ke log)."""
        if os.environ.get('CHEATSHEET_PASSWORD'):
            return os.environ['CHEATSHEET_PASSWORD']
        try:
            with open(os.path.join(str(settings.BASE_DIR), '.env'), encoding='utf-8') as f:
                for l in f:
                    l = l.strip()
                    if l.startswith('CHEATSHEET_PASSWORD') and '=' in l:
                        return l.split('=', 1)[1].strip().strip('"').strip("'")
        except OSError:
            pass
        return None

    def _cari_file(self, f):
        if f:
            if not os.path.exists(f):
                raise CommandError(f"File tidak ditemukan: {f}")
            return f
        from stock_app.management.folder_impor import folder_impor
        base = str(settings.BASE_DIR)
        for pola in ('*Cheat*Sheet*.xlsx', '*cheat*sheet*.xlsx'):
            hit = []
            for d in (folder_impor('file cheat sheet'), base):
                hit += glob.glob(os.path.join(d, pola))
            hit = sorted(hit, key=os.path.getmtime, reverse=True)
            hit = [h for h in hit if not os.path.basename(h).startswith('~$')]
            if hit:
                return hit[0]
        raise CommandError("File cheat sheet tidak ditemukan di '../file import/file cheat sheet'; pakai --file.")

    def _cadangan(self):
        from django.core.management import call_command
        call_command('backup_database', catatan='sebelum-cheatsheet', stdout=self.stdout)

    # ------------------------------------------------------------------
    def _emiten(self, db, bank):
        ada = {e.emiten: e for e in ProfilPerusahaan.objects.all()}
        klas, baru = {}, []
        for kode, r in db.items():
            if kode in ada:
                continue
            sektor = cs.SEKTOR_IDX.get(r['sektor'], r['sektor'] or 'Lainnya')
            industri = r['subsektor'] or 'Lainnya'
            # kolom "subsektor" Cheat Sheet berisi nama industri (Inggris); sub-sektor memakai nama IDX-IC Indonesia
            kunci = (sektor, subsektor_id(sektor, industri), industri)
            if kunci not in klas:
                klas[kunci], _ = KlasifikasiIndustri.objects.get_or_create(
                    sektor=kunci[0], subsektor=kunci[1], industri=kunci[2], subindustri=kunci[2])
            baru.append(ProfilPerusahaan(
                emiten=kode, nama=(r['nama'] or f"PT {kode}")[:200], klasifikasi=klas[kunci],
                bidang_usaha_utama=r['subsektor'] or '', kelompok_usaha='PERBANKAN' if kode in bank else 'UMUM',
            ))
        ProfilPerusahaan.objects.bulk_create(baru, batch_size=300)
        naik = [e for k, e in ada.items() if k in bank and e.kelompok_usaha == 'UMUM']
        for e in naik:
            e.kelompok_usaha = 'PERBANKAN'
        if naik:
            ProfilPerusahaan.objects.bulk_update(naik, ['kelompok_usaha'], batch_size=300)
        return f"{len(baru)} dibuat, {len(naik)} dinaikkan ke kelompok PERBANKAN, sisanya tidak diubah"

    # ------------------------------------------------------------------
    def _laporan(self, db, peta, o, tahun_terkini):
        ids = [e.id for e in peta.values()]
        kunci_id = {}
        exist = {}
        for ch in potong(ids, 500):
            for l in LaporanKeuangan.objects.filter(emiten_id__in=ch).values('id', 'emiten_id', 'tahun', 'periode'):
                exist[(l['emiten_id'], l['tahun'], l['periode'])] = l['id']
        minim = set()
        for ch in potong(ids, 500):
            minim |= set(LaporanKeuangan.objects.filter(emiten_id__in=ch).filter(
                Q(laporan_laba_rugi__laba_bersih_induk__isnull=True) & Q(neraca__ekuitas_induk__isnull=True)
            ).values_list('id', flat=True))

        rencana, lompat_data = [], 0
        for kode, r in db.items():
            e = peta.get(kode)
            if not e:
                continue
            laps, lompat = cs.bangun_laporan(r, o['periode'])
            lompat_data += len(lompat)
            for lap in laps:
                kunci = (e.id, lap['tahun'], lap['periode'])
                lid = exist.get(kunci)
                if lid is None:
                    mode = 'baru'
                elif o['timpa'] or lap['tahun'] in o['timpa_tahun'] or lid in minim:
                    mode = 'timpa'
                else:
                    mode = 'lewati'
                rencana.append((e, lap, kunci, lid, mode))

        baru = [x for x in rencana if x[4] == 'baru']
        timpa = [x for x in rencana if x[4] == 'timpa']
        LaporanKeuangan.objects.bulk_create([
            LaporanKeuangan(emiten=e, tahun=lap['tahun'], periode=lap['periode'], periode_laporan=lap['periode_laporan'],
                            mata_uang='IDR', skala=cs.SKALA)
            for e, lap, _, _, _ in baru
        ], batch_size=300)
        # ambil id laporan baru
        for ch in potong(list({x[0].id for x in baru}), 500):
            for l in LaporanKeuangan.objects.filter(emiten_id__in=ch).values('id', 'emiten_id', 'tahun', 'periode'):
                kunci_id[(l['emiten_id'], l['tahun'], l['periode'])] = l['id']
        if timpa:
            objs = []
            for e, lap, kunci, lid, _ in timpa:
                objs.append(LaporanKeuangan(id=lid, emiten=e, tahun=lap['tahun'], periode=lap['periode'],
                                            periode_laporan=lap['periode_laporan'], mata_uang='IDR', skala=cs.SKALA))
            LaporanKeuangan.objects.bulk_update(objs, ['periode_laporan', 'mata_uang', 'skala'], batch_size=300)
        target = [(e, lap, (lid if lid else kunci_id[kunci])) for e, lap, kunci, lid, mode in rencana if mode != 'lewati']

        # hapus anak lama pada laporan yang ditimpa
        id_timpa = [x[3] for x in timpa]
        for ch in potong(id_timpa, 500):
            LaporanLabaRugi.objects.filter(laporan_keuangan_id__in=ch).delete()
            Neraca.objects.filter(laporan_keuangan_id__in=ch).delete()
            LaporanArusKas.objects.filter(laporan_keuangan_id__in=ch).delete()
            RingkasanKeuangan.objects.filter(laporan_keuangan_id__in=ch).filter(
                Q(sumber='AUTO') | Q(catatan__startswith=CATATAN)).delete()

        lr, nr, ak, rk = [], [], [], []
        ada_ringkasan = set()
        for ch in potong([t[2] for t in target], 500):
            ada_ringkasan |= set(RingkasanKeuangan.objects.filter(laporan_keuangan_id__in=ch)
                                 .values_list('laporan_keuangan_id', flat=True))
        for e, lap, lid in target:
            x, n, c = lap['laba_rugi'], lap['neraca'], lap['arus_kas']
            lr.append(LaporanLabaRugi(
                laporan_keuangan_id=lid, penjualan=D(x['penjualan']), cogs=D(x['cogs']),
                beban_operasional=D(x['beban_operasional']), penyusutan_amortisasi=D(x['penyusutan_amortisasi']),
                beban_keuangan=D(x['beban_keuangan']), laba_bersih=D(x['laba_bersih']),
                laba_bersih_induk=D(x['laba_bersih_induk'])))
            nr.append(Neraca(
                laporan_keuangan_id=lid, kas=D(n['kas']), piutang_usaha=D(n['piutang_usaha']), persediaan=D(n['persediaan']),
                aset_lancar=D(n['aset_lancar']), total_aset=D(n['total_aset']), utang_jangka_pendek=D(n['utang_jangka_pendek']),
                liabilitas_jangka_panjang=D(n['liabilitas_jangka_panjang']), utang_berbunga=D(n['utang_berbunga']),
                total_utang=D(n['total_utang']), total_ekuitas=D(n['total_ekuitas']), ekuitas_induk=D(n['ekuitas_induk']),
                jumlah_lembar_saham=D(n['jumlah_lembar_saham'])))
            ak.append(LaporanArusKas(
                laporan_keuangan_id=lid, arus_kas_operasi=D(c['arus_kas_operasi']),
                arus_kas_investasi=D(c['arus_kas_investasi']), arus_kas_pendanaan=D(c['arus_kas_pendanaan'])))
            if lid not in ada_ringkasan:
                standar = getattr(e, 'tipe_laporan', 'STANDAR') == 'STANDAR'
                rk.append(RingkasanKeuangan(
                    laporan_keuangan_id=lid, pendapatan_total=D(x['penjualan']), laba_bersih=D(x['laba_bersih']),
                    laba_bersih_induk=D(x['laba_bersih_induk']), total_aset=D(n['total_aset']),
                    total_liabilitas=D(n['total_utang']), total_ekuitas_induk=D(n['ekuitas_induk']),
                    arus_kas_operasi=D(c['arus_kas_operasi']), jumlah_lembar_saham=D(n['jumlah_lembar_saham']),
                    sumber='AUTO' if standar else 'MANUAL', catatan=CATATAN))
        for model, objs in ((LaporanLabaRugi, lr), (Neraca, nr), (LaporanArusKas, ak), (RingkasanKeuangan, rk)):
            # laporan baru bisa saja sudah punya anak (mis. dibuat manual): hindari duplikat OneToOne
            if model is not RingkasanKeuangan:
                ada = set()
                for ch in potong([ob.laporan_keuangan_id for ob in objs], 500):
                    ada |= set(model.objects.filter(laporan_keuangan_id__in=ch).values_list('laporan_keuangan_id', flat=True))
                objs = [ob for ob in objs if ob.laporan_keuangan_id not in ada]
            model.objects.bulk_create(objs, batch_size=300)
        return {
            'laporan': f"{len(baru)} baru, {len(timpa)} ditimpa/dilengkapi, "
                       f"{len(rencana) - len(baru) - len(timpa)} dilewati (sudah ada), {lompat_data} dilewati (data tidak lengkap)",
            'catatan_data': f"{sum(1 for x in target if x[1]['periode'] != 'Q4')} laporan periode terkini ({tahun_terkini}) diubah dari ANLZ ke angka periode",
        }

    # ------------------------------------------------------------------
    def _harga(self, db, peta, tgl_terkini, tahun_terkini):
        ids = [e.id for e in peta.values()]
        tahun_ada, terbaru = set(), {}
        for ch in potong(ids, 500):
            for r in HargaSaham.objects.filter(emiten_id__in=ch).values_list('emiten_id', 'tanggal__year').distinct():
                tahun_ada.add(r)
            for r in HargaSaham.objects.filter(emiten_id__in=ch).values('emiten_id').annotate(t=Max('tanggal')):
                terbaru[r['emiten_id']] = r['t']
        objs = []
        for kode, r in db.items():
            e = peta.get(kode)
            if not e:
                continue
            for tgl, px in cs.bangun_harga(r, tgl_terkini, tahun_terkini):
                if tgl.year == tahun_terkini:
                    if terbaru.get(e.id) and terbaru[e.id] >= tgl:
                        continue
                elif (e.id, tgl.year) in tahun_ada:
                    continue
                objs.append(HargaSaham(emiten=e, tanggal=tgl, close=D(px)))
        HargaSaham.objects.bulk_create(objs, batch_size=300, ignore_conflicts=True)
        return f"{len(objs)} baris (akhir tahun + harga terbaru; tahun yang sudah punya data tidak diubah)"

    def _dividen(self, db, peta, tahun_terkini):
        ids = [e.id for e in peta.values()]
        ada = set()
        for ch in potong(ids, 500):
            ada |= set(RiwayatDividen.objects.filter(emiten_id__in=ch).values_list('emiten_id', 'tahun_fiskal'))
        objs = []
        for kode, r in db.items():
            e = peta.get(kode)
            if not e:
                continue
            for th, dps, total, payout in cs.bangun_dividen(r, (tahun_terkini or dt.date.today().year + 1) - 1):
                if (e.id, th) in ada:
                    continue
                objs.append(RiwayatDividen(emiten=e, tahun_fiskal=th, jenis='FINAL', dividen_per_saham=D(dps),
                                           total_dividen=D(total), payout_ratio=D(payout)))
        RiwayatDividen.objects.bulk_create(objs, batch_size=300)
        return f"{len(objs)} baris dividen tahunan (DPS > 0)"

    def _kpi_bank(self, bank, peta, periode, tahun_terkini):
        if not bank:
            return "tidak ada sheet Perbankan"
        kpi = {}
        for kel, kode, nama, satuan, arah, desk in KPI_AWAL:
            if kode in KODE_KPI_BANK:
                kpi[kode], _ = DefinisiKPI.objects.update_or_create(
                    kode=kode, defaults=dict(nama=nama, kelompok_usaha=kel, satuan=satuan, arah_baik=arah, deskripsi=desk))
        ids = [peta[k].id for k in bank if k in peta]
        ada = set()
        for ch in potong(ids, 500):
            ada |= set(NilaiKPI.objects.filter(emiten_id__in=ch, kpi__in=kpi.values(), aset__isnull=True)
                       .values_list('emiten_id', 'kpi_id', 'tanggal_data'))
        objs = []
        for kode, r in bank.items():
            e = peta.get(kode)
            if not e:
                continue
            for k, tgl, nilai in cs.bangun_kpi_bank(r, periode, tahun_terkini):
                d = kpi.get(k)
                if d is None or (e.id, d.id, tgl) in ada:
                    continue
                objs.append(NilaiKPI(emiten=e, kpi=d, tanggal_data=tgl, nilai=D(nilai, 4),
                                     sumber_tipe='LAPORAN_AHLI', catatan=CATATAN))
        NilaiKPI.objects.bulk_create(objs, batch_size=300)
        return f"{len(objs)} nilai KPI dari {len(ids)} bank"

    def _makro(self, makro):
        """Data bulanan BI Rate, inflasi, M2, cadev, ULN, ekspor/impor/neraca dagang -> NilaiMakro (MANUAL).
        Nilai yang sudah ada pada minggu yang sama (mis. input manual Anda) tidak ditimpa."""
        if not makro:
            return "tidak ada data makro di sheet Reference"
        muat_indikator_makro()
        ind = {i.kode: i for i in IndikatorMakro.objects.filter(kode__in=makro.keys())}
        total, per = 0, []
        for kode, seri in makro.items():
            i = ind.get(kode)
            if not i:
                continue
            ada = {n.minggu_mulai: n for n in NilaiMakro.objects.filter(indikator=i)}
            objs, ubah = [], []
            for tgl, nilai in seri:
                minggu = NilaiMakro.awal_minggu(tgl)
                lama = ada.get(minggu)
                if lama is not None:
                    if lama.catatan == CATATAN and lama.nilai != D(nilai, 6):   # hasil impor sebelumnya: perbarui
                        lama.nilai = D(nilai, 6)
                        ubah.append(lama)
                    continue
                ada[minggu] = True
                objs.append(NilaiMakro(indikator=i, tanggal_data=tgl, minggu_mulai=minggu, nilai=D(nilai, 6),
                                       sumber_tipe='MANUAL', catatan=CATATAN))
            NilaiMakro.objects.bulk_create(objs, batch_size=300)
            if ubah:
                NilaiMakro.objects.bulk_update(ubah, ['nilai'], batch_size=300)
            total += len(objs)
            per.append(f"{kode}={len(objs)}" + (f"+{len(ubah)} diperbarui" if ubah else ''))
        return f"{total} nilai bulanan baru ({', '.join(per)})"
