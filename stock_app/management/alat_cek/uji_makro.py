"""Uji logika murni indikator makro tanpa Django & tanpa internet.
Pemakaian: python3 -I uji_makro.py <folder_backend>"""
import ast
import importlib.util
import pathlib
import sys
from datetime import date, timedelta
from decimal import Decimal

D = pathlib.Path(sys.argv[1])
spec = importlib.util.spec_from_file_location('makro_sumber', D / 'management' / 'makro_sumber.py')
ms = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ms)

# ambil fungsi murni dari services.py tanpa mengimpor Django
src = (D / 'services.py').read_text()
tree = ast.parse(src)
ambil = {'PERIODE_PERUBAHAN', 'BATAS_USANG_HARI', 'hitung_perubahan', 'ringkas_satu'}
potongan = []
for n in tree.body:
    nama = n.name if isinstance(n, ast.FunctionDef) else (n.targets[0].id if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) else None)
    if nama in ambil:
        potongan.append(ast.get_source_segment(src, n))
ns = {'timedelta': timedelta}
exec('\n\n'.join(potongan), ns)

gagal = 0
total = 0


def cek(nama, hasil, harapan):
    global gagal, total
    total += 1
    if hasil != harapan:
        gagal += 1
        print(f"GAGAL {nama}\n   hasil   : {hasil!r}\n   harapan : {harapan!r}")


def galat(nama, fn):
    global gagal, total
    total += 1
    try:
        fn()
    except ms.GalatSumber:
        return
    except Exception as e:
        gagal += 1
        print(f"GAGAL {nama}: galat salah jenis {type(e).__name__}")
        return
    gagal += 1
    print(f"GAGAL {nama}: seharusnya GalatSumber")


# --- awal minggu & pengelompokan mingguan
cek('senin', ms.awal_minggu(date(2026, 11, 6)), date(2026, 11, 2))       # Jumat -> Senin
cek('senin2', ms.awal_minggu(date(2026, 11, 8)), date(2026, 11, 2))      # Minggu -> Senin sebelumnya
cek('senin3', ms.awal_minggu(date(2026, 11, 2)), date(2026, 11, 2))
obs = [(date(2026, 11, 2), Decimal('1')), (date(2026, 11, 4), Decimal('3')), (date(2026, 11, 3), Decimal('2')),
       (date(2026, 11, 9), Decimal('9'))]
cek('mingguan', ms.ke_mingguan(obs), {date(2026, 11, 2): (date(2026, 11, 4), Decimal('3')), date(2026, 11, 9): (date(2026, 11, 9), Decimal('9'))})
cek('mingguan kosong', ms.ke_mingguan([]), {})

# --- pisah kode
cek('kode biasa', ms.pisah_kode('DGS10'), ('DGS10', {}))
cek('kode opsi', ms.pisah_kode('CPIAUCSL?units=pc1'), ('CPIAUCSL', {'units': 'pc1'}))
cek('opsi dibuang', ms.pisah_kode('X?api_key=bocor&units=pc1'), ('X', {'units': 'pc1'}))

# --- FRED
cek('fred', ms.parse_fred({'observations': [{'date': '2026-11-02', 'value': '4.12'}, {'date': '2026-11-03', 'value': '.'},
                                            {'date': '2026-11-04', 'value': '4.1'}]}),
    [(date(2026, 11, 2), Decimal('4.120000')), (date(2026, 11, 4), Decimal('4.100000'))])
galat('fred error', lambda: ms.parse_fred({'error_code': 400, 'error_message': 'Bad Request. The series does not exist.'}))
galat('fred sampah', lambda: ms.parse_fred([1, 2]))
galat('fred tanpa key', lambda: ms.ambil_fred('DGS10', date(2026, 1, 1), date(2026, 2, 1), api_key=''))

# --- Frankfurter
cek('frank', ms.parse_frankfurter({'rates': {'2026-11-02': {'IDR': 16650.5}, '2026-11-03': {'IDR': 16700}}}, 'IDR'),
    [(date(2026, 11, 2), Decimal('16650.500000')), (date(2026, 11, 3), Decimal('16700.000000'))])
cek('frank satu tanggal', ms.parse_frankfurter({'date': '2026-11-02', 'rates': {'IDR': 16650}}, 'IDR'), [(date(2026, 11, 2), Decimal('16650.000000'))])
galat('frank kosong', lambda: ms.parse_frankfurter({'message': 'not found'}, 'IDR'))
galat('frank kode salah', lambda: ms.ambil_frankfurter('USDIDR', date(2026, 1, 1), date(2026, 2, 1)))

# --- Yahoo (1 Nov 2026 00:00 UTC = 1793491200; Jumat 6 Nov 14:30 UTC = 1793975400)
ts1 = 1793491200 + 86400 * 5 + 14 * 3600  # Jumat 6 Nov 2026 14:00 UTC
cek('yahoo', ms.parse_yahoo({'chart': {'result': [{'meta': {'gmtoffset': 0}, 'timestamp': [ts1, ts1 + 86400 * 3],
                                                  'indicators': {'quote': [{'close': [2650.5, None]}]}}], 'error': None}}),
    [(date(2026, 11, 6), Decimal('2650.500000'))])
cek('yahoo zona', ms.parse_yahoo({'chart': {'result': [{'meta': {'gmtoffset': 32400}, 'timestamp': [ts1 + 10 * 3600],
                                                       'indicators': {'quote': [{'close': [1.0]}]}}]}}),
    [(date(2026, 11, 7), Decimal('1.000000'))])  # +9 jam melewati tengah malam
galat('yahoo ticker salah', lambda: ms.parse_yahoo({'chart': {'result': None, 'error': {'code': 'Not Found', 'description': 'No data found'}}}))
galat('yahoo sampah', lambda: ms.parse_yahoo('x'))
galat('nilai nan', lambda: ms.ke_desimal('NaN'))
galat('sumber asing', lambda: ms.unduh('BOGUS', 'x', date(2026, 1, 1), date(2026, 2, 1)))
cek('manual', ms.unduh('MANUAL', '', date(2026, 1, 1), date(2026, 2, 1)), [])

# --- perubahan & ringkasan
senin = date(2026, 11, 2)
titik = [(senin - timedelta(weeks=52 - i), senin - timedelta(weeks=52 - i) + timedelta(days=4), Decimal(100 + i)) for i in range(53)]
# nilai = 100 (52 minggu lalu) ... 152 (terkini)
cek('ubah 1w', ns['hitung_perubahan'](titik, 1), {'selisih': 1.0, 'persen': round(1 / 151 * 100, 2)})
cek('ubah 52w', ns['hitung_perubahan'](titik, 52), {'selisih': 52.0, 'persen': 52.0})
cek('ubah terlalu jauh', ns['hitung_perubahan'](titik, 60), None)
cek('ubah satu titik', ns['hitung_perubahan'](titik[:1], 1), None)
cek('ubah acuan nol', ns['hitung_perubahan']([(senin - timedelta(weeks=1), senin, Decimal(0)), (senin, senin, Decimal(5))], 1), {'selisih': 5.0, 'persen': None})
# data bulanan jarang: acuan = pengamatan terdekat sebelum batas
bln = [(date(2026, 8, 31), date(2026, 8, 31), Decimal(6)), (date(2026, 9, 28), date(2026, 9, 30), Decimal(7)), (date(2026, 10, 26), date(2026, 10, 30), Decimal(8))]
cek('ubah bulanan 4w', ns['hitung_perubahan'](bln, 4), {'selisih': 1.0, 'persen': round(1 / 7 * 100, 2)})

hari_ini = date(2026, 11, 6)
info = {'kode': 'UST10Y', 'frekuensi_asli': 'HARIAN'}
r = ns['ringkas_satu'](info, titik, hari_ini, jumlah_seri=10)
cek('nilai', r['nilai'], 152.0)
cek('tanggal', r['tanggal_data'], '2026-11-06')
cek('hari', r['hari_sejak_data'], 0)
cek('tidak usang', r['usang'], False)
cek('seri 10', len(r['seri']), 10)
cek('seri urut', r['seri'][-1], {'minggu': '2026-11-02', 'nilai': 152.0})
cek('hi lo', (r['tertinggi_52w'], r['terendah_52w'], r['posisi_52w_persen']), (152.0, 100.0, 100.0))
cek('seri nol', ns['ringkas_satu'](info, titik, hari_ini, jumlah_seri=0)['seri'], [])
usang = ns['ringkas_satu'](info, titik, date(2026, 11, 30), 5)
cek('usang harian', usang['usang'], True)                # 26 hari > 14
cek('bulanan 26 hari tidak usang', ns['ringkas_satu']({'kode': 'X', 'frekuensi_asli': 'BULANAN'}, titik, date(2026, 11, 30), 5)['usang'], False)
kosong = ns['ringkas_satu'](info, [], hari_ini)
cek('kosong', (kosong['ada_data'], kosong['nilai'], kosong['seri'], kosong['usang']), (False, None, [], True))
datar = ns['ringkas_satu'](info, [(senin, senin, Decimal(5))], hari_ini)
cek('satu titik', (datar['perubahan']['1w'], datar['posisi_52w_persen']), (None, None))

print(f"{total - gagal}/{total} uji lulus")
sys.exit(1 if gagal else 0)
