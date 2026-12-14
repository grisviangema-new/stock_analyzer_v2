"""Penjalan proses impor/sinkron dari antarmuka web (menggantikan langkah-langkah di mulai.ps1).

Satu tugas dijalankan sekali dalam satu waktu, di thread latar; hasilnya (log + status per langkah)
dibaca antarmuka lewat GET /api/impor/tugas/. Perintah yang dijalankan sama dengan yang di terminal.
"""
import os
import sys
import threading
import time
import traceback
from datetime import datetime

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connections

# kunci -> (judul, keterangan, perintah, apakah mendukung --kering)
KATALOG = [
    ('makro', 'Update data makro', 'Indikator makro mingguan dari API gratis (butuh internet).', 'sinkron_makro', True),
    ('laporan_idx', 'Import laporan IDX', "File Excel laporan keuangan resmi IDX di folder '../file import/file lk excel' (laba rugi, neraca, arus kas, segmen).", 'import_laporan_idx', True),
    ('laporan_pdf', 'Import PDF laporan keuangan', "PDF laporan keuangan di folder '../file import/file lk pdf': semua catatan (teks Indonesia/Inggris, tabel angka) dan surat penjelasan BEI.", 'import_laporan_pdf', True),
    ('segmen_pdf', 'Simpan segmen PDF ke Breakdown', "Memasukkan catatan segmen dari PDF yang sudah diimpor ke tab Segmen & kurs, hanya bila laporan periodenya ada dan angkanya cocok.", 'import_segmen_pdf', True),
    ('annual_report', 'Import annual report', "PDF laporan tahunan di '../file import/file annual report/<KODE>/', disimpan per halaman berlabel bab.", 'import_annual_report', True),
    ('hsc', 'Import HSC dari folder', "File .pdf di folder '../file import/file hsc'. Untuk unggah satu file, pakai kotak di bawah.", 'import_hsc', True),
    ('ringkasan', 'Import ringkasan saham', "File .xlsx 'Ringkasan Saham-YYYYMMDD' di folder '../file import/file ringkasan saham' (harian, semua kolom).", 'import_ringkasan_saham', True),
    ('kepemilikan', 'Import kepemilikan >5%', "File .xlsx kepemilikan efek >5% (SID) di folder '../file import/file data kepemilikan saham'; hanya perubahan yang dicatat.", 'import_kepemilikan', True),
    ('harga', 'Sinkron harga saham', 'Harga dari Yahoo Finance; bisa memakan beberapa menit (butuh internet).', 'sinkron_harga', True),
    ('cheatsheet', 'Import Cheat Sheet', "Workbook di folder '../file import/file cheat sheet'. Bila bersandi, atur variabel CHEATSHEET_PASSWORD lebih dulu.", 'import_cheatsheet', True),
    ('klasifikasi', 'Rapikan nama sektor', 'Menyeragamkan sektor ganda (kode IDX / Inggris / Indonesia) ke nama Indonesia.', 'rapikan_klasifikasi', True),
    ('kelompok', 'Atur kelompok usaha', 'Menetapkan kelompok usaha emiten dari klasifikasi IDX.', 'atur_kelompok_usaha', True),
    ('kpi', 'Muat katalog KPI', 'Mengisi katalog KPI per kelompok usaha (aman diulang).', 'muat_kpi_awal', False),
    ('migrate', 'Migrasi database', 'Membuat atau memperbarui tabel (aman diulang).', 'migrate', False),
]
# Urutan sama dengan mulai.ps1 (migrasi sudah dijalankan saat aplikasi dinyalakan).
URUTAN_SEMUA = ['makro', 'laporan_idx', 'laporan_pdf', 'annual_report', 'hsc', 'ringkasan', 'kepemilikan', 'harga']
_PERINTAH = {k: (j, p, kering) for k, j, _, p, kering in KATALOG}

BATAS_LOG = 60_000
_kunci = threading.Lock()
_job = None


class Sibuk(Exception):
    pass


_lokal = threading.local()


class _Pengalih:
    """Pengganti sys.stdout/sys.stderr. Tulisan dari thread proses impor masuk ke log tugas; thread lain (log server Django,
    permintaan web) tetap ke tujuan aslinya. (contextlib.redirect_stdout bersifat global dan menelan log thread lain.)"""
    def __init__(self, asli):
        self.asli = asli

    def write(self, s):
        log = getattr(_lokal, 'log', None)
        return log.write(s) if log is not None else self.asli.write(s)

    def flush(self):
        if getattr(_lokal, 'log', None) is None:
            self.asli.flush()

    def __getattr__(self, nama):
        return getattr(self.asli, nama)


def _pasang_pengalih():
    for nama in ('stdout', 'stderr'):
        if not isinstance(getattr(sys, nama), _Pengalih):
            setattr(sys, nama, _Pengalih(getattr(sys, nama)))


class _Log:
    """Penampung keluaran perintah; juga dipakai sebagai stdout/stderr."""
    def __init__(self, job):
        self.job = job

    def write(self, s):
        if not s:
            return 0
        self.job['log'] = (self.job['log'] + s)[-BATAS_LOG:]
        return len(s)

    def flush(self):
        pass

    def isatty(self):
        return False


def _argumen(kunci, kering, minggu, riwayat_tahun):
    _, nama, bisa_kering = _PERINTAH[kunci]
    a = []
    if kunci == 'makro':
        a = ['--seed', '--minggu', str(minggu)]
    elif kunci == 'harga':
        a = ['--jika-usang-hari', '3', '--riwayat-tahun', str(riwayat_tahun)]
    elif kunci == 'migrate':
        a = ['--noinput']
    if kering and bisa_kering:
        a.append('--kering')
    return nama, a


def _jalankan(job, daftar, kering, minggu, riwayat_tahun):
    log = _Log(job)
    _pasang_pengalih()
    _lokal.log = log
    try:
        for langkah in job['langkah']:
            kunci = langkah['kunci']
            langkah['status'] = 'berjalan'
            t0 = time.time()
            if langkah.get('perintah'):          # langkah khusus (unggah satu berkas)
                nama, args = langkah['perintah'], list(langkah.get('args') or [])
            else:
                nama, args = _argumen(kunci, kering, minggu, riwayat_tahun)
            log.write(f"\n==> {langkah['judul']}  (python manage.py {nama} {' '.join(args)})\n")
            try:
                call_command(nama, *args, stdout=log, stderr=log)
                langkah['status'] = 'ok'
            except SystemExit as e:
                langkah['status'] = 'ok' if not e.code else 'gagal'
                langkah['galat'] = '' if not e.code else f'keluar dengan kode {e.code}'
            except CommandError as e:   # galat yang diharapkan (pesan sudah jelas): tanpa traceback
                langkah['status'] = 'gagal'
                langkah['galat'] = str(e)
            except Exception as e:  # satu langkah gagal tidak menghentikan langkah berikutnya (seperti mulai.ps1)
                langkah['status'] = 'gagal'
                langkah['galat'] = f'{type(e).__name__}: {e}'
                log.write(traceback.format_exc()[-1500:] + "\n")
            langkah['detik'] = round(time.time() - t0, 1)
            if langkah.get('galat'):
                log.write(f"[GAGAL] {langkah['galat']}\n")
        job['status'] = 'ada_galat' if any(l['status'] == 'gagal' for l in job['langkah']) else 'selesai'
    finally:
        _lokal.log = None
        job['selesai'] = datetime.now().isoformat(timespec='seconds')
        connections.close_all()


def mulai(kunci_tugas, kering=False, minggu=8, riwayat_tahun=5):
    """Mulai satu atau beberapa langkah berurutan. Melempar Sibuk bila masih ada yang berjalan, ValueError bila kunci salah."""
    global _job
    daftar = []
    for k in kunci_tugas:
        if k == 'semua':
            daftar.extend(URUTAN_SEMUA)
        elif k in _PERINTAH:
            daftar.append(k)
        else:
            raise ValueError(f"Tugas tidak dikenal: {k}")
    daftar = list(dict.fromkeys(daftar))
    if not daftar:
        raise ValueError("Pilih minimal satu tugas.")
    minggu = max(1, min(int(minggu), 520))
    riwayat_tahun = max(1, min(int(riwayat_tahun), 30))
    return _mulai_job([{'kunci': k, 'judul': _PERINTAH[k][0]} for k in daftar], bool(kering), minggu, riwayat_tahun)


def _mulai_job(langkah, kering, minggu=8, riwayat_tahun=5):
    """langkah = [{kunci, judul, (perintah, args)}]. Satu job dalam satu waktu."""
    global _job
    with _kunci:
        if _job and _job['status'] == 'berjalan':
            raise Sibuk("Masih ada proses yang berjalan.")
        _job = {
            'id': int(time.time() * 1000), 'status': 'berjalan', 'kering': bool(kering), 'log': '',
            'mulai': datetime.now().isoformat(timespec='seconds'), 'selesai': None,
            'langkah': [{'status': 'menunggu', 'detik': None, 'galat': '', **l} for l in langkah],
        }
        t = threading.Thread(target=_jalankan, args=(_job, None, bool(kering), minggu, riwayat_tahun), daemon=True)
        t.start()
        return _job


def mulai_perintah(langkah, kering=False):
    """Jalankan perintah khusus berurutan, mis. [{'kunci':'unggah:ringkasan','judul':'Ringkasan Saham-2026.xlsx','perintah':'import_ringkasan_saham','args':['--file','...']}]."""
    return _mulai_job(langkah, kering)


def sibuk():
    return bool(_job and _job['status'] == 'berjalan')


def status():
    return _job


def katalog():
    return [{'kunci': k, 'judul': j, 'keterangan': ket, 'perintah': p, 'bisa_kering': kr} for k, j, ket, p, kr in KATALOG]
