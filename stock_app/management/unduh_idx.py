"""Logika murni unduh laporan keuangan Excel (XBRL) terbaru dari IDX (tanpa Django, tanpa jaringan).

Pengambilan data lewat jaringan dilakukan pemanggil (perintah `unduh_laporan_idx`, lewat Chrome karena IDX diproteksi
Cloudflare) dan disuntikkan ke sini sebagai dua fungsi:
    ambil_json(url)   -> objek JSON (dict/list)
    ambil_berkas(url) -> bytes, atau None bila berkas tidak ada (404)
Keduanya boleh melempar `Diblokir` (IDX menolak; berhenti total) atau `GalatJaringan` (sementara; emiten itu dilewati).
Dengan begitu seluruh pemilihan periode, pemilihan lampiran, dan penyimpanan berkas bisa diuji tanpa internet.
"""
import datetime as dt
import json
import os
import re
import time
from urllib.parse import quote

BASIS = 'https://www.idx.co.id'
POLA_KODE = re.compile(r'^[A-Z0-9]{2,6}$')

# periode laporan -> (nilai parameter API, angka romawi di nama berkas, nama folder statis IDX, bulan akhir periode)
PERIODE = {
    'tw1': ('tw1', 'I', 'TW1', 3),
    'tw2': ('tw2', 'II', 'TW2', 6),
    'tw3': ('tw3', 'III', 'TW3', 9),
    'audit': ('audit', 'Tahunan', 'Audit', 12),
}
URUT_PERIODE = ('audit', 'tw3', 'tw2', 'tw1')   # dari akhir tahun ke awal tahun


class Diblokir(Exception):
    """IDX menolak permintaan (Cloudflare/403/429). Tidak ada gunanya melanjutkan ke emiten lain."""


class GalatJaringan(Exception):
    """Gagal sementara untuk satu permintaan; emiten itu dilewati, yang lain tetap dicoba."""


class CacheTidakAda:
    """Ingatan 'laporan ini belum ada di IDX' (disimpan di berkas JSON di folder unduhan) agar jalan berikutnya tidak menanyakan
    ulang ratusan emiten yang memang belum menerbitkan laporan, yang juga memicu pemblokiran. Hanya hasil bersih yang diingat
    (IDX menjawab sah tetapi tanpa lampiran), tidak untuk galat jaringan."""

    def __init__(self, path=None, hari=3, sekarang=None):
        self.path, self.detik, self._sekarang = path, hari * 86400, sekarang or time.time
        self.data = {}
        if path:
            try:
                with open(path, encoding='utf-8') as f:
                    d = json.load(f)
                self.data = d if isinstance(d, dict) else {}
            except (OSError, ValueError):
                self.data = {}

    @staticmethod
    def _k(kode, tahun, kunci):
        return f"{kode}|{tahun}|{kunci}"

    def kosong(self, kode, tahun, kunci):
        t = self.data.get(self._k(kode, tahun, kunci))
        return isinstance(t, (int, float)) and self._sekarang() - t < self.detik

    def catat(self, kode, tahun, kunci):
        self.data[self._k(kode, tahun, kunci)] = self._sekarang()

    def lupakan(self, kode, tahun, kunci):
        self.data.pop(self._k(kode, tahun, kunci), None)

    def simpan(self):
        if not self.path:
            return
        batas = self._sekarang() - self.detik
        self.data = {k: t for k, t in self.data.items() if isinstance(t, (int, float)) and t >= batas}
        try:
            with open(self.path, 'w', encoding='utf-8') as f:
                json.dump(self.data, f)
        except OSError:
            pass


def kode_valid(kode):
    return bool(POLA_KODE.match(kode or ''))


def daftar_kode(teks):
    """'bbca, tlkm  swat' -> ['BBCA', 'TLKM', 'SWAT'] (tanpa duplikat). Melempar ValueError bila ada kode yang tidak sah."""
    hasil = []
    for k in re.split(r'[\s,;]+', (teks or '').upper()):
        if not k:
            continue
        if not kode_valid(k):
            raise ValueError(f"Kode emiten tidak sah: {k} (2-6 huruf/angka).")
        if k not in hasil:
            hasil.append(k)
    return hasil


def kandidat_periode(hari_ini, jumlah=5):
    """Periode laporan yang sudah berakhir pada `hari_ini`, terbaru dulu: [(tahun, kunci_periode)].
    Contoh 2026-11-29 -> (2026,'tw3'), (2026,'tw2'), (2026,'tw1'), (2025,'audit'), (2025,'tw3')."""
    hasil = []
    for tahun in range(hari_ini.year, hari_ini.year - 4, -1):
        for kunci in URUT_PERIODE:
            bulan = PERIODE[kunci][3]
            akhir = dt.date(tahun, 12, 31) if bulan == 12 else (dt.date(tahun, bulan + 1, 1) - dt.timedelta(days=1))
            if akhir < hari_ini:
                hasil.append((tahun, kunci))
        if len(hasil) >= jumlah:
            break
    return hasil[:jumlah]


def kandidat_pilihan(hari_ini, tahun=None, kunci=None, jumlah=5):
    """Periode yang dicoba menurut pilihan pengguna.
    Keduanya kosong = periode terbaru otomatis; hanya `kunci` = tahun terbaru yang periode itu sudah berakhir;
    hanya `tahun` = semua periode tahun itu (akhir tahun dulu); keduanya = satu periode saja."""
    if kunci is not None and kunci not in PERIODE:
        raise ValueError("Periode harus tw1, tw2, tw3, atau audit.")
    if tahun is not None and not (2000 <= int(tahun) <= hari_ini.year + 1):
        raise ValueError(f"Tahun tidak masuk akal: {tahun}.")
    if tahun is None and kunci is None:
        return kandidat_periode(hari_ini, jumlah)
    if tahun is None:
        cocok = [t for t in kandidat_periode(hari_ini, 20) if t[1] == kunci]
        return cocok[:1] or [(hari_ini.year - 1, kunci)]
    if kunci is None:
        return [(int(tahun), k) for k in URUT_PERIODE]
    return [(int(tahun), kunci)]


def nama_berkas(kode, tahun, kunci):
    return f"FinancialStatement-{tahun}-{PERIODE[kunci][1]}-{kode}.xlsx"


def url_api(kode, tahun, kunci, basis=BASIS):
    return (f"{basis}/primary/ListedCompany/GetFinancialReport?indexFrom=1&pageSize=20&year={tahun}"
            f"&reportType=rdf&EmitenType=s&periode={PERIODE[kunci][0]}&kodeEmiten={kode}&SortColumn=KodeEmiten&SortOrder=asc")


def url_statis(kode, tahun, kunci, basis=BASIS):
    """Alamat berkas menurut pola folder statis IDX (cadangan bila API tidak memberi lampiran)."""
    return (f"{basis}/Portals/0/StaticData/ListedCompanies/Corporate_Actions/New_Info_JSX/Jenis_Informasi/"
            f"01_Laporan_Keuangan/02_Soft_Copy_Laporan_Keuangan//Laporan%20Keuangan%20Tahun%20{tahun}/"
            f"{PERIODE[kunci][2]}/{kode}/{nama_berkas(kode, tahun, kunci)}")


def url_lampiran(file_path, basis=BASIS):
    """File_Path dari API (path relatif atau URL penuh) -> URL absolut; spasi diubah menjadi %20."""
    p = (file_path or '').strip().replace('\\', '/')
    if not p:
        return None
    if not re.match(r'^https?://', p, re.I):
        p = basis + ('' if p.startswith('/') else '/') + p
    return quote(p, safe=":/%?&=#~@+,;")


def _hasil_api(data):
    """Daftar 'Results' dari jawaban API (toleran terhadap variasi nama kunci)."""
    if isinstance(data, list):
        return data
    if not isinstance(data, dict):
        return []
    for k in ('Results', 'results', 'Data', 'data'):
        v = data.get(k)
        if isinstance(v, list):
            return v
    return []


def pilih_xlsx(data, kode, tahun, kunci):
    """Pilih lampiran Excel laporan keuangan dari jawaban GetFinancialReport -> (url_path, nama) atau None.
    Dipilih FinancialStatement-<tahun>-<romawi>-<KODE>.xlsx bila ada; kalau tidak, lampiran .xlsx pertama
    dari entri berkode yang sama (instance.zip, PDF, dan lampiran lain diabaikan)."""
    target = nama_berkas(kode, tahun, kunci).lower()
    cadangan = None
    for r in _hasil_api(data):
        if not isinstance(r, dict):
            continue
        kode_r = str(r.get('KodeEmiten') or r.get('kodeEmiten') or '').strip().upper()
        if kode_r and kode_r != kode:
            continue
        for a in (r.get('Attachments') or r.get('attachments') or []):
            if not isinstance(a, dict):
                continue
            path = a.get('File_Path') or a.get('file_path') or ''
            nama = str(a.get('File_Name') or a.get('file_name') or os.path.basename(path.replace('\\', '/'))).strip()
            ext = str(a.get('File_Type') or os.path.splitext(nama)[1] or os.path.splitext(path)[1]).lower().lstrip('.')
            if ext != 'xlsx' or not path:
                continue
            if os.path.basename(path.replace('\\', '/')).lower() == target or nama.lower() == target:
                return path, nama
            if cadangan is None and nama.lower().startswith('financialstatement'):
                cadangan = (path, nama)
    return cadangan


def adalah_xlsx(isi):
    return isinstance(isi, (bytes, bytearray)) and len(isi) > 1000 and bytes(isi[:4]) == b'PK\x03\x04'


def tulis_atomik(path, isi):
    """Tulis lewat berkas sementara lalu ganti; di Windows berkas tujuan bisa terkunci sesaat, jadi diulang."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sementara = path + '.unduh'
    try:
        with open(sementara, 'wb') as f:
            f.write(isi)
        for percobaan in range(6):
            try:
                os.replace(sementara, path)
                return
            except PermissionError:
                if percobaan == 5:
                    raise
                time.sleep(0.5)
    finally:
        if os.path.exists(sementara):
            try:
                os.remove(sementara)
            except OSError:
                pass


def unduh_terbaru(kode, ambil_json, ambil_berkas, folder, hari_ini=None, ulang=False, simpan=True, jumlah=5, basis=BASIS, tahun=None, periode=None,
                  cache=None, konteks=None):
    """Cari dan unduh laporan Excel terbaru satu emiten ke `folder`.

    Mulai dari periode terbaru yang sudah berakhir; satu periode:
      1. berkas bernama sama sudah ada di folder  -> selesai ('ada'), kecuali `ulang`;
      2. tanya API IDX; bila ada lampiran xlsx -> unduh;
      3. bila API kosong, coba alamat statis;
      4. tidak ada -> periode berikutnya yang lebih lama.
    `cache` (CacheTidakAda) = lewati periode yang baru-baru ini sudah dipastikan belum ada; `konteks` (dict bersama antar emiten)
    mengingat bahwa API IDX sudah terbukti memberi lampiran, sehingga jawaban API kosong dipercaya dan alamat statis tidak dicoba lagi.
    Hasil: dict(kode, status, tahun, periode, nama, path, url, ukuran, catatan)
      status = 'baru' (diunduh/ditimpa) | 'ada' (sudah ada di folder) | 'akan_diunduh' (simulasi) | 'tidak_ada'.
    Melempar Diblokir / GalatJaringan dari pemanggil bila IDX menolak."""
    hari_ini = hari_ini or dt.date.today()
    dicoba = []
    for tahun, kunci in kandidat_pilihan(hari_ini, tahun, periode, jumlah):
        nama = nama_berkas(kode, tahun, kunci)
        path = os.path.join(folder, nama)
        dicoba.append(f"{tahun} {kunci}")
        if os.path.isfile(path) and not ulang:
            return dict(kode=kode, status='ada', tahun=tahun, periode=kunci, nama=nama, path=path, url=None,
                        ukuran=os.path.getsize(path), catatan='sudah ada di folder')
        if cache is not None and not ulang and cache.kosong(kode, tahun, kunci):
            dicoba[-1] += ' (diingat belum ada)'
            continue
        url = None
        json_sah = True
        try:
            ketemu = pilih_xlsx(ambil_json(url_api(kode, tahun, kunci, basis)), kode, tahun, kunci)
        except (ValueError, TypeError):      # jawaban bukan JSON yang bisa dibaca: anggap kosong, coba alamat statis
            ketemu, json_sah = None, False
        if ketemu:
            url = url_lampiran(ketemu[0], basis)
            if konteks is not None:
                konteks['api_ok'] = True
        isi = ambil_berkas(url) if url else None
        if not adalah_xlsx(isi):
            if json_sah and not ketemu and konteks is not None and konteks.get('api_ok'):
                isi = None      # API terbukti bekerja untuk emiten lain dan menjawab kosong: laporan ini memang belum terbit
            else:
                url = url_statis(kode, tahun, kunci, basis)
                isi = ambil_berkas(url)
        if not adalah_xlsx(isi):
            if cache is not None and json_sah:
                cache.catat(kode, tahun, kunci)
            continue
        if cache is not None:
            cache.lupakan(kode, tahun, kunci)
        if not simpan:
            return dict(kode=kode, status='akan_diunduh', tahun=tahun, periode=kunci, nama=nama, path=path, url=url,
                        ukuran=len(isi), catatan='simulasi: tidak disimpan')
        tulis_atomik(path, isi)
        return dict(kode=kode, status='baru', tahun=tahun, periode=kunci, nama=nama, path=path, url=url,
                    ukuran=len(isi), catatan='diunduh')
    return dict(kode=kode, status='tidak_ada', tahun=None, periode=None, nama=None, path=None, url=None, ukuran=0,
                catatan='tidak ditemukan untuk ' + ', '.join(dicoba))


def ringkas(hasil):
    """Daftar hasil -> {status: jumlah}."""
    r = {}
    for h in hasil:
        r[h['status']] = r.get(h['status'], 0) + 1
    return r


def coba_json(teks):
    """Teks jawaban -> objek JSON; ValueError bila bukan JSON (mis. halaman tantangan Cloudflare)."""
    t = (teks or '').lstrip()
    if t[:1] not in ('{', '['):
        raise ValueError('bukan JSON')
    return json.loads(t)


def argumen_perintah(kode, kering=False, ulang=False, tanpa_impor=False, tahun=None, periode=None):
    """Masukan layar -> (daftar kode sah, argumen untuk perintah `unduh_laporan_idx`). ValueError bila kode tidak sah."""
    daftar = daftar_kode(kode)
    if len(daftar) > 50:
        raise ValueError("Maksimal 50 kode sekali jalan; kosongkan kolom kode untuk semua emiten.")
    a = []
    if daftar:
        a += ['--kode', ','.join(daftar)]
    tahun = str(tahun).strip() if tahun not in (None, '') else ''
    periode = (periode or '').strip().lower()
    if tahun:
        if not (tahun.isdigit() and 2000 <= int(tahun) <= dt.date.today().year + 1):
            raise ValueError("Tahun harus berupa angka 4 digit, mis. 2026.")
        a += ['--tahun', tahun]
    if periode:
        if periode not in PERIODE:
            raise ValueError("Periode harus Q1, Q2, Q3, atau Tahunan.")
        a += ['--periode', periode]
    if kering:
        a.append('--kering')
    if ulang:
        a.append('--ulang')
    if tanpa_impor:
        a.append('--tanpa-impor')
    return daftar, a
