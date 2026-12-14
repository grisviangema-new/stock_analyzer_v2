"""Uji logika murni harga saham (tanpa Django & tanpa internet).
Pemakaian: python3 -I uji_harga.py <folder_backend>"""
import sys
import pathlib
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

D = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(D))
sys.path.insert(0, str(D / "management"))
import harga_sumber as hs  # noqa: E402

gagal = total = 0


def cek(nama, benar):
    global gagal, total
    total += 1
    if not benar:
        gagal += 1
        print('GAGAL:', nama)


def stempel(tgl):
    return int(datetime(tgl.year, tgl.month, tgl.day, 2, 0, tzinfo=timezone.utc).timestamp())  # 09:00 WIB


# --- parse
tgls = [date(2026, 11, 2), date(2026, 11, 3), date(2026, 11, 4)]
data = {'chart': {'result': [{'meta': {'gmtoffset': 25200}, 'timestamp': [stempel(t) for t in tgls],
        'indicators': {'quote': [{'open': [100, 101, None], 'high': [110, 111, None], 'low': [95, 96, None],
                                  'close': [105, 106, None], 'volume': [1000, 2000, None]}]}}], 'error': None}}
b = hs.parse_yahoo_ohlcv(data)
cek('parse: hari tanpa close dibuang', len(b) == 2)
cek('parse: tanggal benar', b[0]['tanggal'] == date(2026, 11, 2))
cek('parse: desimal 2 digit', b[0]['close'] == Decimal('105.00') and b[1]['volume'] == 2000)
try:
    hs.parse_yahoo_ohlcv({'chart': {'result': None, 'error': {'description': 'No data found'}}})
    cek('parse: galat Yahoo', False)
except hs.GalatSumber as e:
    cek('parse: galat Yahoo', 'No data' in str(e))
cek('ticker', hs.ticker_yahoo(' bbca ') == 'BBCA.JK')

# --- ringkas: tahun lalu 1 baris, tahun ini mingguan
def hari(t, o, h, l, c, v):
    return {'tanggal': t, 'open': Decimal(o), 'high': Decimal(h), 'low': Decimal(l), 'close': Decimal(c), 'volume': v}

baris = [
    hari(date(2024, 12, 30), 90, 95, 85, 92, 10), hari(date(2024, 12, 31), 92, 99, 90, 98, 20),
    hari(date(2025, 6, 2), 100, 110, 90, 105, 5), hari(date(2025, 12, 30), 120, 125, 118, 121, 7), hari(date(2025, 12, 31), 121, 130, 120, 128, 9),
    hari(date(2026, 1, 2), 130, 135, 128, 133, 100),   # Jumat minggu 29 Des 2025 - 4 Jan 2026
    hari(date(2026, 1, 5), 133, 140, 130, 138, 50), hari(date(2026, 1, 6), 138, 150, 137, 149, 60), hari(date(2026, 1, 8), 149, 152, 140, 142, 70),
    hari(date(2026, 1, 13), 142, 145, 141, 144, 30),
]
r = hs.ringkas_harga(baris, 2026)
akhir_tahun = [x for x in r if x['jenis'] == 'AKHIR_TAHUN']
cek('tahun lalu -> 2 baris akhir tahun (2024, 2025)', len(akhir_tahun) == 2)
cek('akhir tahun 2024 = 31 Des', akhir_tahun[0]['tanggal'] == date(2024, 12, 31) and akhir_tahun[0]['close'] == Decimal('98'))
cek('akhir tahun 2025 = 31 Des', akhir_tahun[1]['tanggal'] == date(2025, 12, 31) and akhir_tahun[1]['close'] == Decimal('128'))
cek('akhir tahun: open/high/low/volume kosong', akhir_tahun[1]['open'] is None and akhir_tahun[1]['volume'] is None)
minggu = [x for x in r if x['jenis'] == 'MINGGUAN']
cek('tahun ini: 3 minggu (2 Jan | 5-8 Jan | 13 Jan)', len(minggu) == 3)
m2 = minggu[1]
cek('minggu 5-8 Jan: tanggal terakhir 8 Jan', m2['tanggal'] == date(2026, 1, 8))
cek('minggu: open hari pertama, close hari terakhir', m2['open'] == Decimal('133') and m2['close'] == Decimal('142'))
cek('minggu: high/low ekstrem', m2['high'] == Decimal('152') and m2['low'] == Decimal('130'))
cek('minggu: volume dijumlah', m2['volume'] == 180)
cek('minggu 29 Des-4 Jan: bagian 2026 terpisah dari 2025', minggu[0]['tanggal'] == date(2026, 1, 2))

# --- jendela minggu dipotong batas tahun
a, z = hs.jendela_minggu(date(2026, 1, 2))
cek('jendela awal tahun dipotong 1 Jan', a == date(2026, 1, 1) and z == date(2026, 1, 4))
a, z = hs.jendela_minggu(date(2026, 11, 4))
cek('jendela biasa Senin-Minggu', a == date(2026, 11, 2) and z == date(2026, 11, 8))
a, z = hs.jendela_minggu(date(2026, 12, 31))
cek('jendela akhir tahun dipotong 31 Des', z == date(2026, 12, 31))

# --- pemangkasan
ada = [(1, date(2023, 3, 1)), (2, date(2023, 12, 29)), (3, date(2023, 6, 1)), (4, date(2024, 5, 5)), (5, date(2025, 12, 31)), (6, date(2025, 11, 3)), (7, date(2026, 1, 5)), (8, date(2026, 6, 1))]
cek('pangkas: sisakan terakhir tiap tahun lalu, tahun ini utuh', sorted(hs.pilih_penghapusan_tahun_lalu(ada, 2026)) == [1, 3, 6])
cek('pangkas: tidak ada yang dihapus bila sudah rapi', hs.pilih_penghapusan_tahun_lalu([(1, date(2025, 12, 31)), (2, date(2026, 5, 1))], 2026) == [])

# --- rentang
cek('rentang: belum ada data -> None', hs.tentukan_rentang(date(2026, 11, 10), False) is None)
cek('rentang: rutin = Senin 3 minggu lalu', hs.tentukan_rentang(date(2026, 11, 10), True) == date(2026, 10, 19))
cek('rentang: Januari mundur ke Des tahun lalu', hs.tentukan_rentang(date(2026, 1, 20), True) <= date(2025, 12, 1))

print(f"{total - gagal}/{total} uji lulus" + (" - ADA YANG GAGAL" if gagal else ""))
sys.exit(1 if gagal else 0)
