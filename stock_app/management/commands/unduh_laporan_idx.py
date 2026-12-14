"""Unduh laporan keuangan Excel (XBRL) TERBARU dari IDX ke folder "../file import/file lk excel", lalu perbarui database dari file itu.

  python manage.py unduh_laporan_idx --kode SWAT,CASS      # satu atau beberapa emiten
  python manage.py unduh_laporan_idx                        # semua emiten aktif di database (lama; ada jeda antar permintaan)
  python manage.py unduh_laporan_idx --kode SWAT --kering   # lihat file apa yang akan diunduh, tidak menyimpan/mengimpor
  python manage.py unduh_laporan_idx --kode SWAT --tanpa-impor   # unduh saja
  python manage.py unduh_laporan_idx --kode SWAT --ulang    # unduh ulang walau berkas sudah ada
  python manage.py unduh_laporan_idx --kode SWAT --tahun 2025 --periode audit   # periode tertentu (tw1|tw2|tw3|audit)

Periode terbaru dicari otomatis (Q3 -> Q2 -> Q1 -> tahunan tahun lalu ...). Berkas yang sudah ada di folder dilewati,
kecuali --ulang. IDX diproteksi Cloudflare, jadi pengambilan memakai Chrome (undetected-chromedriver) seperti sync_profiles:
sebuah jendela Chrome terbuka; bila muncul captcha, selesaikan di jendela itu. Bila IDX tetap menolak, unduh berkasnya
secara manual dari situs IDX dan unggah lewat menu Impor Data > Unggah berkas.
"""
import base64
import datetime as dt
import random
import re
import time

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

import os

from stock_app.management import unduh_idx as U
from stock_app.management.folder_impor import folder_impor
from stock_app.models import ProfilPerusahaan

URL_HALAMAN = "https://www.idx.co.id/id/perusahaan-tercatat/laporan-keuangan-dan-tahunan"
TANDA_CLOUDFLARE = ('just a moment', 'cloudflare', 'attention required', 'verify you are human')

JS_JSON = """
const selesai = arguments[arguments.length - 1];
fetch(arguments[0], {credentials: 'same-origin', headers: {'Accept': 'application/json'}})
  .then(r => r.text().then(t => selesai({s: r.status, t: t})))
  .catch(e => selesai({s: 0, t: String(e)}));
"""
JS_BERKAS = """
const selesai = arguments[arguments.length - 1];
fetch(arguments[0], {credentials: 'same-origin'}).then(async r => {
  if (!r.ok) { selesai({s: r.status, b: ''}); return; }
  const buf = new Uint8Array(await r.arrayBuffer());
  let bin = ''; const n = 0x8000;
  for (let i = 0; i < buf.length; i += n) bin += String.fromCharCode.apply(null, buf.subarray(i, i + n));
  selesai({s: r.status, b: btoa(bin)});
}).catch(e => selesai({s: 0, b: '', e: String(e)}));
"""
JEDA_ISTIRAHAT_SETIAP = 40       # permintaan; lalu istirahat panjang supaya tidak dikira bot
MAKS_PEMULIHAN = 4               # berapa kali sekali jalan boleh memulihkan diri dari pemblokiran sebelum menyerah
PESAN_BLOKIR = ("IDX menolak permintaan (Cloudflare). Selesaikan captcha di jendela Chrome lalu jalankan lagi, "
                "atau unduh berkasnya manual dari situs IDX dan unggah lewat Impor Data > Unggah berkas.")


class Command(BaseCommand):
    help = "Unduh laporan keuangan Excel terbaru dari IDX ke '../file import/file lk excel' lalu impor ke database."

    def add_arguments(self, parser):
        parser.add_argument('--kode', default='', help="Kode emiten dipisah koma (kosong = semua emiten aktif di database).")
        parser.add_argument('--folder', help="Folder tujuan (default: file import/file lk excel).")
        parser.add_argument('--kering', action='store_true', help="Simulasi: cari berkas di IDX, tidak menyimpan dan tidak mengimpor.")
        parser.add_argument('--tanpa-impor', action='store_true', help="Hanya unduh; jangan perbarui database.")
        parser.add_argument('--tahun', type=int, default=None, help="Tahun laporan (kosong = otomatis).")
        parser.add_argument('--periode', default='', choices=['', 'tw1', 'tw2', 'tw3', 'audit'], help="Periode: tw1/tw2/tw3/audit=tahunan (kosong = terbaru otomatis).")
        parser.add_argument('--ulang', action='store_true', help="Unduh ulang walau berkas sudah ada di folder.")
        parser.add_argument('--batas', type=int, default=0, help="Maksimal emiten sekali jalan (0 = semua).")
        parser.add_argument('--jeda', type=float, default=2.5, help="Jeda dasar antar permintaan, detik (default 2.5).")
        parser.add_argument('--chrome-versi', type=int, default=156, help="Versi utama Chrome (0 = deteksi otomatis).")
        parser.add_argument('--tunggu-captcha', type=int, default=180, help="Detik menunggu Anda menyelesaikan captcha (default 180).")
        parser.add_argument('--basis-url', default=U.BASIS, help="Alamat dasar situs IDX (ubah bila IDX memindahkan domain).")

    # ------------------------------------------------------------------
    def handle(self, *a, **o):
        try:
            kode = U.daftar_kode(o['kode'])
        except ValueError as e:
            raise CommandError(str(e))
        if not kode:
            kode = list(ProfilPerusahaan.objects.filter(is_aktif=True).order_by('emiten').values_list('emiten', flat=True))
            if not kode:
                raise CommandError("Tidak ada emiten di database. Isi --kode atau jalankan sync_profiles dulu.")
        if o['batas'] > 0:
            kode = kode[:o['batas']]
        folder = o['folder'] or folder_impor('file lk excel', alias=('file laporan keuangan',))
        self.o = o
        self._permintaan = 0
        self._pulih = 0
        self._cache = U.CacheTidakAda(os.path.join(folder, '.unduh_idx.json'), hari=3)
        self._konteks = {}
        try:
            U.kandidat_pilihan(dt.date.today(), o['tahun'], o['periode'] or None)
        except ValueError as e:
            raise CommandError(str(e))
        self.stdout.write(f"Mengunduh laporan terbaru {len(kode)} emiten ke: {folder}" + (" (simulasi)" if o['kering'] else ""))

        driver = self._buka_browser(o['chrome_versi'])
        hasil, baru, gagal = [], [], {}
        selesai = 0
        try:
            self.stdout.write("Pemanasan: membuka halaman IDX…")
            driver.get(o['basis_url'] + URL_HALAMAN[len(U.BASIS):])
            self._tunggu_cloudflare(driver, o['tunggu_captcha'])
            ambil_json = lambda url: self._json(driver, url)           # noqa: E731
            ambil_berkas = lambda url: self._berkas(driver, url)       # noqa: E731
            for i, k in enumerate(kode, 1):
                try:
                    h = U.unduh_terbaru(k, ambil_json, ambil_berkas, folder, ulang=o['ulang'], simpan=not o['kering'], basis=o['basis_url'],
                                      tahun=o['tahun'], periode=o['periode'] or None, cache=self._cache, konteks=self._konteks)
                except U.GalatJaringan as e:
                    gagal[k] = str(e)
                    self.stdout.write(self.style.WARNING(f"[{i}/{len(kode)}] {k}: gagal sementara ({e}); dilewati."))
                    continue
                hasil.append(h)
                selesai = i
                self._laporkan(i, len(kode), h)
                if h['status'] == 'baru':
                    baru.append(h)
        except U.Diblokir as e:
            sisa = kode[selesai:]
            pesan = (f"{e} Sisa {len(sisa)} emiten belum diproses (mulai dari {sisa[0] if sisa else '-'}). "
                     "Jalankan lagi nanti: yang sudah ada dilewati dan yang belum terbit diingat 3 hari, jadi lanjutnya cepat.")
            self.stdout.write(self.style.ERROR(f"Berhenti: {pesan}"))
            gagal['(semua)'] = pesan
        finally:
            self._cache.simpan()
            try:
                driver.quit()
            except Exception:
                pass

        r = U.ringkas(hasil)
        self.stdout.write(self.style.SUCCESS(
            f"Unduh selesai: {r.get('baru', 0)} baru, {r.get('ada', 0)} sudah ada, {r.get('akan_diunduh', 0)} akan diunduh (simulasi), "
            f"{r.get('tidak_ada', 0)} tidak ditemukan, {len(gagal)} gagal."))
        if not o['kering'] and not o['tanpa_impor'] and baru:
            self.stdout.write(f"Memperbarui database dari {len(baru)} berkas baru…")
            for h in baru:
                try:
                    call_command('import_laporan_idx', '--file', h['path'], stdout=self.stdout, stderr=self.stderr)
                except (CommandError, SystemExit) as e:
                    self.stdout.write(self.style.WARNING(f"  Impor {h['nama']} gagal: {e}"))
        elif not baru and not o['kering']:
            self.stdout.write("Tidak ada berkas baru, database tidak diubah (untuk memaksa impor ulang berkas lama, pakai menu Impor Data > Unggah berkas).")
        lain = [k for k in gagal if k != '(semua)']
        if lain:
            self.stdout.write(self.style.WARNING(f"Gagal sementara (coba lagi nanti): {', '.join(lain)}"))
        if '(semua)' in gagal:
            raise CommandError(gagal['(semua)'])

    def _laporkan(self, i, n, h):
        tag = f"[{i}/{n}] {h['kode']}"
        if h['status'] == 'tidak_ada':
            self.stdout.write(self.style.WARNING(f"{tag}: {h['catatan']}"))
        else:
            self.stdout.write(f"{tag}: {h['nama']} — {h['catatan']} ({max(1, h['ukuran'] // 1024)} KB)")

    # ------------------------------------------------------------------ browser (pola sama dengan sync_profiles)
    def _buka_browser(self, versi):
        try:
            import undetected_chromedriver as uc
        except ImportError:
            raise CommandError("Paket 'undetected-chromedriver' belum terpasang: pip install undetected-chromedriver selenium. "
                               "Atau unduh berkas manual dari IDX dan unggah lewat Impor Data > Unggah berkas.")

        def coba(v):
            return uc.Chrome(options=uc.ChromeOptions(), version_main=v or None)
        try:
            return coba(versi)
        except Exception as e:
            m = re.search(r'Current browser version is (\d+)', str(e))
            if m and int(m[1]) != versi:
                self.stdout.write(self.style.WARNING(f"Versi Chrome sebenarnya {m[1]}, mencoba ulang…"))
                try:
                    return coba(int(m[1]))
                except Exception as e2:
                    raise CommandError(f"Gagal membuka Chrome: {e2}")
            raise CommandError(f"Gagal membuka Chrome: {e}")

    def _teks(self, driver):
        try:
            return driver.execute_script("return document.body ? document.body.innerText : ''") or ''
        except Exception:
            return ''

    def _tunggu_cloudflare(self, driver, detik):
        batas = time.time() + detik
        pernah = False
        while time.time() < batas:
            isi = self._teks(driver).lower()
            if isi and not any(t in isi[:600] for t in TANDA_CLOUDFLARE):
                return
            if not pernah:
                self.stdout.write(self.style.WARNING(f"    Menunggu Cloudflare/captcha (maks {detik} dtk)… selesaikan di jendela Chrome bila diminta."))
                pernah = True
            time.sleep(2)
        raise U.Diblokir(PESAN_BLOKIR)

    def _jeda(self):
        self._permintaan += 1
        time.sleep(self.o['jeda'] * random.uniform(1.0, 1.6))
        if self._permintaan % JEDA_ISTIRAHAT_SETIAP == 0:
            detik = random.uniform(15, 30)
            self.stdout.write(f"    (istirahat {detik:.0f} dtk agar tidak dianggap bot; {self._permintaan} permintaan)")
            time.sleep(detik)

    def _pulihkan(self, driver):
        """IDX menolak: dinginkan dulu, muat ulang halaman IDX (selesaikan captcha di Chrome bila muncul), lalu lanjut."""
        self._pulih += 1
        if self._pulih > MAKS_PEMULIHAN:
            raise U.Diblokir(PESAN_BLOKIR)
        detik = random.uniform(20, 40) * self._pulih
        self.stdout.write(self.style.WARNING(
            f"    IDX menolak permintaan. Pemulihan {self._pulih}/{MAKS_PEMULIHAN}: istirahat {detik:.0f} dtk, lalu muat ulang halaman IDX "
            f"(bila ada captcha, selesaikan di jendela Chrome)…"))
        time.sleep(detik)
        try:
            driver.get(self.o['basis_url'] + URL_HALAMAN[len(U.BASIS):])
        except Exception as e:
            raise U.GalatJaringan(f"browser: {type(e).__name__}")
        self._tunggu_cloudflare(driver, self.o['tunggu_captcha'])
        time.sleep(random.uniform(3, 6))

    def _json(self, driver, url):
        while True:
            try:
                return self._json_sekali(driver, url)
            except U.Diblokir:
                self._pulihkan(driver)       # melempar Diblokir lagi bila batas pemulihan habis

    def _json_sekali(self, driver, url):
        self._jeda()
        try:
            driver.set_script_timeout(40)
            r = driver.execute_async_script(JS_JSON, url)
        except Exception as e:
            raise U.GalatJaringan(f"browser: {type(e).__name__}")
        s, t = (r or {}).get('s'), (r or {}).get('t', '')
        if s in (403, 429, 503) or (s == 200 and t.lstrip()[:1] not in ('{', '[') and any(x in t.lower()[:600] for x in TANDA_CLOUDFLARE)):
            raise U.Diblokir(PESAN_BLOKIR)
        if s != 200:
            raise U.GalatJaringan(f"IDX membalas {s or 'tanpa jawaban'}")
        return U.coba_json(t)

    def _berkas(self, driver, url):
        while True:
            try:
                return self._berkas_sekali(driver, url)
            except U.Diblokir:
                self._pulihkan(driver)

    def _berkas_sekali(self, driver, url):
        self._jeda()
        try:
            driver.set_script_timeout(120)
            r = driver.execute_async_script(JS_BERKAS, url)
        except Exception as e:
            raise U.GalatJaringan(f"browser: {type(e).__name__}")
        s = (r or {}).get('s')
        if s in (429, 503):
            raise U.Diblokir(PESAN_BLOKIR)
        if s in (403, 404):      # 403 juga dipakai server statis untuk berkas yang tidak ada; pemblokiran sudah terdeteksi di _json
            return None
        if s != 200:
            raise U.GalatJaringan(f"IDX membalas {s or 'tanpa jawaban'} untuk berkas")
        return base64.b64decode(r.get('b') or '')
