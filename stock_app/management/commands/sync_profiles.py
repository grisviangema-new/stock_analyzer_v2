"""Ambil profil emiten (klasifikasi, direksi, komisaris, pemegang saham, anak perusahaan) dari API IDX.

Letakkan di: stock_app/management/commands/sync_profiles.py  (logika murninya ada di stock_app/management/profil_idx.py)

Skema kerja:
  1. Ambil DAFTAR SELURUH emiten yang tercatat langsung dari IDX (cadangan: file Excel, lalu database).
  2. Tambahkan emiten baru ke database dan perbarui tanggal pencatatan, papan, nama dari daftar itu.
  3. Perbarui profil lengkap SETIAP emiten dalam daftar IDX (klasifikasi, pengurus, pemegang saham, anak perusahaan),
     walaupun sudah ada di database.

Pemakaian (dari folder yang berisi manage.py):
  python manage.py sync_profiles                     # seluruh emiten yang tercatat di IDX
  python manage.py sync_profiles --lanjutkan         # lanjutkan jalan yang terputus: lewati emiten yang sudah diperbarui hari ini
  python manage.py sync_profiles --emiten BBCA,TLKM  # hanya beberapa emiten
  python manage.py sync_profiles --hanya-baru        # hanya emiten yang belum punya klasifikasi (perilaku lama)
  python manage.py sync_profiles --batas 50          # maksimal 50 emiten per jalan
  python manage.py sync_profiles --tandai-delisting  # emiten di database yang tidak ada di daftar IDX ditandai tidak aktif
  python manage.py sync_profiles --rapikan-data      # perbaikan satu kali data lama (papan, alamat situs, catatan sampah)
  python manage.py sync_profiles --simpan-json json_idx   # simpan jawaban mentah API untuk diagnosis
"""
import json
import random
import re
import time
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from ..klasifikasi_rapi import nama_indonesia
from ...models import AnakPerusahaan, BoardMember, KlasifikasiIndustri, ProfilPerusahaan, Shareholder
from ..profil_idx import (
    DataTidakValid, baca_daftar_excel, baca_daftar_idx, ekstrak_profil, kode_valid, normalisasi_situs,
)

URL_HALAMAN = "https://www.idx.co.id/id/perusahaan-tercatat/profil-perusahaan-tercatat/"
URL_API = "https://www.idx.co.id/primary/ListedCompany/GetCompanyProfilesDetail?kodeEmiten={kode}&language=id-id"
# Daftar seluruh emiten; dicoba berurutan sampai ada yang berhasil.
URL_DAFTAR = (
    "https://www.idx.co.id/primary/ListedCompany/GetCompanyProfiles?emitenType=s&start=0&length=9999&language=id-id",
    "https://www.idx.co.id/primary/StockData/GetSecuritiesStock?start=0&length=9999&code=&sector=&board=&language=id-id",
)
MIN_DAFTAR_WAJAR = 300  # daftar IDX yang lebih pendek dari ini dianggap tidak lengkap
TANDA_CLOUDFLARE = ('just a moment', 'cloudflare', 'attention required', 'verify you are human')
TANGGAL_PLACEHOLDER = date(2000, 1, 1)  # nilai dummy yang dulu dipakai saat emiten dibuat dari Excel

JS_FETCH = """
const selesai = arguments[arguments.length - 1];
fetch(arguments[0], {credentials: 'same-origin', headers: {'Accept': 'application/json'}})
  .then(r => r.text().then(t => selesai({s: r.status, t: t})))
  .catch(e => selesai({s: 0, t: String(e)}));
"""


class GalatJaringan(Exception):
    """Gagal sementara (diblokir/timeout/bukan JSON): layak dicoba ulang."""


class Command(BaseCommand):
    help = "Scraping profil emiten dari API IDX (Excel daftar saham dipakai untuk menambah emiten baru)."

    def add_arguments(self, parser):
        parser.add_argument('--excel', default='', help="Cadangan bila daftar IDX gagal: path file Excel daftar saham (default: cari *saham*.xlsx).")
        parser.add_argument('--emiten', default='', help="Kode dipisah koma, mis. BBCA,TLKM (tanpa mengambil daftar penuh).")
        parser.add_argument('--hanya-baru', action='store_true', help="Hanya emiten yang belum punya klasifikasi (perilaku lama).")
        parser.add_argument('--lanjutkan', action='store_true', help="Lewati emiten yang sudah diperbarui hari ini (melanjutkan jalan yang terputus).")
        parser.add_argument('--tandai-delisting', action='store_true', help="Tandai tidak aktif emiten di database yang tidak ada di daftar IDX.")
        parser.add_argument('--batas', type=int, default=0, help="Maksimal emiten yang di-scraping dalam satu jalan (0 = semua).")
        parser.add_argument('--jeda', type=float, default=1.5, help="Jeda dasar antar permintaan, detik (acak 1x-1.6x; default 1.5).")
        parser.add_argument('--chrome-versi', type=int, default=156, help="Versi utama Chrome (0 = deteksi otomatis). Bila salah, versi yang benar dicoba otomatis.")
        parser.add_argument('--tunggu-captcha', type=int, default=180, help="Detik menunggu Anda menyelesaikan Cloudflare/captcha (default 180).")
        parser.add_argument('--simpan-json', default='', help="Folder untuk menyimpan jawaban mentah API (untuk diagnosis).")
        parser.add_argument('--rapikan-data', action='store_true', help="Perbaikan satu kali pada data lama lalu selesai.")

    # ------------------------------------------------------------------ alur utama
    def handle(self, *args, **o):
        if o['rapikan_data']:
            self._rapikan_data()
            return
        self._klas = {}
        self._json_dir = Path(o['simpan_json']) if o['simpan_json'] else None
        if self._json_dir:
            self._json_dir.mkdir(parents=True, exist_ok=True)
        kode = [k.strip().upper() for k in o['emiten'].split(',') if k.strip()]
        salah = [k for k in kode if not kode_valid(k)]
        if salah:
            raise CommandError(f"Kode emiten harus 4 karakter huruf/angka: {', '.join(salah)}")

        driver = self._buka_browser(o['chrome_versi'])
        gagal = {}
        sukses = anak_total = 0
        mulai = time.time()
        try:
            self.stdout.write("Pemanasan: membuka halaman IDX…")
            driver.get(URL_HALAMAN)
            self._tunggu_cloudflare(driver, o['tunggu_captcha'])

            # --- 1. daftar seluruh emiten (IDX -> Excel -> database)
            if kode:
                daftar_idx = None
                self._pastikan_ada(kode)
            else:
                daftar_idx = self._muat_daftar(driver, o)
                self._terapkan_daftar(daftar_idx, o['tandai_delisting'])
            urut = {d['kode'] for d in daftar_idx} if daftar_idx else None

            # --- 2. tentukan siapa yang diperbarui
            qs = ProfilPerusahaan.objects.order_by('emiten')
            if kode:
                qs = qs.filter(emiten__in=kode)
            elif urut is not None:
                qs = qs.filter(emiten__in=urut)
            if o['hanya_baru']:
                qs = qs.filter(klasifikasi__isnull=True)
            if o['lanjutkan']:
                awal_hari = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
                qs = qs.exclude(last_update__gte=awal_hari, klasifikasi__isnull=False)
            daftar = list(qs[:o['batas']] if o['batas'] > 0 else qs)
            if not daftar:
                self.stdout.write(self.style.SUCCESS("Tidak ada emiten yang perlu diperbarui."))
                return
            self.stdout.write(self.style.WARNING(f"Memperbarui profil {len(daftar)} emiten dari IDX…"))

            for i, company in enumerate(daftar, 1):
                try:
                    sukses += 1
                    anak_total += self._proses(driver, company, i, len(daftar), o)
                except KeyboardInterrupt:
                    raise
                except Exception as e:
                    sukses -= 1
                    gagal[company.emiten] = str(e)[:150]
                    self.stdout.write(self.style.ERROR(f"    -> {company.emiten} GAGAL: {gagal[company.emiten]}"))
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("\nDihentikan oleh pengguna. Yang sudah tersimpan tetap aman; lanjutkan dengan --lanjutkan."))
        finally:
            try:
                driver.quit()
            except Exception:
                pass

        menit = (time.time() - mulai) / 60
        self.stdout.write(self.style.SUCCESS(f"\nSELESAI: {sukses} berhasil, {len(gagal)} gagal ({menit:.1f} menit)."))
        if gagal:
            self.stdout.write("Gagal: " + ', '.join(sorted(gagal)) + "\nUlangi dengan: python manage.py sync_profiles --lanjutkan")
        if sukses >= 20 and anak_total == 0:
            self.stdout.write(self.style.WARNING(
                "Peringatan: tidak ada anak perusahaan yang tersimpan sama sekali. Kemungkinan nama kunci pada API berbeda; "
                "jalankan dengan --simpan-json json_idx --emiten BBCA lalu periksa berkasnya."))

    def _pastikan_ada(self, kode):
        ada = set(ProfilPerusahaan.objects.filter(emiten__in=kode).values_list('emiten', flat=True))
        ProfilPerusahaan.objects.bulk_create([
            ProfilPerusahaan(emiten=k, nama=f"PT {k}", alamat_kantor='', bidang_usaha_utama='', papan_pencatatan='UTAMA')
            for k in kode if k not in ada
        ])

    # ------------------------------------------------------------------ daftar emiten
    def _muat_daftar(self, driver, o):
        """Daftar seluruh emiten tercatat. Urutan sumber: API IDX -> Excel -> database."""
        for url in URL_DAFTAR:
            nama = url.split('?')[0].rsplit('/', 1)[-1]
            try:
                data = self._ambil_json(driver, url, o)
                if self._json_dir:
                    (self._json_dir / f"_daftar_{nama}.json").write_text(json.dumps(data, ensure_ascii=False)[:3_000_000], encoding='utf-8')
                daftar, ditolak = baca_daftar_idx(data)
                if len(daftar) < MIN_DAFTAR_WAJAR:
                    raise DataTidakValid(f"hanya {len(daftar)} emiten (kurang dari {MIN_DAFTAR_WAJAR}), dianggap tidak lengkap")
                self.stdout.write(self.style.SUCCESS(
                    f"Daftar IDX ({nama}): {len(daftar)} emiten tercatat" + (f", {len(ditolak)} kode ditolak (bukan 4 karakter)" if ditolak else "") + "."))
                return daftar
            except (GalatJaringan, DataTidakValid, ValueError, OSError) as e:
                self.stdout.write(self.style.WARNING(f"  Daftar dari {nama} gagal: {e}"))
        f = self._cari_excel(o['excel'])
        if f is not None:
            self.stdout.write(self.style.WARNING(f"Memakai file Excel {f.name} sebagai daftar emiten (IDX tidak bisa diakses)."))
            return self._baca_excel(f)
        self.stdout.write(self.style.WARNING("Excel tidak ada; memakai emiten yang sudah ada di database sebagai daftar."))
        return [{'kode': k, 'nama': '', 'tanggal': None, 'papan': None} for k in ProfilPerusahaan.objects.values_list('emiten', flat=True)]

    def _terapkan_daftar(self, daftar, tandai_delisting):
        """Tambah emiten baru; perbarui tanggal pencatatan/papan/nama dari daftar (sumber resmi)."""
        ada = {p.emiten: p for p in ProfilPerusahaan.objects.all()}
        baru, ubah = [], []
        for d in daftar:
            p = ada.get(d['kode'])
            if p is None:
                baru.append(ProfilPerusahaan(
                    emiten=d['kode'], nama=d['nama'] or f"PT {d['kode']}", alamat_kantor='', bidang_usaha_utama='',
                    tanggal_pencatatan=d['tanggal'], papan_pencatatan=d['papan'] or 'UTAMA'))
                continue
            berubah = False
            if d['tanggal'] and p.tanggal_pencatatan != d['tanggal']:
                p.tanggal_pencatatan, berubah = d['tanggal'], True
            if d['papan'] and p.papan_pencatatan != d['papan']:
                p.papan_pencatatan, berubah = d['papan'], True
            if d['nama'] and p.nama == f"PT {p.emiten}":
                p.nama, berubah = d['nama'], True
            if not p.is_aktif:
                p.is_aktif, berubah = True, True   # muncul lagi di daftar IDX
            if berubah:
                ubah.append(p)
        kode_idx = {d['kode'] for d in daftar}
        hilang = [p for k, p in ada.items() if k not in kode_idx]
        with transaction.atomic():
            ProfilPerusahaan.objects.bulk_create(baru)
            ProfilPerusahaan.objects.bulk_update(ubah, ['tanggal_pencatatan', 'papan_pencatatan', 'nama', 'is_aktif'], batch_size=200)
            if tandai_delisting and len(daftar) >= MIN_DAFTAR_WAJAR:
                ProfilPerusahaan.objects.filter(id__in=[p.id for p in hilang if p.is_aktif]).update(is_aktif=False)
        self.stdout.write(f"  {len(baru)} emiten baru, {len(ubah)} diperbarui (tanggal/papan/nama)." +
                          (f" {len(hilang)} emiten di database tidak ada di daftar IDX"
                           + (" (ditandai tidak aktif)." if tandai_delisting else " (gunakan --tandai-delisting untuk menandainya).") if hilang else ""))

    # ------------------------------------------------------------------ Excel (tanpa browser)
    def _cari_excel(self, path):
        if path:
            p = Path(path)
            if not p.is_file():
                raise CommandError(f"File Excel tidak ditemukan: {path}")
            return p
        kandidat = []
        for folder in {Path.cwd(), Path(settings.BASE_DIR), Path(settings.IMPORT_DIR)}:
            kandidat += [f for f in folder.glob('*.xlsx') if 'saham' in f.name.lower() and not f.name.startswith('~$')]
        return max(kandidat, key=lambda f: f.stat().st_mtime) if kandidat else None

    def _baca_excel(self, f):
        import pandas as pd
        try:
            df = pd.read_excel(f, dtype=object)
            daftar, ditolak = baca_daftar_excel(list(df.columns), df.values.tolist())
        except DataTidakValid as e:
            raise CommandError(str(e))
        except Exception as e:
            raise CommandError(f"Gagal membaca Excel {f.name}: {e}")
        self.stdout.write(f"Excel {f.name}: {len(daftar)} kode emiten" + (f" ({len(ditolak)} ditolak)" if ditolak else "") + ".")
        return daftar

    # ------------------------------------------------------------------ browser
    def _buka_browser(self, versi):
        try:
            import undetected_chromedriver as uc
        except ImportError:
            raise CommandError("Paket 'undetected-chromedriver' belum terpasang: pip install undetected-chromedriver selenium")

        def coba(v):
            opsi = uc.ChromeOptions()  # objek opsi tidak boleh dipakai ulang
            return uc.Chrome(options=opsi, version_main=v or None)
        try:
            return coba(versi)
        except Exception as e:
            m = re.search(r'Current browser version is (\d+)', str(e))
            if m and int(m[1]) != versi:  # versi Chrome di komputer berbeda dari yang diminta: pakai yang sebenarnya
                self.stdout.write(self.style.WARNING(f"Versi Chrome sebenarnya {m[1]}, mencoba ulang…"))
                try:
                    return coba(int(m[1]))
                except Exception as e2:
                    raise CommandError(f"Gagal membuka Chrome: {e2}")
            raise CommandError(f"Gagal membuka Chrome: {e}")

    def _teks_halaman(self, driver):
        try:
            return driver.execute_script("return document.body ? document.body.innerText : ''") or ''
        except Exception:
            return ''

    def _tunggu_cloudflare(self, driver, detik):
        """Tunggu sampai halaman tidak lagi menampilkan tantangan Cloudflare (Anda bisa menyelesaikan captcha di jendela Chrome)."""
        batas = time.time() + detik
        pernah = False
        while time.time() < batas:
            isi = self._teks_halaman(driver).lower()
            if isi and not any(t in isi[:600] for t in TANDA_CLOUDFLARE):
                return
            if not pernah:
                self.stdout.write(self.style.WARNING(f"    Menunggu Cloudflare/captcha (maks {detik} dtk)… selesaikan di jendela Chrome bila diminta."))
                pernah = True
            time.sleep(2)
        raise GalatJaringan("Cloudflare tidak terlewati dalam batas waktu")

    def _ambil_json(self, driver, url, o):
        """Cepat: fetch() dari dalam halaman IDX (tanpa memuat ulang halaman). Bila ditolak: pindah ke cara navigasi."""
        try:
            driver.set_script_timeout(40)
            r = driver.execute_async_script(JS_FETCH, url)
        except Exception:
            r = None
        if r and r.get('s') == 200 and r.get('t', '').lstrip()[:1] in ('{', '['):
            return json.loads(r['t'])
        # cadangan: navigasi langsung seperti skrip lama
        driver.get(url)
        self._tunggu_cloudflare(driver, o['tunggu_captcha'])
        isi = self._teks_halaman(driver).strip()
        if isi[:1] not in ('{', '['):
            raise GalatJaringan("Jawaban bukan JSON")
        return json.loads(isi)

    # ------------------------------------------------------------------ satu emiten
    def _proses(self, driver, company, i, total, o):
        kode = company.emiten
        self.stdout.write(f"[{i}/{total}] {kode}…")
        terakhir = None
        for percobaan in range(1, 4):
            try:
                time.sleep(o['jeda'] * random.uniform(1.0, 1.6))
                data = self._ambil_json(driver, URL_API.format(kode=kode), o)
            except (GalatJaringan, ValueError, OSError) as e:  # ValueError termasuk JSONDecodeError
                terakhir = e
                self.stdout.write(self.style.WARNING(f"    {e}. Percobaan {percobaan}/3"))
                time.sleep(3 * percobaan)
                continue
            if self._json_dir:
                (self._json_dir / f"{kode}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
            try:
                hasil = ekstrak_profil(data)
            except DataTidakValid as e:
                raise RuntimeError(f"data tidak valid: {e}")  # tidak diulang & database tidak disentuh
            ringkas = self._simpan(company, hasil)
            self.stdout.write(self.style.SUCCESS(
                f"    OK: {ringkas['board']} pengurus, {ringkas['pemegang']} pemegang saham, {ringkas['anak']} anak perusahaan."))
            return ringkas['anak']
        raise RuntimeError(f"gagal mengambil data ({terakhir})")

    @transaction.atomic
    def _simpan(self, company, h):
        p = h['profil']
        # --- klasifikasi (dengan cache agar tidak query berulang)
        if p['klasifikasi'][0]:
            klas = self._klas.get(p['klasifikasi'])
            if klas is None:
                sk, sub, ind, subind = nama_indonesia(*p['klasifikasi'][:4])
                klas, _ = KlasifikasiIndustri.objects.get_or_create(
                    sektor=sk, subsektor=sub, industri=ind, subindustri=subind)
                self._klas[p['klasifikasi']] = klas
            company.klasifikasi = klas
        # --- hanya menimpa bila API memberi nilai (jangan mengosongkan data yang sudah ada)
        if p['nama']:
            company.nama = p['nama']
        if p['alamat']:
            company.alamat_kantor = p['alamat']
        if p['situs']:
            company.situs = p['situs']
        if p['tanggal_pencatatan']:
            company.tanggal_pencatatan = p['tanggal_pencatatan']
        if p['bidang_usaha']:
            company.bidang_usaha_utama = p['bidang_usaha']
        if p['papan']:
            company.papan_pencatatan = p['papan']
        company.save()

        # --- pengurus: tambah yang baru; hapus yang sudah tidak ada HANYA bila API memberi daftar
        ada = {(b.nama, b.posisi): b for b in company.board_members.all()}
        baru_kunci = {(b['nama'], b['posisi']) for b in h['board']}
        BoardMember.objects.bulk_create([BoardMember(emiten=company, nama=n, posisi=ps) for n, ps in baru_kunci if (n, ps) not in ada])
        if baru_kunci:
            stale = [b for k, b in ada.items() if k not in baru_kunci]
            # pengurus yang sudah Anda beri catatan tidak dihapus: cukup ditandai tidak menjabat lagi
            BoardMember.objects.filter(id__in=[b.id for b in stale if not b.catatan_analisis.strip()]).delete()
            BoardMember.objects.filter(id__in=[b.id for b in stale if b.catatan_analisis.strip()]).update(is_aktif=False)

        # --- pemegang saham: perbarui yang ada (jumlah_saham/tanggal isian manual tidak disentuh)
        ada = {}
        for s in company.shareholders.all():
            ada.setdefault(s.nama, s)
        tambah, ubah = [], []
        for s in h['pemegang']:
            lama = ada.get(s['nama'])
            if lama is None:
                tambah.append(Shareholder(emiten=company, nama=s['nama'], tipe_pemegang_saham=s['tipe'],
                                          persentase_kepemilikan=s['persen'], pengendali=s['pengendali'], catatan=s['catatan']))
            else:
                lama.tipe_pemegang_saham, lama.persentase_kepemilikan = s['tipe'], s['persen']
                lama.pengendali, lama.catatan = s['pengendali'], s['catatan']
                ubah.append(lama)
        Shareholder.objects.bulk_create(tambah)
        Shareholder.objects.bulk_update(ubah, ['tipe_pemegang_saham', 'persentase_kepemilikan', 'pengendali', 'catatan'])
        if h['pemegang']:
            nama_baru = {s['nama'] for s in h['pemegang']}
            Shareholder.objects.filter(id__in=[s.id for n, s in ada.items() if n not in nama_baru]).delete()

        # --- anak perusahaan: yang diisi manual sebagai asosiasi/JV tidak ikut terhapus
        ada = {a.nama: a for a in company.anak_perusahaan.all()}
        tambah, ubah = [], []
        kolom = ['bidang_usaha', 'lokasi', 'mata_uang', 'jumlah_aset', 'satuan', 'status_operasi', 'tahun_komersil']
        for a in h['anak']:
            nilai = {k: a[k] for k in kolom}
            nilai['persentase_kepemilikan'] = a['persen']
            lama = ada.get(a['nama'])
            if lama is None:
                tambah.append(AnakPerusahaan(emiten=company, nama=a['nama'], **nilai))
            else:
                for k, v in nilai.items():
                    setattr(lama, k, v)
                ubah.append(lama)
        AnakPerusahaan.objects.bulk_create(tambah)
        AnakPerusahaan.objects.bulk_update(ubah, kolom + ['persentase_kepemilikan'])
        if h['anak']:
            nama_baru = {a['nama'] for a in h['anak']}
            AnakPerusahaan.objects.filter(id__in=[a.id for n, a in ada.items() if n not in nama_baru and a.jenis == 'ANAK' and not a.catatan_analisis.strip()]).delete()
        return {'board': len(baru_kunci), 'pemegang': len(h['pemegang']), 'anak': len(h['anak'])}

    # ------------------------------------------------------------------ perbaikan data lama (sekali jalan)
    @transaction.atomic
    def _rapikan_data(self):
        n_papan = ProfilPerusahaan.objects.filter(papan_pencatatan='AKselERASI').update(papan_pencatatan='AKSELERASI')
        ubah = []
        for p in ProfilPerusahaan.objects.exclude(situs__isnull=True).exclude(situs=''):
            baru = normalisasi_situs(p.situs)
            if baru != p.situs:
                p.situs = baru or None
                ubah.append(p)
        ProfilPerusahaan.objects.bulk_update(ubah, ['situs'], batch_size=200)
        n_sampah = 0
        for awalan in ('Afiliasi:', 'Independen:'):
            n_sampah += BoardMember.objects.filter(latar_belakang_dan_pengalaman__startswith=awalan).update(latar_belakang_dan_pengalaman=None)
        n_persen = 0
        for s in Shareholder.objects.all().iterator():
            bulat = s.persentase_kepemilikan.quantize(Decimal('0.01')) if hasattr(s.persentase_kepemilikan, 'quantize') else None
            if bulat is not None and bulat != s.persentase_kepemilikan:
                s.persentase_kepemilikan = bulat
                s.save(update_fields=['persentase_kepemilikan'])
                n_persen += 1
        self.stdout.write(self.style.SUCCESS(
            f"Dirapikan: {n_papan} papan 'AKselERASI'→'AKSELERASI', {len(ubah)} alamat situs diberi skema, "
            f"{n_sampah} catatan otomatis dibersihkan dari kolom latar belakang, {n_persen} persentase dibulatkan 2 desimal."))
