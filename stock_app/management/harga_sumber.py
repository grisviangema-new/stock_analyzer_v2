"""Ambil & ringkas harga saham IDX dari Yahoo Finance (tanpa key, TIDAK resmi) untuk `sinkron_harga`.

Letakkan di: stock_app/management/harga_sumber.py

Kebijakan penyimpanan (agar database tetap ringan):
  - TAHUN BERJALAN : satu baris per MINGGU (Senin-Minggu). tanggal = hari bursa terakhir pada minggu itu;
                     open = pembukaan hari pertama, high/low = tertinggi/terendah minggu itu,
                     close = penutupan hari terakhir, volume = total volume minggu itu.
  - TAHUN SEBELUMNYA: hanya SATU baris per tahun = penutupan pada hari bursa terakhir tahun itu
                     (open/high/low/volume dikosongkan).
Fungsi di sini murni (tanpa Django) supaya mudah diuji.
"""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

try:  # dipakai sebagai bagian paket Django
    from .makro_sumber import GalatSumber, _http_json, awal_minggu
except ImportError:  # dipakai mandiri (uji)
    from makro_sumber import GalatSumber, _http_json, awal_minggu

DUA_DESIMAL = Decimal('0.01')


def ticker_yahoo(kode_emiten):
    """BBCA -> BBCA.JK (bursa Indonesia di Yahoo)."""
    return f"{kode_emiten.strip().upper()}.JK"


def _harga(x):
    if x is None:
        return None
    try:
        d = Decimal(str(x))
    except (InvalidOperation, ValueError):
        return None
    return d.quantize(DUA_DESIMAL) if d.is_finite() else None


def parse_yahoo_ohlcv(data):
    """JSON chart Yahoo -> [{'tanggal','open','high','low','close','volume'}] urut menaik; hari tanpa close dibuang."""
    chart = data.get('chart') if isinstance(data, dict) else None
    if not chart:
        raise GalatSumber("Jawaban Yahoo tidak dikenali")
    hasil_api = chart.get('result')
    if not hasil_api:
        err = chart.get('error') or {}
        raise GalatSumber(f"Yahoo: {err.get('description') or 'ticker tidak ditemukan / tanpa data'}")
    r = hasil_api[0]
    stempel = r.get('timestamp') or []
    q = ((r.get('indicators') or {}).get('quote') or [{}])[0]
    selisih = int((r.get('meta') or {}).get('gmtoffset') or 0)

    def kolom(nama):
        return q.get(nama) or [None] * len(stempel)

    o, h, l, c, v = kolom('open'), kolom('high'), kolom('low'), kolom('close'), kolom('volume')
    baris = []
    for i, t in enumerate(stempel):
        close = _harga(c[i]) if i < len(c) else None
        if close is None:
            continue
        tgl = (datetime.fromtimestamp(t, tz=timezone.utc) + timedelta(seconds=selisih)).date()
        baris.append({
            'tanggal': tgl,
            'open': _harga(o[i]) if i < len(o) else None,
            'high': _harga(h[i]) if i < len(h) else None,
            'low': _harga(l[i]) if i < len(l) else None,
            'close': close,
            'volume': int(v[i]) if i < len(v) and v[i] is not None else None,
        })
    baris.sort(key=lambda b: b['tanggal'])
    return baris


def ambil_harga_yahoo(kode_emiten, dari, sampai):
    p1 = int(datetime(dari.year, dari.month, dari.day, tzinfo=timezone.utc).timestamp())
    p2 = int(datetime(sampai.year, sampai.month, sampai.day, tzinfo=timezone.utc).timestamp()) + 86400
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(ticker_yahoo(kode_emiten), safe='')}"
    return parse_yahoo_ohlcv(_http_json(url, {'period1': p1, 'period2': p2, 'interval': '1d', 'events': 'history'}))


def ringkas_harga(baris, tahun_ini):
    """Harian -> baris yang disimpan sesuai kebijakan di atas. Mengembalikan list dict (urut tanggal)
    dengan kunci tambahan 'jenis': 'MINGGUAN' (tahun berjalan) atau 'AKHIR_TAHUN' (tahun lalu)."""
    per_tahun = {}
    for b in baris:
        per_tahun.setdefault(b['tanggal'].year, []).append(b)
    hasil = []
    for tahun, daftar in sorted(per_tahun.items()):
        daftar.sort(key=lambda b: b['tanggal'])
        if tahun < tahun_ini:
            akhir = daftar[-1]
            hasil.append({'tanggal': akhir['tanggal'], 'open': None, 'high': None, 'low': None,
                          'close': akhir['close'], 'volume': None, 'jenis': 'AKHIR_TAHUN'})
        elif tahun == tahun_ini:
            per_minggu = {}
            for b in daftar:
                per_minggu.setdefault(awal_minggu(b['tanggal']), []).append(b)
            for _, hari in sorted(per_minggu.items()):
                buka = next((x['open'] for x in hari if x['open'] is not None), None)
                tinggi = [x['high'] for x in hari if x['high'] is not None]
                rendah = [x['low'] for x in hari if x['low'] is not None]
                vol = [x['volume'] for x in hari if x['volume'] is not None]
                hasil.append({
                    'tanggal': hari[-1]['tanggal'], 'open': buka,
                    'high': max(tinggi) if tinggi else None, 'low': min(rendah) if rendah else None,
                    'close': hari[-1]['close'], 'volume': sum(vol) if vol else None, 'jenis': 'MINGGUAN',
                })
        # tahun di masa depan (tidak mungkin) diabaikan
    return hasil


def jendela_minggu(tgl):
    """Rentang (awal, akhir) minggu yang memuat tgl, dipotong di batas tahun supaya baris akhir tahun lalu tidak ikut terhapus."""
    senin = awal_minggu(tgl)
    awal = max(senin, date(tgl.year, 1, 1))
    akhir = min(senin + timedelta(days=6), date(tgl.year, 12, 31))
    return awal, akhir


def pilih_penghapusan_tahun_lalu(tanggal_ada, tahun_ini):
    """tanggal_ada: [(id, tanggal)] -> daftar id yang dihapus: untuk tiap tahun < tahun_ini, simpan hanya tanggal terakhir."""
    per_tahun = {}
    for pk, tgl in tanggal_ada:
        if tgl.year < tahun_ini:
            per_tahun.setdefault(tgl.year, []).append((tgl, pk))
    hapus = []
    for daftar in per_tahun.values():
        daftar.sort()
        hapus.extend(pk for _, pk in daftar[:-1])
    return hapus


def tentukan_rentang(hari_ini, ada_data):
    """Mulai unduh dari mana. Belum punya data -> lihat `riwayat_tahun` di command; sudah ada -> ~3 minggu terakhir
    (awal Desember tahun lalu bila sedang Januari-Februari, agar penutupan akhir tahun lalu pasti tertangkap).
    Selalu digenapkan ke hari Senin supaya minggu pertama tidak terpotong."""
    if not ada_data:
        return None
    dari = hari_ini - timedelta(days=21)
    if hari_ini.month <= 2:
        dari = min(dari, date(hari_ini.year - 1, 12, 1))
    return awal_minggu(dari)
