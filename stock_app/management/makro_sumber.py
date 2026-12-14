"""Pengambil data makro dari API gratis + pengelompokan mingguan.

Hanya memakai pustaka standar Python (tanpa 'requests'). Dipakai oleh `python manage.py sinkron_makro`;
aplikasi web TIDAK memanggil API luar sama sekali, hanya membaca database.

Sumber:
  FRED         https://fred.stlouisfed.org  (butuh API key gratis: FRED_API_KEY di environment atau settings.py)
               yield US Treasury, suku bunga, inflasi AS, yield SBN 10Y versi OECD (bulanan), dll.
  FRANKFURTER  https://frankfurter.dev      (tanpa key; kurs referensi ECB harian)
  YAHOO        Yahoo Finance chart API       (tanpa key; TIDAK resmi -> bisa berubah/diblokir sewaktu-waktu)
               harga komoditas (futures), indeks, DXY.
  MANUAL       tidak diunduh; diisi lewat menu Data Manual.

Kode sumber (kolom `kode_sumber` pada IndikatorMakro):
  FRED         'DGS10'  atau  'CPIAUCSL?units=pc1'  (opsi tambahan FRED setelah tanda ?)
  FRANKFURTER  'USD/IDR'
  YAHOO        'GC=F'
"""
import json
import os
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, quote, urlencode, urlparse
from urllib.request import Request, urlopen

UA = 'Mozilla/5.0 (compatible; MonitorSaham/1.0)'
OPSI_FRED_BOLEH = {'units', 'frequency', 'aggregation_method'}
SATU_MIKRO = Decimal('0.000001')


class GalatSumber(Exception):
    """Galat saat mengambil/membaca data dari sumber (pesannya aman ditampilkan; tidak memuat API key)."""


# ------------------------------------------------------------------ pembantu umum

def awal_minggu(tgl):
    """Senin pada minggu yang memuat tanggal (kunci minggu yang dipakai di database)."""
    return tgl - timedelta(days=tgl.weekday())


def ke_desimal(x):
    try:
        d = Decimal(str(x))
    except (InvalidOperation, ValueError):
        raise GalatSumber(f"Nilai tidak valid dari sumber: {x!r}")
    if not d.is_finite():
        raise GalatSumber(f"Nilai tidak valid dari sumber: {x!r}")
    return d.quantize(SATU_MIKRO)


def ke_mingguan(observasi):
    """[(tanggal, nilai), ...] -> {awal_minggu: (tanggal_terakhir, nilai_terakhir)}.
    Nilai mingguan = pengamatan TERAKHIR dalam minggu itu (Senin-Minggu), seperti penutupan mingguan."""
    hasil = {}
    for tgl, nilai in observasi:
        m = awal_minggu(tgl)
        if m not in hasil or tgl >= hasil[m][0]:
            hasil[m] = (tgl, nilai)
    return hasil


def pisah_kode(kode_sumber):
    """'CPIAUCSL?units=pc1' -> ('CPIAUCSL', {'units': 'pc1'}). Hanya opsi yang diizinkan yang dibawa."""
    kode, _, query = (kode_sumber or '').strip().partition('?')
    opsi = {k: v for k, v in parse_qsl(query) if k in OPSI_FRED_BOLEH}
    return kode.strip(), opsi


def _http_json(url, params=None, timeout=25):
    host = urlparse(url).netloc
    if params:
        url = f"{url}?{urlencode(params)}"
    req = Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    try:
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except HTTPError as e:
        raise GalatSumber(f"{host} menjawab HTTP {e.code}")
    except (URLError, TimeoutError, OSError) as e:
        raise GalatSumber(f"Tidak bisa terhubung ke {host} ({type(e).__name__})")
    except ValueError:
        raise GalatSumber(f"Jawaban {host} bukan JSON yang valid")


# ------------------------------------------------------------------ FRED

def parse_fred(data):
    if not isinstance(data, dict):
        raise GalatSumber("Jawaban FRED tidak dikenali")
    if data.get('error_message'):
        raise GalatSumber(f"FRED: {data['error_message']}")
    hasil = []
    for o in data.get('observations', []):
        v = o.get('value')
        if v in (None, '', '.'):
            continue  # FRED memakai '.' untuk data kosong (hari libur)
        hasil.append((date.fromisoformat(o['date']), ke_desimal(v)))
    return hasil


def ambil_fred(kode_sumber, dari, sampai, api_key=None):
    api_key = api_key or os.environ.get('FRED_API_KEY', '')
    if not api_key:
        raise GalatSumber("FRED_API_KEY belum diisi (gratis: https://fred.stlouisfed.org/docs/api/api_key.html)")
    seri, opsi = pisah_kode(kode_sumber)
    if not seri:
        raise GalatSumber("kode_sumber FRED kosong")
    params = {'series_id': seri, 'api_key': api_key, 'file_type': 'json',
              'observation_start': dari.isoformat(), 'observation_end': sampai.isoformat(), **opsi}
    return parse_fred(_http_json('https://api.stlouisfed.org/fred/series/observations', params))


# ------------------------------------------------------------------ Frankfurter

def parse_frankfurter(data, mata_uang):
    if not isinstance(data, dict):
        raise GalatSumber("Jawaban Frankfurter tidak dikenali")
    rates = data.get('rates')
    if not isinstance(rates, dict):
        raise GalatSumber("Frankfurter: tidak ada data kurs pada jawaban")
    hasil = []
    if mata_uang in rates and 'date' in data:  # bentuk satu tanggal
        return [(date.fromisoformat(data['date']), ke_desimal(rates[mata_uang]))]
    for tgl, kurs in rates.items():
        if isinstance(kurs, dict) and mata_uang in kurs:
            hasil.append((date.fromisoformat(tgl), ke_desimal(kurs[mata_uang])))
    return hasil


def ambil_frankfurter(kode_sumber, dari, sampai):
    try:
        basis, tujuan = [x.strip().upper() for x in kode_sumber.split('/')]
    except ValueError:
        raise GalatSumber("kode_sumber Frankfurter harus berbentuk 'USD/IDR'")
    hasil, awal = [], dari
    while awal <= sampai:  # potong per 80 hari agar tetap data harian
        akhir = min(awal + timedelta(days=79), sampai)
        a = min(awal, akhir - timedelta(days=1))
        data = _http_json(f'https://api.frankfurter.dev/v1/{a.isoformat()}..{akhir.isoformat()}',
                          {'base': basis, 'symbols': tujuan})
        hasil.extend(parse_frankfurter(data, tujuan))
        awal = akhir + timedelta(days=1)
    return hasil


# ------------------------------------------------------------------ Yahoo Finance

def parse_yahoo(data):
    chart = (data or {}).get('chart') if isinstance(data, dict) else None
    if not chart:
        raise GalatSumber("Jawaban Yahoo tidak dikenali")
    hasil_api = chart.get('result')
    if not hasil_api:
        err = chart.get('error') or {}
        raise GalatSumber(f"Yahoo: {err.get('description') or 'ticker tidak ditemukan / tanpa data'}")
    r = hasil_api[0]
    stempel = r.get('timestamp') or []
    quote_ = ((r.get('indicators') or {}).get('quote') or [{}])[0]
    close = quote_.get('close') or []
    selisih = int((r.get('meta') or {}).get('gmtoffset') or 0)
    hasil = []
    for t, c in zip(stempel, close):
        if c is None:
            continue
        tgl = (datetime.fromtimestamp(t, tz=timezone.utc) + timedelta(seconds=selisih)).date()
        hasil.append((tgl, ke_desimal(c)))
    return hasil


def ambil_yahoo(kode_sumber, dari, sampai):
    p1 = int(datetime(dari.year, dari.month, dari.day, tzinfo=timezone.utc).timestamp())
    p2 = int(datetime(sampai.year, sampai.month, sampai.day, tzinfo=timezone.utc).timestamp()) + 86400
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(kode_sumber.strip(), safe='')}"
    return parse_yahoo(_http_json(url, {'period1': p1, 'period2': p2, 'interval': '1d', 'events': 'history'}))


# ------------------------------------------------------------------ pintu masuk

def unduh(sumber, kode_sumber, dari, sampai, api_key=None):
    """Kembalikan [(tanggal, Decimal)] dari sumber yang dipilih. MANUAL -> []."""
    if sumber == 'FRED':
        return ambil_fred(kode_sumber, dari, sampai, api_key)
    if sumber == 'FRANKFURTER':
        return ambil_frankfurter(kode_sumber, dari, sampai)
    if sumber == 'YAHOO':
        return ambil_yahoo(kode_sumber, dari, sampai)
    if sumber == 'MANUAL':
        return []
    raise GalatSumber(f"Sumber '{sumber}' tidak dikenal")
