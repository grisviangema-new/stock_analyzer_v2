"""Uji logika murni importer/valuasi Cheat Sheet (tanpa Django, tanpa database).

Jalankan dari folder proyek:   python -I stock_app/management/alat_cek/uji_cheatsheet.py stock_app
"""
import datetime as dt
import sys

folder = sys.argv[1] if len(sys.argv) > 1 else 'stock_app'
sys.path.insert(0, folder)
sys.path.insert(0, folder.rstrip('/\\') + '/management')   # modul pembantu ada di stock_app/management
import cheatsheet_xlsx as cs          # noqa: E402
import valuasi_cheatsheet as v        # noqa: E402

n = 0


def cek(nama, cond):
    global n
    n += 1
    if not cond:
        print('GAGAL:', nama)
        sys.exit(1)


def dekat(a, b, tol=0.01):
    return a is not None and abs(a - b) <= tol


# ---- angka & tanggal
cek('angka teks nbsp', cs.angka('117\xa0') == 117.0)
cek('angka error excel', cs.angka('#DIV/0!') is None)
cek('angka koma desimal', cs.angka('1,5') == 1.5)
cek('angka kosong', cs.angka(None) is None and cs.angka('') is None)
cek('tanggal dari nama', cs.tanggal_dari_nama('Q2 2026_Cheat Sheet (Update 23 Okt 2026).xlsx') == dt.date(2026, 10, 23))
cek('akhir periode', cs.akhir_periode(2026, 'Q2') == dt.date(2026, 6, 30))

# ---- penerjemahan laporan: ANLZ dibagi, arus kas TIDAK dibagi, saham juta -> lembar
rec = {
    'kode': 'TEST', 'nama': 'Uji', 'sektor': 'IDXENERGY', 'subsektor': 'Coal',
    'anlz': {k: 2026 for k in ('revenue', 'gross', 'ebitda', 'operating', 'net', 'bunga')},
    'seri': {
        'revenue': {2025: 1000.0, 2026: 1200.0}, 'gross': {2025: 400.0, 2026: 500.0},
        'ebitda': {2025: 300.0, 2026: 360.0}, 'operating': {2025: 250.0, 2026: 300.0},
        'net': {2025: 100.0, 2026: 120.0}, 'bunga': {2025: -10.0, 2026: -12.0},
        'aset': {2025: 5000.0, 2026: 5200.0}, 'ekuitas': {2025: 2000.0, 2026: 2100.0},
        'liabilitas': {2025: 3000.0, 2026: 3100.0}, 'cash': {2025: 300.0, 2026: 350.0},
        'cfo': {2025: 200.0, 2026: 80.0}, 'saham': {2025: 1000.0, 2026: 1000.0},
        'harga': {2025: 500.0, 2026: 600.0}, 'dps': {2025: 20.0}, 'dividen_total': {2025: 20.0},
        'payout': {2025: 0.2},
    },
}
laps, lompat = cs.bangun_laporan(rec, 'Q2')
cek('dua laporan', [(x['tahun'], x['periode']) for x in laps] == [(2025, 'Q4'), (2026, 'Q2')])
l26 = laps[1]
cek('pendapatan semester = ANLZ/2', dekat(l26['laba_rugi']['penjualan'], 600.0))
cek('laba semester', dekat(l26['laba_rugi']['laba_bersih'], 60.0))
cek('cogs = rev - gp', dekat(l26['laba_rugi']['cogs'], 350.0))
cek('opex = gp - op', dekat(l26['laba_rugi']['beban_operasional'], 100.0))
cek('D&A = ebitda - op', dekat(l26['laba_rugi']['penyusutan_amortisasi'], 30.0))
cek('beban bunga positif', dekat(l26['laba_rugi']['beban_keuangan'], 6.0))
cek('arus kas tidak dibagi', dekat(l26['arus_kas']['arus_kas_operasi'], 80.0))
cek('neraca tidak dibagi', dekat(l26['neraca']['total_aset'], 5200.0))
cek('saham juta -> lembar', dekat(l26['neraca']['jumlah_lembar_saham'], 1_000_000_000.0))
cek('Q4 tidak dibagi', dekat(laps[0]['laba_rugi']['penjualan'], 1000.0))
cek('periode laporan', l26['periode_laporan'] == dt.date(2026, 6, 30))
cek('dividen', cs.bangun_dividen(rec, 2025) == [(2025, 20.0, 20.0 * cs.SKALA, 20.0)])
cek('harga akhir tahun & terbaru', cs.bangun_harga(rec, dt.date(2026, 10, 23), 2026) ==
    [(dt.date(2025, 12, 31), 500.0), (dt.date(2026, 10, 23), 600.0)])
rec2 = {'anlz': {}, 'seri': {'revenue': {2025: 1.0}, 'net': {2025: 1.0}, 'aset': {2025: 1.0}}}
cek('data tak lengkap dilewati', cs.bangun_laporan(rec2)[0] == [] and cs.bangun_laporan(rec2)[1] == [2025])
kp = cs.bangun_kpi_bank({'seri': {'car': {2025: 0.2, 2026: 0.21}, 'bopo': {2025: 55.0}}}, 'Q2', 2026)
cek('kpi bank dalam persen', ('CAR', dt.date(2026, 6, 30), 21.0) in kp and ('CAR', dt.date(2025, 12, 31), 20.0) in kp)
cek('kpi bank outlier dibuang', all(k[0] != 'BOPO' for k in kp))

# ---- nilai wajar: cocok dengan sheet Intrinsic (contoh AADI)
r = v.hitung_nilai_wajar(harga=11375, eps=2172.766259178103, bvps=8227.834471401464, laba_cagr=0.1541, roe=0.2640751, dps=0)
m = {x['metode']: x for x in r['metode']}
cek('book value 26555', dekat(m['book_value']['nilai_wajar'], 26555.22))
cek('roe 21727', dekat(m['roe']['nilai_wajar'], 21727.66))
cek('graham 13401', dekat(m['graham']['nilai_wajar'], 13401.69))
cek('mos book value', dekat(m['book_value']['mos_persen'], 57.16))
cek('label undervalued', m['book_value']['label'] == 'UNDERVALUED' and m['graham']['label'] == 'SLIGHTLY UNDERVALUED')
cek('ddm tanpa dividen kosong', m['ddm']['nilai_wajar'] is None)
r2 = v.hitung_nilai_wajar(harga=100, eps=10, bvps=50, laba_cagr=0.5, roe=0.5, dps=5)
cek('growth dibatasi 15%', r2['metode'][0]['asumsi']['g_persen'] == 15.0)
cek('ddm = dps/k', dekat(r2['metode'][3]['nilai_wajar'], 5 / 0.086, 0.05))
cek('label overvalued', v.label_potensi(-5) == 'OVERVALUED')

# ---- skrining
# ---- pertumbuhan YoY (basis negatif & mata uang) dan CAGR periode
pl = v.pertumbuhan_laba
cek('yoy biasa', dekat(pl(120, 100)['persen'], 20) and pl(120, 100)['label'] is None)
cek('yoy anualisasi Q3 x 4/3', dekat(pl(90 * 4 / 3, 100)['persen'], 20))
cek('yoy berbalik rugi tetap persen', dekat(pl(-50, 100)['persen'], -150) and pl(-50, 100)['label'] == 'Berbalik rugi')
cek('yoy turnaround tanpa persen', pl(10, -20) == {'persen': None, 'label': 'Turnaround'})
cek('yoy rugi menyempit/melebar', pl(-5, -20)['label'] == 'Rugi menyempit' and pl(-30, -20)['label'] == 'Rugi melebar')
cek('yoy basis nol', pl(5, 0)['label'] == 'Turnaround' and pl(0, 0) == {'persen': None, 'label': None})
cek('yoy beda mata uang', pl(120, 100, 'USD', 'IDR') == {'persen': None, 'label': 'Mata uang beda'})
cek('yoy kosong', pl(None, 100) == {'persen': None, 'label': None})
fy = {2020: {'laba': 100, 'rev': 1000, 'mu': 'IDR'}, 2021: {'laba': -5, 'rev': 1100, 'mu': 'IDR'},
      2022: {'laba': 110, 'rev': 1200, 'mu': 'IDR'}, 2023: {'laba': 133.1, 'rev': 1331, 'mu': 'IDR'}}
cp = v.cagr_periode
cek('cagr 3th', dekat(cp(fy, 2023, 3, 'laba')['persen'], 10.0) and dekat(cp(fy, 2023, 3, 'rev')['persen'], 10.0))
cek('cagr 5th data kurang', cp(fy, 2023, 5, 'laba')['persen'] is None and 'kurang' in cp(fy, 2023, 5, 'laba')['label'])
cek('cagr awal negatif', cp(fy, 2024, 3, 'laba')['persen'] is None and cp(fy, 2021, 1, 'laba')['label'] == 'Nilai awal/akhir negatif')
fy[2021]['mu'] = 'USD'
cek('cagr mata uang berganti', cp(fy, 2023, 3, 'rev')['label'] == 'Mata uang berganti')
cek('cagr tanpa akhir', cp(fy, None, 3, 'rev') == {'persen': None, 'label': None})

sk = v.skrining({'laba_tumbuh': True, 'kas_growth': .1, 'ekuitas_growth': .1, 'npm': 12, 'per': 8, 'pbv': 1.5,
                 'pcf': 7, 'der': .5, 'roe': 18, 'der_berlaku': True})
cek('9 lulus', sk['jumlah_lulus'] == 9 and sk['jumlah_dinilai'] == 9)
sk = v.skrining({'laba_tumbuh': False, 'kas_growth': -.1, 'ekuitas_growth': None, 'npm': 5, 'per': -3, 'pbv': 3,
                 'pcf': None, 'der': 4, 'roe': 10, 'der_berlaku': False})
st = {k['kode']: k['lulus'] for k in sk['kriteria']}
cek('DER tidak berlaku untuk bank', st['der'] is None)
cek('data kosong = None', st['ekuitas_tumbuh'] is None and st['pcf'] is None)
cek('PER negatif tidak lulus', st['per'] is False)
cek('tidak ada yang lulus', sk['jumlah_lulus'] == 0 and sk['jumlah_dinilai'] == 6)

# ---- makro bulanan
cek('angka makro persen teks', dekat(cs.angka_makro('1.59%'), 0.0159, 1e-9))
cek('angka makro triliun koma', cs.angka_makro('4497,6 triliun') == 4497.6)
cek('angka makro triliun titik', cs.angka_makro('5218.5 triliun') == 5218.5)
cek('akhir bulan', cs._akhir_bulan(2024, 12) == dt.date(2024, 12, 31) and cs._akhir_bulan(2024, 2) == dt.date(2024, 2, 29))

# ---- file laporan IDX (bila folder ada)
import glob  # noqa: E402
import os    # noqa: E402
idx = sorted(glob.glob(os.path.join('file import', 'file laporan keuangan', 'FinancialStatement-*.xlsx'))
             or glob.glob(os.path.join('file laporan keuangan', 'FinancialStatement-*.xlsx')))
if idx:
    import idx_laporan as I   # noqa: E402
    h = {I.baca_file(p)['kode']: I.baca_file(p) for p in idx}
    for kode, r in h.items():
        # bank yang punya unit syariah (mis. BBCA) memiliki "dana syirkah temporer" di luar liabilitas & ekuitas -> selisih wajar
        cek(f'{kode}: neraca seimbang', r['jenis'] == 'BANK' or abs(r['neraca']['total_aset'] - r['neraca']['total_utang'] - r['neraca']['total_ekuitas']) < 2)
        cek(f'{kode}: periode', r['periode'] in ('Q1', 'Q2', 'Q3', 'Q4') and r['tahun'] >= 2011)
        cek(f'{kode}: laba induk <= ~laba bersih ada', r['laba_rugi']['laba_bersih_induk'] is not None)
    if 'AADI' in h:
        cek('AADI USD ribuan', h['AADI']['mata_uang'] == 'USD' and h['AADI']['skala'] == 1000)
        cek('AADI pendapatan', h['AADI']['laba_rugi']['penjualan'] == 3959192.0)
    if 'BBRI' in h:
        cek('BBRI jenis bank', h['BBRI']['jenis'] == 'BANK' and h['BBRI']['skala'] == 1_000_000)

# ---- tren keuangan: rasio, kuartal, skor kesehatan
import keuangan_tren as kt   # noqa: E402


def _mentah(t, p, k):
    return dict(tahun=t, periode=p, mata_uang='IDR', skala=1, laporan_id=1,
                penjualan=1000 * k, cogs=600 * k, beban_operasional=200 * k, penyusutan_amortisasi=50 * k, beban_keuangan=20 * k,
                penghasilan_lainnya=0, beban_lainnya=0, laba_sebelum_pajak=180 * k, beban_pajak=40 * k,
                laba_bersih=140 * k, laba_bersih_induk=130 * k, kas=300, piutang_usaha=100, persediaan=80,
                aset_lancar=600, aset_tetap=400, goodwill=0, total_aset=1500, liabilitas_lancar=300,
                liabilitas_jangka_panjang=200, utang_berbunga=250, total_liabilitas=500, total_ekuitas=1000,
                ekuitas_induk=950, jumlah_lembar_saham=1e6, cfo=160 * k, cfi=-100, cff=-30, capex=90,
                dividen_dibayar=40, fcf=None)


per = kt.bangun_periode([_mentah(2025, 'Q2', .5), _mentah(2026, 'Q1', .3), _mentah(2026, 'Q2', .6)])
q2 = per[-1]
cek('kuartal = kumulatif - kuartal lalu', q2['laba_rugi_kuartal']['penjualan'] == 300.0)
cek('kuartal Q1 apa adanya', per[1]['laba_rugi_kuartal']['penjualan'] == 300.0)
cek('kuartal tanpa Q1 = None', per[0]['laba_rugi_kuartal']['penjualan'] is None)
cek('ROE disetahunkan', dekat(q2['rasio']['roe'], 78 * 2 / 950 * 100, 0.05))
cek('YoY laba vs tahun lalu', dekat(q2['rasio']['yoy_laba'], 20.0, 0.01))
cek('rasio lancar', dekat(q2['rasio']['rasio_lancar'], 2.0, 0.001))
cek('rasio cepat', dekat(q2['rasio']['rasio_cepat'], (600 - 80) / 300, 0.01))
cek('FCF = CFO - capex', q2['arus_kas']['fcf'] == 96 - 90)
cek('EBITDA = EBIT + D&A', q2['laba_rugi']['ebitda'] == 600 * 0.2 + 30)
cek('bank: rasio lancar tidak berlaku', kt.bangun_periode([_mentah(2026, 'Q2', .6)], standar=False)[0]['rasio']['rasio_lancar'] is None)
sh = kt.kesehatan(q2)
cek('F-score 0..9', 0 <= sh['f_score']['skor'] <= sh['f_score']['dinilai'] <= 9)
cek('pemeriksaan punya label', sh['pemeriksaan']['label'] in ('Sehat', 'Cukup', 'Waspada'))

# ---- PEG
pg = v.hitung_peg(harga=2000, per=12, eps=170, laba_cagr=.2, laba_yoy=.1, roe=.15, dps=50)
cek('PEG median growth', dekat(pg['growth_acuan_persen'], 10.59, 0.01) and dekat(pg['peg'], 1.13, 0.01))
cek('PEG label', pg['label'] == 'WAJAR' and v.label_peg(0.4) == 'SANGAT MURAH' and v.label_peg(2.5) == 'MAHAL')
cek('PEG batas growth default = batas growth laba (15%)', dekat(v.hitung_peg(harga=1, per=10, eps=1, laba_cagr=2.0, laba_yoy=None, roe=None, dps=None)['peg'], 0.67, 0.01))
cek('PEG batas growth bisa diubah (50%)', dekat(v.hitung_peg(harga=1, per=10, eps=1, laba_cagr=2.0, laba_yoy=None, roe=None, dps=None, batas_growth=50)['peg'], 0.2, 0.001))
cek('PEG membawa info PER 3 tahun', v.hitung_peg(harga=1, per=11, eps=1, laba_cagr=.1, laba_yoy=None, roe=None, dps=None,
    info_per={'rata3': 11, 'sekarang': 9, 'tahun': [1, 2, 3]})['per_rata3'] == 11)
_T = {'tahun': 2026, 'periode': 'Q3', 'faktor': 4 / 3, 'rev': 900., 'laba': 90., 'ekuitas': 1000., 'saham': 100., 'kas': 50., 'liab': 400., 'cfo': 80.}
_A = {'tahun': 2025, 'periode': 'Q4', 'faktor': 1.0, 'rev': 1100., 'laba': 100., 'ekuitas': 900., 'saham': 100., 'kas': 40., 'liab': 300., 'cfo': 70.}
_B = {'tahun': 2024, 'periode': 'Q4', 'faktor': 1.0, 'rev': 1000., 'laba': 80., 'ekuitas': 800., 'saham': 100., 'kas': 30., 'liab': 300., 'cfo': 60.}
_rw = v.riwayat_tahunan([_B, _A, _T], _T, {2024: _B, 2025: _A}, 1500., {2025: 1200., 2024: 900.}, {2025: 20.})
cek('riwayat tahunan: EPS, BVPS, DPS', dekat(_rw[1]['eps'], 1.0) and dekat(_rw[1]['bvps'], 9.0) and _rw[1]['dps'] == 20.)
cek('riwayat tahunan: growth pendapatan, laba, EPS', dekat(_rw[1]['growth_pendapatan'], 0.1) and dekat(_rw[1]['growth_laba'], 0.25) and dekat(_rw[1]['growth_eps'], 0.25))
cek('riwayat tahunan: periode terkini dianualisasi dan memakai harga sekarang', dekat(_rw[2]['laba'], 120.) and dekat(_rw[2]['per'], 1500. / 1.2) and dekat(_rw[2]['pbv'], 150.))
cek('PEG laba negatif', v.hitung_peg(harga=1, per=None, eps=-1, laba_cagr=None, laba_yoy=None, roe=None, dps=None)['peg'] is None)
cek('PEG growth negatif', v.hitung_peg(harga=1, per=10, eps=1, laba_cagr=-.1, laba_yoy=-.2, roe=None, dps=None)['peg'] is None)

# ---- segmen & eksposur kurs
import segmen as sg                   # noqa: E402


def _r(item, kat, nama, nom, mu=None, neg=None, q=None, sat=None):
    return dict(item=item, kategori=kat, nama=nama, nominal=nom, kuantitas=q, satuan=sat, kode_mu=mu, negara=neg)


cek('kode mata uang alias', sg.kode_mu('Dolar AS') == 'USD' and sg.kode_mu(' rupiah ') == 'IDR' and sg.kode_mu('sgd') == 'SGD')
_rows = [
    _r('PENJUALAN', 'MATA_UANG', 'USD', 700), _r('PENJUALAN', 'MATA_UANG', 'Rupiah', 300),
    _r('COGS', 'MATA_UANG', 'USD', 100), _r('COGS', 'MATA_UANG', 'IDR', 500),
    _r('LIABILITAS', 'MATA_UANG', 'USD', 400), _r('LIABILITAS', 'MATA_UANG', 'IDR', 100),
    _r('PENJUALAN', 'GEOGRAFI', 'Tiongkok Selatan', 400, neg='Tiongkok', q=40, sat='juta ton'),
    _r('PENJUALAN', 'GEOGRAFI', 'Tiongkok Utara', 200, neg='Tiongkok', q=20, sat='juta ton'),
    _r('PENJUALAN', 'GEOGRAFI', 'Indonesia', 400),
    _r('PENJUALAN', 'PRODUK', 'Batubara', 800), _r('COGS', 'PRODUK', 'Batubara', 400),
    _r('PENJUALAN', 'PRODUK', 'Jasa', 200), _r('COGS', 'PRODUK', 'Jasa', 150),
]
_rg = dict(penjualan=1000, cogs=600, beban_operasional=100, beban_keuangan=50, laba_sebelum_pajak=250,
           laba_bersih=200, total_aset=3000, total_utang=1200, utang_berbunga=500)
_h = sg.analisis_segmen(_rows, _rg, 'IDR')
_p = _h['eksposur']['pangsa']
cek('pangsa pendapatan USD 70%', dekat(_p['PENJUALAN']['persen']['USD'], 70.0))
cek('pangsa biaya USD', dekat(_p['COGS']['persen']['USD'], 100 / 600 * 100, 0.01))
cek('pangsa utang USD 80%', dekat(_p['LIABILITAS']['persen']['USD'], 80.0))
_s10 = _h['eksposur']['sensitivitas']['skenario'][1]
cek('delta pendapatan 10%', dekat(_s10['delta_pendapatan'], 70.0))
cek('delta laba 10%', dekat(_s10['delta_laba_sebelum_pajak'], 70 - 700 * (100 / 600) * .1 - 4, 0.01))
cek('revaluasi utang', dekat(_s10['revaluasi_utang'], 40.0))
cek('posisi diuntungkan', _h['eksposur']['sensitivitas']['posisi'] == 'MENDAPAT_MANFAAT')
_geo = next(b for b in _h['kontribusi'] if b['item'] == 'PENJUALAN' and b['kategori'] == 'GEOGRAFI')
cek('negara digabung', _geo['segmen'][0]['nama'] == 'Tiongkok' and dekat(_geo['segmen'][0]['persen'], 60.0))
cek('harga rata-rata segmen', dekat(_geo['segmen'][0]['harga_rata_rata'], 10.0))
cek('konsentrasi tinggi', _geo['konsentrasi']['label'] == 'TINGGI' and _h['negara_terbesar']['nama'] == 'Tiongkok')
cek('cakupan terhadap laporan', dekat(_geo['cakupan_persen'], 100.0))
_m = next(m for m in _h['margin_segmen'] if m['kategori'] == 'PRODUK')['segmen']
cek('margin segmen', dekat(_m[0]['margin_persen'], 50.0) and dekat(_m[1]['margin_persen'], 25.0))
_lalu = [_r('PENJUALAN', 'GEOGRAFI', 'Tiongkok', 300), _r('PENJUALAN', 'GEOGRAFI', 'Indonesia', 300)]
_g2 = next(b for b in sg.kontribusi(_rows, _lalu) if b['kategori'] == 'GEOGRAFI')['segmen'][0]
cek('selisih pangsa vs pembanding', dekat(_g2['selisih_pangsa_pp'], 10.0) and dekat(_g2['pertumbuhan_persen'], 100.0))
cek('tanpa data mata uang -> tanpa sensitivitas', sg.analisis_segmen([_r('PENJUALAN', 'PRODUK', 'A', 10)], _rg)['eksposur']['sensitivitas'] is None)
_u = sg.sensitivitas(dict(penjualan=1000, cogs=300, beban_operasional=0, beban_keuangan=0, laba_sebelum_pajak=700),
                     {'PENJUALAN': sg.pangsa_mata_uang([_r('PENJUALAN', 'MATA_UANG', 'IDR', 1000)], 'PENJUALAN'),
                      'COGS': sg.pangsa_mata_uang([_r('COGS', 'MATA_UANG', 'IDR', 300)], 'COGS')}, 'USD')
cek('pelapor USD, pendapatan rupiah -> dirugikan', _u['posisi'] == 'TERPAPAR' and _u['skenario'][1]['delta_laba_sebelum_pajak'] < 0)
cek('kode_mata_uang pada kategori lain dipakai', sg.pangsa_mata_uang([_r('PENJUALAN', 'PRODUK', 'A', 60, mu='USD'), _r('PENJUALAN', 'PRODUK', 'B', 40, mu='IDR')], 'PENJUALAN')['peta']['USD'] == 60.0)
_px = [_r('ASET', 'MATA_UANG', 'Piutang usaha USD', 600, mu='USD'), _r('ASET', 'MATA_UANG', 'Piutang usaha IDR', 400, mu='IDR'),
       _r('LIABILITAS', 'MATA_UANG', 'Utang usaha USD', 100, mu='USD'), _r('LIABILITAS', 'MATA_UANG', 'Utang usaha IDR', 900, mu='IDR'),
       _r('LIABILITAS', 'MATA_UANG', 'USD', 400, mu='USD'), _r('LIABILITAS', 'MATA_UANG', 'IDR', 100, mu='IDR')]
_hp = sg.analisis_segmen(_px, _rg, 'IDR')
cek('proksi dipakai bila rincian asli kosong', _hp['eksposur']['proksi_dipakai'] == ['PENJUALAN', 'COGS'])
_sp = _hp['eksposur']['sensitivitas']
cek('proksi: pangsa pendapatan/biaya/utang', dekat(_sp['pangsa_pendapatan_persen'], 60.0) and dekat(_sp['pangsa_biaya_persen'], 10.0) and dekat(_sp['pangsa_utang_persen'], 80.0))
cek('proksi diberi catatan', any('PROKSI' in c for c in _sp['catatan']))
cek('proksi bukan segmen kontribusi', all('usaha' not in s['nama'] for b in _hp['kontribusi'] for s in b['segmen']))
cek('rincian asli menang atas proksi', _h['eksposur']['proksi_dipakai'] == [] and dekat(_h['eksposur']['sensitivitas']['pangsa_pendapatan_persen'], 70.0))

# ---- laporan sektoral
import sektoral_katalog as sk         # noqa: E402

_ktx = sk.konteks_dari_laporan(dict(penjualan=1000.0, cogs=600.0, laba_usaha=200.0, penyusutan_amortisasi=50.0, laba_bersih=120.0), 6, 80.0)
cek('konteks: EBITDA & anualisasi', dekat(_ktx['ebitda'], 250.0) and dekat(_ktx['ann'], 2.0) and dekat(_ktx['laba_kotor'], 400.0))
_t = sk.hitung_turunan('PERTAMBANGAN', dict(asp=100.0, cash_cost=60.0, produksi_volume=10.0, volume_penjualan=11.0,
                                            cadangan_terbukti=200.0, royalti=50.0), _ktx)
cek('tambang: margin per ton', dekat(_t['margin_per_ton'], 40.0) and dekat(_t['margin_persen'], 40.0))
cek('tambang: sell-through & umur cadangan', dekat(_t['sell_through'], 110.0) and dekat(_t['umur_cadangan'], 200 / (10 * 2), 0.001))
cek('tambang: royalti % & EBITDA/ton', dekat(_t['royalti_persen'], 5.0) and dekat(_t['ebitda_per_ton'], 250 / 11e6, 1e-9))
_t = sk.hitung_turunan('PERKEBUNAN', dict(luas_tm=1000.0, luas_tbm=250.0, produksi_tbs=12000.0, produksi_cpo=2640.0,
                                          produksi_pk=480.0, asp_cpo=12000.0, cash_cost_cpo=7000.0), _ktx)
cek('kebun: yield TBS setahun', dekat(_t['yield_tbs'], 24.0))
cek('kebun: OER, KER, porsi TM, margin/kg', dekat(_t['oer'], 22.0) and dekat(_t['ker'], 4.0) and dekat(_t['porsi_tm'], 80.0) and dekat(_t['margin_per_kg'], 5000.0))
_t = sk.hitung_turunan('RETAIL', dict(jumlah_gerai=10.0, gerai_dibuka=3.0, gerai_ditutup=1.0, luas_penjualan=500.0,
                                      penjualan_online=100.0, transaksi=0.001), _ktx)
cek('retail: gerai bersih, per gerai, online', _t['gerai_bersih'] == 2.0 and dekat(_t['penjualan_per_gerai'], 200.0) and dekat(_t['porsi_online'], 10.0))
cek('retail: hari persediaan & keranjang', dekat(_t['hari_persediaan'], 80 * 6 * 30 / 600) and dekat(_t['nilai_keranjang'], 1000 / 1000.0))
_t = sk.hitung_turunan('PROPERTI', dict(marketing_sales=300.0, target_marketing_sales=1000.0, unit_terjual=3.0, backlog=500.0,
                                        pendapatan_pengembangan=700.0, pendapatan_berulang=300.0), _ktx)
cek('properti: pencapaian, per unit, porsi berulang', dekat(_t['pencapaian_target'], 30.0) and dekat(_t['harga_rata_unit'], 100.0) and dekat(_t['porsi_berulang'], 30.0))
cek('properti: cakupan backlog', dekat(_t['cakupan_backlog'], 500 / 2000.0))
_t = sk.hitung_turunan('ENERGI_INFRA', dict(kapasitas_mw=100.0, produksi_gwh=216.0), _ktx)
cek('energi: capacity factor 6 bulan', dekat(_t['capacity_factor'], 216000 / (100 * 6 * 30 * 24) * 100, 0.01))
_t = sk.hitung_turunan('JASA', dict(order_book=4000.0, kontrak_baru=1500.0), _ktx)
cek('jasa: book-to-bill & cakupan', dekat(_t['book_to_bill'], 1.5) and dekat(_t['cakupan_order_book'], 2.0))
_t = sk.hitung_turunan('MANUFAKTUR', dict(kapasitas_terpasang=100.0, produksi=70.0, volume_penjualan=50.0), _ktx)
cek('manufaktur: utilisasi & laba kotor/unit', dekat(_t['utilisasi'], 70.0) and dekat(_t['laba_kotor_per_unit'], 8.0))
cek('rasio kosong aman (None)', all(v is None for v in sk.hitung_turunan('KESEHATAN', {}, _ktx).values()))
cek('katalog konsisten: tiap sektor punya kolom & turunan unik',
    all(len({f[0] for f in sk.semua_kolom(k)}) == len(sk.semua_kolom(k)) and len({t[0] for t in s['turunan']}) == len(s['turunan'])
        for k, s in sk.SEKTOR.items()))
cek('11 sektor non-keuangan + 3 keuangan', len(sk.SEKTOR) == 11 and set(sk.KEUANGAN) == {'PERBANKAN', 'ASURANSI', 'PEMBIAYAAN'})

import kelompok_klasifikasi as kk    # noqa: E402
cek('kelompok dari klasifikasi', kk.tebak_kelompok('Energi', 'Minyak, Gas & Batu Bara', 'Batu Bara') == 'PERTAMBANGAN'
    and kk.tebak_kelompok('Barang Konsumen Non-Primer', 'Perdagangan Ritel', 'Ritel Khusus') == 'RETAIL'
    and kk.tebak_kelompok('Barang Konsumen Primer', 'Makanan & Minuman', 'Produk Makanan Pertanian') == 'PERKEBUNAN'
    and kk.tebak_kelompok('Keuangan', 'Bank', 'Bank') == 'PERBANKAN'
    and kk.tebak_kelompok('Energi', 'Minyak, Gas & Batu Bara', 'Pendukung Minyak, Gas & Batu Bara') == 'JASA')
cek('kelompok: delisting & holding dibiarkan umum', kk.tebak_kelompok('DELISTING', 'DELISTING', 'DELISTING') is None
    and kk.tebak_kelompok('Keuangan', 'Perusahaan Holding & Investasi', 'Perusahaan Holding & Investasi') is None)


# ---------------------------------------------------------------- tahap 3-4: kinerja aset & simulator
import aset_simulasi as AS    # noqa: E402
_rows = {1: [{'item': 'PENJUALAN', 'kategori': 'PRODUK', 'nominal': 300.0}, {'item': 'PENJUALAN', 'kategori': 'GEOGRAFI', 'nominal': 300.0},
             {'item': 'COGS', 'kategori': 'PRODUK', 'nominal': 200.0}, {'item': 'ASET', 'kategori': 'PRODUK', 'nominal': 900.0},
             {'item': 'LIABILITAS', 'kategori': 'MATA_UANG', 'nominal': 450.0}],
         2: [{'item': 'PENJUALAN', 'kategori': 'PRODUK', 'nominal': 100.0}]}
_ka = AS.kinerja_aset(_rows, {1: {'nama': 'KM A', 'jenis': 'ARMADA'}, 2: {'nama': 'KM B', 'jenis': 'ARMADA'}},
                      {1: {'nilai': 10.0, 'satuan': 'UNIT', 'jenis': 'JUMLAH_FASILITAS', 'utilisasi': 0.8}}, 1000.0, 6)
cek('aset: satu kategori saja (tanpa dobel)', _ka[0]['aset_id'] == 1 and dekat(_ka[0]['pendapatan'], 300.0))
cek('aset: margin, kontribusi, tahunan', dekat(_ka[0]['margin_kotor'], 1 / 3) and dekat(_ka[0]['kontribusi_pendapatan'], 0.3)
    and dekat(_ka[0]['pendapatan_setahun'], 600.0) and dekat(_ka[0]['perputaran_aset'], 600 / 900))
cek('aset: per kapasitas & pembiayaan', dekat(_ka[0]['pendapatan_per_kapasitas'], 60.0) and dekat(_ka[0]['aset_per_kapasitas'], 90.0)
    and dekat(_ka[0]['pembiayaan_atas_aset'], 0.5))
cek('aset: tanpa data lain -> None aman', _ka[1]['cogs'] is None and _ka[1]['margin_kotor'] is None and _ka[1]['pendapatan_per_kapasitas'] is None)
_pt = AS.patokan_dari_aset(_ka, 'ARMADA')
cek('patokan: dari aset berkapasitas, harga = pend/util', _pt['jumlah_aset'] == 1 and dekat(_pt['harga_per_unit'], 75.0) and dekat(_pt['capex_per_kapasitas'], 90.0))
cek('patokan: tidak ada data -> None', AS.patokan_dari_aset(_ka, 'TAMBANG') is None)

_P = dict(kapasitas=100.0, harga=10.0, capex=1000.0, biaya_variabel=4.0, biaya_tetap=50.0, utilisasi=1.0, umur=10, porsi_utang=0.5,
          bunga=0.10, tenor=5, rampup=0, konstruksi=0, pajak=0.25, diskonto=0.10, nilai_sisa=0.0)
_s = AS.simulasi(_P, None)
_t1 = _s['tahunan'][0]
cek('simulasi: pendapatan & EBITDA tahun 1', dekat(_t1['pendapatan'], 1000.0) and dekat(_t1['ebitda'], 1000 - 400 - 50))
cek('simulasi: penyusutan, bunga, pajak, laba', dekat(_t1['penyusutan'], 100.0) and dekat(_t1['bunga'], 50.0)
    and dekat(_t1['pajak'], (550 - 100 - 50) * 0.25) and dekat(_t1['laba_bersih'], (550 - 100 - 50) * 0.75))
cek('simulasi: utang lunas pada akhir tenor', dekat(_s['tahunan'][4]['sisa_utang'], 0.0) and dekat(_s['tahunan'][0]['sisa_utang'], 400.0))
cek('simulasi: NPV konsisten dengan IRR', abs(sum(t['fcf_proyek'] / (1 + _s['ringkasan']['irr_proyek']) ** t['tahun']
                                                  for t in _s['tahunan']) - 1000.0) < 1.0)
cek('simulasi: payback & ROI', 0 < _s['ringkasan']['payback_proyek_tahun'] < 3 and dekat(_s['ringkasan']['roi_ekuitas_stabil'], _t1['laba_bersih'] / 500.0))
cek('simulasi: sensitivitas 3x3 & monoton', len(_s['sensitivitas']) == 3 and len(_s['sensitivitas'][0]) == 3
    and _s['sensitivitas'][0][0]['npv'] < _s['sensitivitas'][2][2]['npv'])
_s2 = AS.simulasi(dict(_P, rampup=2, konstruksi=1), None)
cek('simulasi: konstruksi & ramp-up (tahun 1 tanpa pendapatan, lalu 50%, 100%)',
    _s2['tahunan'][0]['pendapatan'] == 0 and dekat(_s2['tahunan'][1]['utilisasi'], 0.5) and dekat(_s2['tahunan'][2]['utilisasi'], 1.0)
    and len(_s2['tahunan']) == 11 and _s2['tahunan'][0]['bunga'] > 0)
_pf = AS.simulasi(_P, dict(penjualan_setahun=5000.0, ebitda_setahun=1000.0, laba_bersih_setahun=500.0, utang_berbunga=2000.0,
                           kas=800.0, ekuitas=4000.0))['pro_forma']
cek('pro forma: DER sebelum/sesudah (modal sendiri dari kas)', dekat(_pf['der_sebelum'], 0.5) and dekat(_pf['der_sesudah'], 2500 / 4000.0)
    and dekat(_pf['kas_sesudah'], 300.0))
_pf2 = AS.simulasi(dict(_P), dict(utang_berbunga=2000.0, kas=800.0, ekuitas=4000.0, penjualan_setahun=5000.0, ebitda_setahun=1000.0,
                                  laba_bersih_setahun=500.0))
_pf3 = AS.pro_forma(_pf2['ringkasan'], dict(utang_berbunga=2000.0, kas=800.0, ekuitas=4000.0), dict(_P, sumber_ekuitas='saham'))
cek('pro forma: modal sendiri dari saham menambah ekuitas', dekat(_pf3['der_sesudah'], 2500 / 4500.0) and dekat(_pf3['kas_sesudah'], 800.0))
cek('pro forma: kenaikan penjualan %', dekat(_pf['penjualan_naik_persen'], 1000 / 5000.0))
cek('simulasi: parameter kurang -> belum siap', AS.simulasi({'kapasitas': 1}, None)['siap'] is False)
cek('simulasi: proyek rugi -> NPV negatif + peringatan', (lambda r: r['ringkasan']['npv_proyek'] < 0 and any('NPV' in w for w in r['peringatan']))(
    AS.simulasi(dict(_P, harga=5.0), None)))
cek('irr: tanpa pergantian tanda -> None', AS.irr([-1, -1, -1]) is None and AS.irr([1, 2]) is None)


# ---------- HSC (konsentrasi kepemilikan) ----------
import idx_hsc as H            # noqa: E402
_TEKS = """Nomor : Peng-HSC-00088/BEI.WAS/11-2026
Tanggal : 11 November 2026
Data per 30 Oktober 2026
  1   AAAA    PT Alfa Tbk                          93,25    Baru
  2   BBBB*   PT Beta Tbk                          95,10
  3   CCCC**  PT Gamma Tbk                         100,00   Baru
  4   DDDD*** PT Delta Tbk                         92,5
"""
_h = H.urai(_TEKS)
_b = {r['kode']: r for r in _h['baris']}
cek('hsc: baris terbaca & koma desimal', len(_h['baris']) >= 3 and abs(float(_b['AAAA']['persen']) - 93.25) < 1e-9)
cek('hsc: tanda bintang & status baru', _b['BBBB']['tanda'] == '*' and _b['CCCC']['tanda'] == '**' and _b['AAAA']['baru'] and not _b['BBBB']['baru'])
cek('hsc: nomor pengumuman', 'HSC-00088' in (_h['nomor'] or ''))
import folder_impor as FI     # noqa: E402
import tempfile  # noqa: E402
with tempfile.TemporaryDirectory() as _d:
    _pr = os.path.join(_d, 'proyek')          # folder proyek; folder 'file import' baru ada di _d (satu tingkat di atas)
    os.makedirs(_pr)
    _baru = os.path.join(_d, 'file import', 'file hsc')
    cek('folder_impor: default di atas folder proyek', FI.folder_impor('file hsc', base=_pr) == _baru)
    os.makedirs(os.path.join(_pr, 'file hsc'))
    cek('folder_impor: pakai folder paling lama bila hanya itu ada', FI.folder_impor('file hsc', base=_pr) == os.path.join(_pr, 'file hsc'))
    os.makedirs(os.path.join(_pr, 'file import', 'file hsc'))
    cek('folder_impor: folder lama di dalam proyek dipakai sebelum dipindah', FI.folder_impor('file hsc', base=_pr) == os.path.join(_pr, 'file import', 'file hsc'))
    os.makedirs(_baru)
    cek('folder_impor: folder baru di atas proyek diutamakan', FI.folder_impor('file hsc', base=_pr) == _baru)


# ---------- Penjalan tugas impor (tanpa Django: call_command ditiru) ----------
import types as _ty  # noqa: E402
import time as _tm   # noqa: E402
_dipanggil = []
def _tiruan(nama, *a, stdout=None, stderr=None):
    _dipanggil.append((nama, a))
    if nama == 'import_hsc':
        raise RuntimeError('boom')
_m = {'django': _ty.ModuleType('django'), 'django.core': _ty.ModuleType('django.core'),
      'django.core.management': _ty.ModuleType('django.core.management'), 'django.db': _ty.ModuleType('django.db'),
      'django.core.management.base': _ty.ModuleType('django.core.management.base')}
_m['django.core.management.base'].CommandError = type('CommandError', (Exception,), {})
_m['django.core.management'].call_command = _tiruan
_m['django.db'].connections = _ty.SimpleNamespace(close_all=lambda: None)
_asli = {k: sys.modules.get(k) for k in _m}
sys.modules.update(_m)
try:
    import tugas_impor as TI  # noqa: E402
    TI.mulai(['semua'], kering=True, minggu=260)
    while TI.status()['status'] == 'berjalan':
        _tm.sleep(0.05)
    _st = TI.status()
    cek('tugas impor: urutan sama dengan mulai.ps1', [c[0] for c in _dipanggil] == ['sinkron_makro', 'import_laporan_idx', 'import_laporan_pdf', 'import_annual_report', 'import_hsc', 'import_ringkasan_saham', 'import_kepemilikan', 'sinkron_harga'])
    cek('tugas impor: argumen makro & simulasi', ('--seed', '--minggu', '260', '--kering') in [c[1] for c in _dipanggil])
    cek('tugas impor: satu gagal tidak menghentikan yang lain', _st['status'] == 'ada_galat'
        and [l['status'] for l in _st['langkah']] == ['ok', 'ok', 'ok', 'ok', 'gagal', 'ok', 'ok', 'ok'])
    try:
        TI.mulai(['tidak_ada']); _ditolak = False
    except ValueError:
        _ditolak = True
    cek('tugas impor: tugas tidak dikenal -> ValueError', _ditolak)
    _dipanggil.clear()
    TI.mulai_perintah([{'kunci': 'unggah:ringkasan', 'judul': 'a.xlsx', 'perintah': 'import_ringkasan_saham', 'args': ['--file', 'a.xlsx']}])
    while TI.status()['status'] == 'berjalan':
        _tm.sleep(0.05)
    cek('tugas impor: perintah khusus (unggah satu berkas) memakai argumennya', _dipanggil == [('import_ringkasan_saham', ('--file', 'a.xlsx'))] and TI.status()['status'] == 'selesai')
    cek('tugas impor: pengalih stdout tidak menelan tulisan thread lain', isinstance(sys.stdout, TI._Pengalih) and TI._lokal.__dict__.get('log') is None)
finally:
    for k, v in _asli.items():
        if v is None:
            sys.modules.pop(k, None)
        else:
            sys.modules[k] = v


# ---- Radar pasar (hitungan murni) ----
import radar_hitung as rh  # noqa: E402
_L = dt.date(2026, 11, 13)
def _seri(f, n=330, vol=1000):
    return [(_L - dt.timedelta(days=i), f(i), vol) for i in range(n, -1, -1)]
_naik = _seri(lambda i: 1000 - i)              # naik terus
_turun = _seri(lambda i: 500 + i)              # turun terus
_mati = _seri(lambda i: 800, vol=0)            # tanpa volume -> dibuang
_gopek = _seri(lambda i: 40)                   # harga < 50 -> dibuang
_basi = [(_L - dt.timedelta(days=30 + i), 900, 10) for i in range(5, -1, -1)]  # tidak aktif
_r = rh.hitung_radar({'NAIK': _naik, 'TURN': _turun, 'MATI': _mati, 'GOPE': _gopek, 'BASI': _basi}, _L)
cek('radar: hanya emiten aktif dihitung', _r['jumlah_emiten'] == 2)
cek('radar: gainers/losers 1 bulan', _r['gainers']['1m'][0]['kode'] == 'NAIK' and _r['losers']['1m'][0]['kode'] == 'TURN')
cek('radar: nilai persen 1 minggu', dekat(_r['per_emiten']['NAIK']['1w'], (1000 / 993 - 1) * 100, 0.01))
cek('radar: naik/turun', _r['naik_turun']['ytd'] == {'naik': 1, 'turun': 1, 'tetap': 0})
_sek = rh.panas_sektor(_r['per_emiten'], {'NAIK': 'A', 'TURN': 'A'}, minimal=2)
cek('radar: median sektor', len(_sek) == 1 and _sek[0]['jumlah'] == 2)
cek('radar: sektor kecil dilewati', rh.panas_sektor(_r['per_emiten'], {'NAIK': 'A', 'TURN': 'A'}) == [])
cek('radar: yoy laba rugi', rh.pertumbuhan_yoy(50, -100) == 150.0 and rh.pertumbuhan_yoy(5, 0) is None)
_ak = {f'E{i:03d}' for i in range(300)}
_bl = [(k, 2026, 'Q2') for k in sorted(_ak)[:290]] + [(k, 2026, 'Q3') for k in sorted(_ak)[:5]] + [('X999', 2026, 'Q3'), ('E000', 2025, 'Q4')]
_ck = rh.cakupan_laporan(_bl, _ak)
cek('cakupan laporan: acuan periode terbaru (>=0,5%), hitung sudah/belum, emiten nonaktif diabaikan',
    _ck['periode'] == 'Q3 2026' and _ck['sudah'] == 5 and _ck['belum'] == 295 and _ck['emiten_aktif'] == 300
    and [x['jumlah'] for x in _ck['sebaran']] == [5, 285, 10])
_ck1 = rh.cakupan_laporan([('E000', 2027, 'Q1')] + _bl, _ak)
cek('cakupan laporan: satu laporan "terlalu awal" tidak jadi acuan', _ck1['periode'] == 'Q3 2026' and _ck1['sudah'] == 5)
cek('cakupan laporan: kosong', rh.cakupan_laporan([], set())['periode'] is None)


# ---- DER seragam: total liabilitas / total ekuitas (bukan ekuitas induk) ----
import valuasi_cheatsheet as vcs  # noqa: E402
_xt = {'tahun': 2025, 'periode': 'Q4', 'faktor': 1.0, 'laba': 10.0, 'rev': 100.0, 'ekuitas': 50.0, 'ekuitas_tot': 80.0,
       'liab': 160.0, 'saham': 10.0, 'kas': 1.0, 'cfo': 5.0}
_rw = vcs.riwayat_tahunan([_xt], _xt, {2025: _xt}, 100.0, {2025: 100.0}, {})
cek('riwayat DER memakai total ekuitas', dekat(_rw[0]['der'], 2.0, 0.001))
_xt2 = dict(_xt); _xt2.pop('ekuitas_tot')
cek('riwayat DER cadangan ke ekuitas induk', dekat(vcs.riwayat_tahunan([_xt2], _xt2, {2025: _xt2}, 100.0, {2025: 100.0}, {})[0]['der'], 3.2, 0.001))


# ---- statistik KPI (rata-rata, std, pita +-1/+-2) ----
import kpi_statistik as ks  # noqa: E402
_tk = [(dt.date(2020 + i // 4, 3 * (i % 4) + 3, 28), x) for i, x in enumerate([10, 12, 14, 16, 10, 12, 14, 16])]
_rk = ks.hitung_seri(_tk, 'TINGGI')
cek('KPI: rata-rata dan std sampel', dekat(_rk['rata'], 13.0) and dekat(_rk['std'], 2.3905, 0.001))
cek('KPI: pita +-1 dan +-2 std', dekat(_rk['batas']['plus1'], 13 + _rk['std']) and dekat(_rk['batas']['minus2'], 13 - 2 * _rk['std']))
cek('KPI: z-score terakhir & posisi', dekat(_rk['terakhir']['z'], 3 / _rk['std'], 0.001) and _rk['posisi']['kode'] == 'atas_jauh' and _rk['posisi']['kesan'] == 'baik')
cek('KPI: rata-rata per tahun', [(p['tahun'], p['rata']) for p in _rk['per_tahun']] == [(2020, 13.0), (2021, 13.0)])
cek('KPI: kurang dari 4 titik tanpa std', ks.hitung_seri(_tk[:3])['std'] is None and ks.hitung_seri([]) is None)
cek('KPI: ekstrem tinggi untuk KPI "rendah lebih baik" = waspada', ks.hitung_seri(_tk + [(dt.date(2022, 3, 28), 30)], 'RENDAH')['posisi']['kesan'] == 'waspada')


# ---- pertumbuhan: cadangan ke tahun penuh bila periode sama tahun lalu tidak ada ----
_fy = _mentah(2025, 'Q4', 1.0)                       # tahun penuh: pendapatan 1000, laba induk 130, cfo 160
_q2 = _mentah(2026, 'Q2', .6)                        # 6 bulan: pendapatan 600, laba induk 78, cfo 96
_pf = kt.bangun_periode([_fy, _q2])[-1]
cek('YoY cadangan: basis tahun penuh', _pf['yoy_basis'] == 'fy')
cek('YoY cadangan: pendapatan disetahunkan (600x2 vs 1000 = +20%)', dekat(_pf['rasio']['yoy_pendapatan'], 20.0, 0.01))
cek('YoY cadangan: laba disetahunkan (78x2 vs 130 = +20%)', dekat(_pf['rasio']['yoy_laba'], 20.0, 0.01))
cek('YoY cadangan: CFO disetahunkan', dekat(_pf['rasio']['yoy_cfo'], 20.0, 0.01))
cek('YoY cadangan: aset vs akhir tahun lalu', _pf['rasio']['yoy_aset'] == 0.0)
cek('YoY periode sama diutamakan', kt.bangun_periode([_mentah(2025, 'Q2', .5), _fy, _q2])[-1]['yoy_basis'] == 'periode_sama')
cek('YoY tanpa pembanding = None', kt.bangun_periode([_q2])[0]['rasio']['yoy_laba'] is None and kt.bangun_periode([_q2])[0]['yoy_basis'] is None)
_nb = dict(_q2, beban_keuangan=0)
_pn = kt.bangun_periode([_nb])[0]
cek('tanpa beban bunga: ditandai & lulus pemeriksaan', _pn['tanpa_beban_bunga'] and _pn['rasio']['cakupan_bunga'] is None
    and next(x for x in kt.kesehatan(_pn)['pemeriksaan']['daftar'] if x['kunci'] == 'cakupan_bunga')['lulus'] is True)
_nc = dict(_q2, capex=None, fcf=None, cfi=-50)
_pc = kt.bangun_periode([_nc])[0]
cek('FCF perkiraan dari arus kas investasi saat capex kosong', _pc['fcf_perkiraan'] and dekat(_pc['rasio']['margin_fcf'], (96 - 50) / 600 * 100, 0.01))
cek('capex terisi: bukan perkiraan', not kt.bangun_periode([_q2])[0]['fcf_perkiraan'])


# ---- statistik PER/PBV historis (rata-rata, std, harga tersirat) ----
_rh = [{'per_akhir_th': x, 'pbv_akhir_th': y} for x, y in [(8, 1.0), (10, 1.2), (12, 1.4), (14, 1.6), (16, 1.8)]]
_st = vcs.statistik_rasio_historis(_rh, 500.0, 4000.0, 11.0, 1.1)
cek('PER historis: rata-rata & std sampel', dekat(_st['per']['rata'], 12.0) and dekat(_st['per']['std'], 3.1623, 0.001))
cek('PER historis: harga tersirat = level x EPS', dekat(_st['per']['harga']['rata'], 12 * 500) and dekat(_st['per']['harga']['plus1'], (12 + 3.16227766) * 500, 0.01))
cek('PER historis: pita -2 std', dekat(_st['per']['level']['minus2'], 12 - 2 * 3.1623, 0.01))
cek('PBV historis: harga tersirat = level x BVPS', dekat(_st['pbv']['harga']['rata'], 1.4 * 4000))
cek('PER historis: z-score kini', dekat(_st['per']['z'], (11 - 12) / 3.1623, 0.001))
cek('PER historis: kurang dari 4 titik = None', vcs.statistik_rasio_historis(_rh[:3], 500.0, 4000.0, 11.0, 1.1)['per'] is None)
cek('PER historis: tanpa EPS = None', vcs.statistik_rasio_historis(_rh, None, 4000.0, 11.0, 1.1)['per'] is None)

# ---- ringkasan saham & kepemilikan >5% (parser + deteksi perubahan)
import os as _os
import tempfile as _tf
from decimal import Decimal as _D
import openpyxl as _ox
import idx_ringkasan as _ir
import idx_kepemilikan as _ik

cek('ringkasan: angka koma ribuan', _ir.angka('1,234.5') == _D('1234.5') and _ir.angka('-') is None and _ir.angka(None) is None)
cek('ringkasan: bulat dari float', _ir.bulat(12.0) == 12 and _ir.bulat('3,307,800') == 3307800)
cek('ringkasan: tanggal teks', _ir.tanggal_teks('13 Nov 2026') == dt.date(2026, 11, 13) and _ir.tanggal_teks('7 Agu 2026') == dt.date(2026, 8, 7))
cek('ringkasan: tanggal dari nama file', _ir.tanggal_dari_nama('x/Ringkasan Saham-20261113.xlsx') == dt.date(2026, 11, 13))
cek('kepemilikan: kunci nama abaikan PT dan tanda baca',
    _ik.kunci_nama('PT. BINTANG BAJA HITAM') == _ik.kunci_nama('BINTANG BAJA HITAM, PT') == 'BINTANG BAJA HITAM')

_tmp = _tf.mkdtemp()
_f1 = _os.path.join(_tmp, 'Ringkasan Saham-20261113.xlsx')
_wb = _ox.Workbook(); _ws = _wb.active
_ws.append(['No', 'Kode Saham', 'Nama Perusahaan', 'Remarks', 'Sebelumnya', 'Open Price', 'Tanggal Perdagangan Terakhir', 'First Trade',
            'Tertinggi', 'Terendah', 'Penutupan', 'Selisih', 'Volume', 'Nilai', 'Frekuensi', 'Index Individual', 'Offer', 'Offer Volume',
            'Bid', 'Bid Volume', 'Listed Shares', 'Tradeble Shares', 'Weight For Index', 'Foreign Sell', 'Foreign Buy',
            'Non Regular Volume', 'Non Regular Value', 'Non Regular Frequency'])
_ws.append([1, 'AADI', 'Adaro', '--MO1', 10525, 10650, '13 Nov 2026', 10650, 10850, 10500, 10700, 175, 10079600, 107967762500, 5638, 192.8,
            10725, 8100, 10700, 147400, 7786891760, 7786891760, 1415656922, 3307800, 1368500, 31088, 323335000, 3])
_ws.append([2, None, 'kosong', '', 0, 0, None, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
_wb.save(_f1)
_rr = _ir.baca_ringkasan(_f1)
cek('ringkasan: tanggal & jumlah baris', _rr['tanggal'] == dt.date(2026, 11, 13) and len(_rr['baris']) == 1)
cek('ringkasan: nilai kolom', _rr['baris'][0]['harga_penutupan'] == 10700 and _rr['baris'][0]['nilai'] == 107967762500
    and _rr['baris'][0]['foreign_buy'] == 1368500 and _rr['baris'][0]['saham_tradable'] == 7786891760)

_f2 = _os.path.join(_tmp, 'peng-2026-11-12-lima-persen.xlsx')
_wb = _ox.Workbook(); _ws = _wb.active
_ws.append(['KEPEMILIKAN EFEK DIATAS 5% BERDASARKAN SID (PUBLIK) per tanggal 12 Nov 2026 '])
_ws.append([])
_ws.append(['No', 'Kode Efek', 'Nama Emiten', 'Nama Pemegang Rekening Efek', 'Nama Pemegang Saham', 'Nama Rekening Efek', 'Alamat', 'Alamat (Lanjutan)',
            'Kebangsaan', 'Domisili', 'Status (Lokal/Asing)', 'Kepemilikan Per 11-NOV-2026', None, None, 'Kepemilikan Per 12-NOV-2026', None, None, 'Perubahan'])
_ws.append([None] * 11 + ['Jumlah Saham', 'Saham Gabungan Per Investor', 'Persentase', 'Jumlah Saham', 'Saham Gabungan Per Investor', 'Persentase', None])
_ws.append([1, 'AAAA', 'A Tbk', 'PT KUSTODIAN', 'PT BINTANG BAJA HITAM', 'rek1', 'x', 'x', None, 'INDONESIA', 'L', '100', '300', '10.00', '100', '300', '10.00', 0])
_ws.append([None, 'AAAA', None, 'PT KUSTODIAN 2', None, 'rek2', 'x', 'x', None, 'INDONESIA', 'L', '200', None, None, '200', None, None, 0])
_ws.append([2, 'AAAA', 'A Tbk', 'PT KUSTODIAN', 'BINTANG BAJA HITAM, PT', 'rek1', 'x', 'x', None, 'INDONESIA', 'L', '100', '300', '10.00', '100', '300', '10.00', 0])
_ws.append([3, 'AAAA', 'A Tbk', 'PT K3', 'BUDI', 'rek3', 'x', 'x', 'INDONESIAN', 'INDONESIA', 'L', '50', '500', '16.67', '50', '500', '16.67', 0])
_ws.append([4, 'BBBB', 'B Tbk', 'PT K3', 'OONA PTE LTD', 'rek4', 'x', 'x', None, 'SINGAPORE', 'A', '-', '-', '-', '1,000', '1,000', '25.00', '-'])
_ws.append([None] * 18)
_ws.append(['Keterangan'])
_ws.append(['Hitam = tidak ada perubahan'])
_wb.save(_f2)
_kk = _ik.baca_kepemilikan(_f2)
cek('kepemilikan: tanggal posisi = paling baru', _kk['tanggal'] == dt.date(2026, 11, 12))
cek('kepemilikan: nama kembar digabung, catatan kaki tidak dibaca', len(_kk['investor']) == 3)
_inv = {i['nama']: i for i in _kk['investor']}
cek('kepemilikan: gabungan & rincian', _inv['PT BINTANG BAJA HITAM']['jumlah'] == 300 and len(_inv['PT BINTANG BAJA HITAM']['rincian']) == 2
    and _inv['PT BINTANG BAJA HITAM']['persen'] == _D('10.00') and _inv['OONA PTE LTD']['status'] == 'A')
cek('kepemilikan: baru masuk (kolom lalu "-") terbaca', _inv['OONA PTE LTD']['jumlah'] == 1000)

_baru = _kk['investor']
_per, _sama = _ik.hitung_perubahan({}, _baru, set())
cek('perubahan: impor pertama = semua AWAL', len(_per) == 3 and {p['jenis'] for p in _per} == {'AWAL'} and _sama == 0)
_terakhir = {(i['kode'], i['kunci']): {'jumlah': i['jumlah'], 'persen': i['persen'], 'nama': i['nama']} for i in _baru}
_per, _sama = _ik.hitung_perubahan(_terakhir, _baru, {'AAAA', 'BBBB'})
cek('perubahan: file yang sama tidak mencatat apa pun', _per == [] and _sama == 3)
_t2 = dict(_terakhir)
_t2[('AAAA', 'BUDI')] = {'jumlah': 400, 'persen': _D('13.33'), 'nama': 'BUDI'}                       # sebelumnya lebih sedikit
_t2[('BBBB', 'OONA PTE LTD')] = {'jumlah': 1000, 'persen': _D('20.00'), 'nama': 'OONA PTE LTD'}       # hanya persentase berubah
_t2[('AAAA', 'SITI')] = {'jumlah': 700, 'persen': _D('23.00'), 'nama': 'SITI'}                       # sudah tidak ada di file -> keluar
_t2[('CCCC', 'ANDI')] = {'jumlah': 5, 'persen': _D('6'), 'nama': 'ANDI'}                             # emiten tidak ada di file -> jangan dianggap keluar
_per, _sama = _ik.hitung_perubahan(_t2, _baru, {'AAAA', 'BBBB', 'CCCC'})
_j = {(p['kode'], p['kunci']): p for p in _per}
cek('perubahan: naik', _j[('AAAA', 'BUDI')]['jenis'] == 'NAIK' and _j[('AAAA', 'BUDI')]['jumlah_sebelumnya'] == 400)
cek('perubahan: persentase saja', _j[('BBBB', 'OONA PTE LTD')]['jenis'] == 'PERSEN')
cek('perubahan: keluar bernilai 0', _j[('AAAA', 'SITI')]['jenis'] == 'KELUAR' and _j[('AAAA', 'SITI')]['jumlah'] == 0)
cek('perubahan: emiten di luar file tidak dianggap keluar', ('CCCC', 'ANDI') not in _j)
_t3 = {('AAAA', 'BUDI'): {'jumlah': 0, 'persen': _D('0'), 'nama': 'BUDI'}}
_per, _ = _ik.hitung_perubahan(_t3, [i for i in _baru if i['nama'] == 'BUDI'], {'AAAA'})
cek('perubahan: kembali masuk setelah keluar = BARU', _per[0]['jenis'] == 'BARU')
_per, _ = _ik.hitung_perubahan({}, [i for i in _baru if i['nama'] == 'BUDI'], {'AAAA'})
cek('perubahan: emiten sudah punya catatan, investor baru = BARU', _per[0]['jenis'] == 'BARU')

# ---- laba bersih disesuaikan: pos non-operasional (kasus PSAB: selisih kurs + other gains + other expenses)
import idx_laporan as _il
_lr_psab = [('Sales and revenue', 272026940.0, None), ('Cost of sales and revenue', 76886404.0, None),
            ('Finance income', 692587.0, None), ('Interest and finance costs', 6626169.0, None),
            ('Gains (losses) on changes in foreign exchange rates', 2686098.0, None),
            ('Other expenses', 208123063.0, None), ('Other gains (losses)', 298596382.0, None),
            ('Total profit (loss) before tax', 212263158.0, None), ('Total profit (loss)', 204838523.0, None),
            ('Gains (losses) on exchange differences on translation, after tax', 15023.0, None)]
_u, _b = _il.pos_nonoperasional(_lr_psab)
cek('nonop: untung = selisih kurs + other gains (OCI sesudah laba sebelum pajak tidak ikut)', _u == 2686098.0 + 298596382.0)
cek('nonop: beban = other expenses', _b == 208123063.0)
cek('nonop: laba bersih disesuaikan PSAB', dekat(204838523.0 - _u + _b, 111679106.0, 1))
_u2, _b2 = _il.pos_nonoperasional([('Other income', 25006.0, None), ('Gains (losses) on changes in foreign exchange rates', -4233612.0, None),
                                    ('Other expenses', 14806385.0, None), ('Total profit (loss) before tax', 1.0, None)])
cek('nonop: kerugian kurs (negatif) menambah laba disesuaikan', _u2 == 25006.0 - 4233612.0 and _b2 == 14806385.0)
cek('nonop: tanpa pos = nol', _il.pos_nonoperasional([('Sales and revenue', 5.0, None)]) == (0.0, 0.0))

_pen = [{'per_akhir_th': x, 'pbv_akhir_th': 1.0 + i * 0.1} for i, x in enumerate([10, 12, 11, 13, 9, 12, 11, 1518.7])]
_sp = vcs.statistik_rasio_historis(_pen, 500.0, 4000.0, 11.0, 1.1)['per']
cek('PER historis: pencilan 1.518x dikeluarkan', _sp['dibuang'] == [1518.7] and _sp['n'] == 7 and _sp['n_awal'] == 8)
cek('PER historis: rata-rata & rentang setelah pencilan keluar', dekat(_sp['rata'], 11.14, 0.05) and _sp['maksimum'] == 13)
cek('PER historis: semua level positif setelah pencilan keluar', all(v is not None and v > 0 for v in _sp['level'].values()))
_lebar = [{'per_akhir_th': x, 'pbv_akhir_th': 1.0} for x in [1, 2, 30, 40]]
_sl = vcs.statistik_rasio_historis(_lebar, 500.0, 4000.0, 11.0, 1.1)['per']
cek('PER historis: level <= 0 = None (bukan 0)', _sl['level']['minus2'] is None and _sl['harga']['minus2'] is None and _sl['level']['plus1'] > 0)
cek('PER historis: di bawah 6 titik tidak ada pembuangan', _sl['dibuang'] == [] and _sl['n'] == 4)

# ---- PDF laporan keuangan: catatan, kolom dua bahasa, angka tabel
import idx_pdf as _pdf
import ocr_pdf as _ocr
cek('parse_angka: format Indonesia 8.469 = 8469', _pdf.parse_angka('8.469') == 8469.0)
cek('parse_angka: 12.174.160', _pdf.parse_angka('12.174.160') == 12174160.0)
cek('parse_angka: (1,234.5) negatif Inggris', _pdf.parse_angka('(1,234.5)') == -1234.5)
cek('parse_angka: 1.234,56 Indonesia desimal', _pdf.parse_angka('1.234,56') == 1234.56)
cek('parse_angka: bukan angka = None', _pdf.parse_angka('abc') is None)
_baris = ["    Kas                                                                          Cash on hand",
          "       Rupiah (Catatan 40)                      8.469            8.284       Rupiah (Note 40)",
          "       Jumlah - Kas                            11.379           11.208       Total - Cash on hand",
          "4.   Kas dan Setara Kas                          4.   Cash"]
_ba = _pdf.baris_angka('\n'.join(_baris))
cek('baris_angka: 2 baris data (judul catatan tidak dihitung)', len(_ba) == 2)
cek('baris_angka: nilai dua kolom + label EN + grup', _ba[0]['nilai'] == [8469.0, 8284.0] and _ba[0]['label_en'].startswith('Rupiah') and _ba[0]['grup'] == 'Kas')
cek('kategori: kas penting', _pdf.kategori_catatan('Kas dan Setara Kas', 'Cash and Cash Equivalents') == ('kas', True))
cek('kategori: pinjaman bank = utang_bank', _pdf.kategori_catatan('Pinjaman Bank Jangka Pendek', 'Short-Term Bank Loans')[0] == 'utang_bank')
cek('kategori: kebijakan akuntansi tidak penting', _pdf.kategori_catatan('Informasi Kebijakan Akuntansi Material', '') == ('kebijakan_akuntansi', False))
cek('kategori: peristiwa setelah periode', _pdf.kategori_catatan('Peristiwa Setelah Periode Pelaporan', '')[0] == 'peristiwa_setelah')

def _hal(*judul):
    return '\n'.join(f"{n}.   {i}{' ' * (50 - len(i))}{n}.   {e}\n\n     isi catatan {n} lorem ipsum dolor" for n, i, e in judul)
_halaman = [
    "Daftar isi\n1.   Tidak dihitung",
    _hal((1, 'Umum', 'General'), (2, 'Kas', 'Cash')),
    _hal((3, 'Piutang Usaha', 'Trade Receivables')),
    "     isi halaman tanpa judul\n" + _hal((5, 'Utang Bank', 'Bank Loans')),
]
_j = _pdf.temukan_catatan(_halaman)
cek('catatan: judul berurutan terbaca (1,2,3,5)', [x['nomor'] for x in _j] == [1, 2, 3, 5])
cek('catatan: judul ID/EN terpisah', _j[0]['judul_id'] == 'Umum' and _j[0]['judul_en'] == 'General')
_cat, _ = _pdf.bangun_catatan(_halaman, _j)
cek('catatan: rentang halaman & teks berisi nomor sendiri saja', _cat[1]['halaman_awal'] == 2 and 'isi catatan 2' in _cat[1]['teks'] and 'isi catatan 3' not in _cat[1]['teks'])
cek('catatan: nomor 5 di halaman 4 tercatat hlm 4', _cat[3]['halaman_awal'] == 4)

_dua = '\n'.join(f"{'Perseroan menjalankan usaha nomor %d' % i:<45}   {'The Company runs business no %d' % i}" for i in range(12))
_pk = _pdf.pisah_dua_kolom(_dua)
cek('dua kolom: halaman narasi dipecah ID/EN', _pk is not None and _pk[0].startswith('Perseroan') and _pk[1].startswith('The Company'))
_tab = '\n'.join(f"{'Pos nomor %d' % i:<30}{i * 1000:>14,}{i * 900:>14,}   {'Item %d' % i}" for i in range(1, 13))
cek('dua kolom: tabel angka tidak dipecah', _pdf.pisah_dua_kolom(_tab) is None)

_d, _p = _pdf.kenali_periode("Laporan Keuangan Konsolidasian\nPada Tanggal 30 September 2026 dan 31 Desember 2025\n")
cek('periode: 30 September 2026 = Q3', str(_d) == '2026-09-30' and _p == 'Q3')
_d, _p = _pdf.kenali_periode("Penjelasan ... untuk periode yang berakhir pada 31 Desember 2025\nJakarta, 30 April 2026")
cek('periode: surat memakai tanggal berakhir, bukan tanggal surat', str(_d) == '2025-12-31' and _p == 'Q4')
cek('emiten: nama di sampul dikenali (PT/Tbk diabaikan)',
    _pdf.kenali_emiten("PT ADHI KARYA (Persero) Tbk\nDAN ENTITAS ANAK", [('PTPP', 'PT PP (Persero) Tbk'), ('ADHI', 'PT Adhi Karya (Persero) Tbk')]) == 'ADHI')
cek('emiten: tidak dikenal = None', _pdf.kenali_emiten("PT Tidak Ada Tbk", [('ADHI', 'PT Adhi Karya (Persero) Tbk')]) is None)
cek('surat: pendek + Perihal dikenali', _pdf.apakah_surat(["No: 1\nPerihal : Penjelasan Opini    Subject: Explanation"]))
cek('surat: dokumen panjang bukan surat', not _pdf.apakah_surat(['Perihal : x'] * 20))
_bab = _pdf.bab_halaman(["sampul", "01\nIkhtisar\nKinerja\nPerformance Highlight", "isi a", "05\nTata Kelola\nPerusahaan\nCorporate Governance", "isi b"])
cek('bab: halaman pembatas menentukan bab halaman berikutnya', _bab == ['pembukaan', 'ikhtisar_kinerja', 'ikhtisar_kinerja', 'tata_kelola', 'tata_kelola'])

# ---- OCR (tanpa mesin OCR: hanya logika penyusunan teks)
cek('ocr: halaman tanpa teks dikenali', _ocr.halaman_tanpa_teks(['teks ' * 20, '  \n ', 'abc']) == [2, 3])
_kotak = lambda x, y: [[x, y], [x + 50, y], [x + 50, y + 10], [x, y + 10]]
cek('ocr: hasil disusun per baris, kiri ke kanan', _ocr.susun_baris([(_kotak(200, 101), 'Jumlah', 0.9), (_kotak(10, 100), 'Kas', 0.9), (_kotak(10, 140), 'Total', 0.9)]) == 'Kas   Jumlah\nTotal')
cek('ocr: hasil kosong = teks kosong', _ocr.susun_baris(None) == '')
_h, _ok, _kos = _ocr.lengkapi_halaman('tidak-ada.pdf', ['isi ' * 20], semua=False)
cek('ocr: tanpa halaman kosong tidak memanggil OCR', _ok == [] and _kos == [] and _h == ['isi ' * 20])
cek('pdf: judul catatan bukan kalimat kebijakan', _pdf.judul_wajar('Rekonsiliasi Liabilitas Konsolidasian yang Timbul dari Aktivitas Pendanaan Reconciliation') and not _pdf.judul_wajar('Menentukan harga transaksi, setelah dikurangi') and not _pdf.judul_wajar('Mengakui pendapatan ketika kewajiban') and _pdf.judul_wajar('Kas dan Setara Kas'))
_tmp = os.path.join(_tf.mkdtemp(), 'proyek')
os.makedirs(os.path.join(_tmp, '..', 'file import', 'file laporan keuangan'))
cek('folder_impor: nama lama dipakai bila folder baru belum ada', FI.folder_impor('file lk excel', base=_tmp, alias=('file laporan keuangan',)).endswith('file laporan keuangan'))
os.makedirs(os.path.join(_tmp, '..', 'file import', 'file lk excel'))
cek('folder_impor: folder baru diutamakan', FI.folder_impor('file lk excel', base=_tmp, alias=('file laporan keuangan',)).endswith('file lk excel'))

# ---- unggah berkas dari web
def _raises(exc, fn, *a):
    try:
        fn(*a)
    except exc:
        return True
    return False


import unggah_impor as _ui   # noqa: E402


class _Up:
    def __init__(self, nama, isi):
        self.name, self._isi, self.size = nama, isi, len(isi)

    def chunks(self):
        yield self._isi


_ub_akar = _tf.mkdtemp()
_ub = os.path.join(_ub_akar, 'proyek')
os.makedirs(_ub)
cek('unggah: nama berkas dibersihkan dari path & karakter aneh', _ui.nama_aman('..\\..\\x/../Lap <KU> 2026.pdf') == 'Lap _KU_ 2026.pdf')
cek('unggah: ekstensi salah ditolak', _raises(_ui.Galat, _ui.periksa_isi, 'a.exe', b'MZ', 10, 'laporan_pdf'))
cek('unggah: isi bukan pdf ditolak walau ekstensi pdf', _raises(_ui.Galat, _ui.periksa_isi, 'a.pdf', b'PK\x03\x04', 10, 'laporan_pdf'))
cek('unggah: berkas kosong ditolak', _raises(_ui.Galat, _ui.periksa_isi, 'a.pdf', b'', 0, 'laporan_pdf'))
cek('unggah: xlsx valid', _ui.periksa_isi('a.xlsx', b'PK\x03\x04', 10, 'ringkasan') == '.xlsx')
cek('unggah: kode emiten tidak valid ditolak', _raises(_ui.Galat, _ui.periksa_kode, 'BB/CA'))
_p = _ui.simpan('ringkasan', _Up('Ringkasan Saham-20261120.xlsx', b'PK\x03\x04xx'), base=_ub)
cek('unggah: tersimpan di folder jenis', _p.endswith(os.path.join('file import', 'file ringkasan saham', 'Ringkasan Saham-20261120.xlsx')) and os.path.isfile(_p))
_p2 = _ui.simpan('annual_report', _Up('AR2025.pdf', b'%PDF-1.7 x'), kode='bull', base=_ub)
cek('unggah: laporan tahunan masuk subfolder berkode', os.path.join('file annual report', 'BULL', 'AR2025.pdf') in _p2)
cek('unggah: tidak meninggalkan berkas sementara', not [f for _, _, fs in os.walk(_ub_akar) for f in fs if f.endswith('.unggah')])
_l = _ui.langkah('laporan_pdf', _p2, 'adhi', '', True, True)
cek('unggah: argumen perintah per berkas', _l['perintah'] == 'import_laporan_pdf' and _l['args'] == ['--file', _p2, '--kode', 'ADHI', '--ulang', '--kering'])
cek('unggah: periode cheat sheet divalidasi; kosong = dibaca dari nama berkas', _raises(_ui.Galat, _ui.langkah, 'cheatsheet', 'x.xlsx', '', 'Q9', False, False) and '--periode' in _ui.langkah('cheatsheet', 'x.xlsx', '', 'Q3', False, False)['args'] and '--periode' not in _ui.langkah('cheatsheet', 'x.xlsx', '', '', False, False)['args'])
cek('unggah: opsi ulang diabaikan untuk jenis tanpa ulang', '--ulang' not in _ui.langkah('ringkasan', _p, '', '', True, False)['args'])
cek('unggah: daftar berkas menampilkan subfolder', [b['nama'] for b in _ui.daftar_berkas('annual_report', base=_ub)] == ['BULL/AR2025.pdf'])
cek('unggah: path di luar folder ditolak', _raises(_ui.Galat, _ui.path_berkas, 'annual_report', '../../file lk pdf/x.pdf', _ub) and _ui.path_berkas('annual_report', 'BULL/AR2025.pdf', _ub) == _p2)
cek('unggah: kode dibaca dari subfolder', _ui.kode_dari_path('annual_report', _p2, _ub) == 'BULL')

import datetime as _dt
cek('periode dari tanggal: 30 Sep -> Q3', sg.periode_dari_tanggal(_dt.date(2026, 9, 30)) == (2026, 'Q3'))
cek('periode dari tanggal: bukan akhir kuartal -> None', sg.periode_dari_tanggal(_dt.date(2026, 8, 15)) is None and sg.periode_dari_tanggal(None) is None)
cek('PDF Q3 lebih baru dari Breakdown Q2', sg.pdf_lebih_baru((2026, 'Q3'), (2026, 'Q2')) is True)
cek('PDF sama dengan Breakdown -> tidak lebih baru', sg.pdf_lebih_baru((2026, 'Q3'), (2026, 'Q3')) is False)
cek('PDF lebih lama -> tidak lebih baru', sg.pdf_lebih_baru((2025, 'Q4'), (2026, 'Q1')) is False)
cek('tanpa Breakdown, PDF dianggap lebih baru', sg.pdf_lebih_baru((2026, 'Q3'), None) is True and sg.pdf_lebih_baru(None, None) is False)

# ---- parser catatan PDF: segmen & mata uang asing (fixtur teks nyata ADHI / BULL / PSAB)
import os as _os                       # noqa: E402
import pdf_segmen as ps                # noqa: E402
_fx = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'fixtur_pdf')


def _baca(nama):
    with open(_os.path.join(_fx, nama), encoding='utf-8') as f:
        return f.read()


cek('pdf angka: titik ribuan Indonesia', ps.nilai('349.987.182.214') == 349987182214.0)
cek('pdf angka: koma ribuan Inggris', ps.nilai('4,569,272') == 4569272.0)
cek('pdf angka: digit terpecah PDF', ps.nilai('4 47,623,745,849') == 447623745849.0 and ps.nilai('1 ,455,860') == 1455860.0
    and ps.nilai('6 .088') == 6088.0)
cek('pdf angka: kurung = negatif & spasi dalam kurung', ps.nilai('( 12,639,480)') == -12639480.0 and ps.nilai('(48.693.187)') == -48693187.0)
cek('pdf angka: strip = nol, desimal, bukan angka', ps.nilai('--') == 0.0 and ps.nilai('0.791') == 0.791 and ps.nilai('Rp') is None)

_sa = ps.parse_segmen(_baca('adhi_segmen.txt'))
cek('segmen ADHI: 4 segmen dari header berlapis', [p['nama'] for p in _sa['produk']] ==
    ['Teknik dan Konstruksi', 'Properti dan Hospitality', 'Manufaktur', 'Investasi dan Konsesi'])
cek('segmen ADHI: periode berjalan, bukan tahun lalu', _sa['periode'] == '30 September 2026' and _sa['produk'][0]['pendapatan'] == 4679702927878.0)
cek('segmen ADHI: beban pokok tersebar di 3 baris terbaca', _sa['produk'][0]['beban_pokok'] == -3967912472662.0 and _sa['konsolidasi']['beban_pokok'] == -4497103262108.0)
cek('segmen ADHI: aset & liabilitas segmen', _sa['produk'][1]['aset'] == 9123963256715.0 and _sa['produk'][2]['liabilitas'] == 769567891647.0)
cek('segmen ADHI: jumlah segmen + eliminasi cocok konsolidasi', _sa['cocok'] == {'pendapatan': True} and _sa['mata_uang'] == 'IDR')
_bd = ps.ke_breakdown(_sa, 1000000.0)
cek('segmen ADHI -> Breakdown: COGS positif, skala dibagi', next(r for r in _bd if r['item'] == 'COGS')['nominal'] == 3967912.472662
    and len([r for r in _bd if r['kategori'] == 'PRODUK']) == 16)

_sb = ps.parse_segmen(_baca('bull_segmen.txt'))
cek('segmen BULL: 3 segmen format baris', [p['nama'] for p in _sb['produk']] == ['Minyak, FPSO dan FSO', 'Gas', 'Lainnya'])
cek('segmen BULL: pendapatan, laba, aset, liabilitas', _sb['produk'][0]['pendapatan'] == 169287052.0 and _sb['produk'][1]['laba'] == -6772798.0
    and _sb['produk'][0]['aset'] == 272413158.0 and _sb['produk'][2]['liabilitas'] == 3358372.0)
cek('segmen BULL: konsolidasi cocok & USD', _sb['cocok'] == {'pendapatan': True} and _sb['mata_uang'] == 'USD')
cek('segmen BULL: aset konsolidasi dibaca (jangkar skala)', _sb['konsolidasi'].get('aset') == 548476788.0)
cek('segmen BULL: geografi tanpa kolom eliminasi/konsolidasi', [g['nama'] for g in _sb['geografi']] == ['Indonesia', 'Singapura dan Marshall'])
_tambahan = _baca('bull_segmen.txt') + """

                          Pendapatan segmen yang dilaporkan diatas                 Segment revenue reported above represents
                          merupakan pendapatan yang dihasilkan dari                revenue generated from external customers.

                                                Penyusutan dan amortisasi/          Pengeluaran modal/
                          Minyak, FPSO dan FSO    1 4.451.248     1 2.622.314    125.910.069               -       Oil, FPSO and FSO
                          Konsolidasian           1 5.840.925     1 3.275.155    151.921.610               -            Consolidated
"""
cek('segmen BULL: kalimat "Pendapatan segmen ..." bukan header tabel & tidak menimpa', ps.parse_segmen(_tambahan)['produk'][0]['pendapatan'] == 169287052.0)
cek('segmen: teks kosong / tanpa tabel -> None', ps.parse_segmen('') is None and ps.parse_segmen('Segmen usaha terdiri dari A dan B.') is None)

_ma = ps.parse_mata_uang_asing(_baca('adhi_mata_uang.txt'))
cek('mata uang ADHI: format kolom, 4 mata uang urut header', _ma['format'] == 'kolom' and [m['kode'] for m in _ma['mata_uang']] == ['USD', 'JPY', 'EUR', 'PHP'])
cek('mata uang ADHI: periode berjalan, jumlah asli, total ekuivalen Rp', _ma['periode'] == '30 September 2026' and _ma['mata_uang'][0]['aset_asli'] == 4569272.0
    and _ma['total']['aset_eq'] == 84176142475.0 and _ma['mata_uang_pelapor'] == 'IDR' and _ma['cocok'] is True)
_sm = ps.sensitivitas_moneter(_ma)
cek('mata uang ADHI: aset asing naik saat rupiah melemah', dekat(_sm[1]['dampak'], 8417614247.5, 1) and dekat(_sm[0]['dampak'], 4208807123.75, 1))

_mp = ps.parse_mata_uang_asing(_baca('psab_mata_uang.txt'))
cek('mata uang PSAB: format baris, pelapor USD', _mp['format'] == 'baris' and _mp['mata_uang_pelapor'] == 'USD' and _mp['periode'] == '30 September 2026')
cek('mata uang PSAB: total aset & liabilitas cocok dengan jumlah baris', _mp['cocok'] is True and _mp['total']['aset_eq'] == 45003996.0
    and _mp['total']['liab_eq'] == 93697183.0 and _mp['total']['neto_eq'] == -48693187.0)
_idr = next(m for m in _mp['mata_uang'] if m['kode'] == 'IDR')
cek('mata uang PSAB: IDR dijumlah dari semua baris (bukan hanya baris berlabel)', _idr['aset_eq'] == 20136054.0 and _idr['liab_eq'] == 92798508.0)
cek('mata uang PSAB: baris bertanda tangan satu kode (SGD tanpa label) ikut', next(m for m in _mp['mata_uang'] if m['kode'] == 'SGD')['aset_eq'] == 24549190.0)
cek('mata uang PSAB: kolom periode lalu (AUD 28.152) tidak ikut', all(m['kode'] != 'AUD' for m in _mp['mata_uang']))
_s2 = ps.sensitivitas_moneter(_mp)
cek('mata uang PSAB: utang rupiah turun nilainya saat rupiah melemah (untung)', _mp['terpapar']['neto_eq'] == -72662454.0
    and _s2[1]['dampak'] > 0 and dekat(_s2[1]['dampak'], 72662454.0 * (1 - 1 / 1.1), 1))
cek('mata uang: teks tanpa tabel -> None', ps.parse_mata_uang_asing('Tidak ada tabel di sini.') is None and ps.parse_mata_uang_asing('') is None)
cek('periode header: format Inggris & numerik', ps.parse_segmen.__module__ == 'pdf_segmen' and ps._periode_header(['30/09/2026  31/12/2025']) == '30/09/2026'
    and ps._periode_header(['September 30, 2026']) == '30 September 2026')

cek('idx_laporan: sheet informasi umum dikenali dengan/tanpa akhiran m', _il._nama_sheet_umum(['Context', '1000000m', '1210000m']) == '1000000m'
    and _il._nama_sheet_umum(['Context', '1000000', '1210000']) == '1000000'
    and _il._nama_sheet_umum(['Context', '1210000m']) is None)

import unduh_idx as _ud   # noqa: E402
import tempfile as _tf2   # noqa: E402
import os as _os2         # noqa: E402

_xl = b'PK\x03\x04' + b'x' * 3000
_lamp = lambda nama, tipe='xlsx': {'File_Path': f'/Portals/0/StaticData/Laporan Keuangan Tahun 2026/TW3/SWAT/{nama}', 'File_Name': nama, 'File_Type': f'.{tipe}'}
_api = lambda *lamp: {'Results': [{'KodeEmiten': 'SWAT', 'Attachments': list(lamp)}]}

cek('unduh: periode terbaru urut dari yang paling baru (akhir Nov 2026 = Q3 2026)', _ud.kandidat_periode(dt.date(2026, 11, 29))[:3] == [(2026, 'tw3'), (2026, 'tw2'), (2026, 'tw1')]
    and _ud.kandidat_periode(dt.date(2026, 2, 10))[0] == (2025, 'audit'))
cek('unduh: nama berkas & alamat statis mengikuti pola IDX', _ud.nama_berkas('SWAT', 2026, 'tw3') == 'FinancialStatement-2026-III-SWAT.xlsx'
    and _ud.nama_berkas('SWAT', 2025, 'audit') == 'FinancialStatement-2025-Tahunan-SWAT.xlsx'
    and _ud.url_statis('SWAT', 2026, 'tw3').endswith('/Laporan%20Keuangan%20Tahun%202026/TW3/SWAT/FinancialStatement-2026-III-SWAT.xlsx'))
cek('unduh: kode dipisah koma/spasi, huruf besar, tanpa duplikat; kode ngawur ditolak', _ud.daftar_kode('swat, cass  SWAT;bbca') == ['SWAT', 'CASS', 'BBCA']
    and _ud.daftar_kode('') == [] and _raises(ValueError, _ud.daftar_kode, 'SW AT!'))
cek('unduh: lampiran dipilih FinancialStatement .xlsx, bukan zip/pdf', _ud.pilih_xlsx(_api(_lamp('instance.zip', 'zip'), _lamp('laporan.pdf', 'pdf'), _lamp('FinancialStatement-2026-III-SWAT.xlsx')), 'SWAT', 2026, 'tw3')[1] == 'FinancialStatement-2026-III-SWAT.xlsx'
    and _ud.pilih_xlsx(_api(_lamp('instance.zip', 'zip')), 'SWAT', 2026, 'tw3') is None and _ud.pilih_xlsx({}, 'SWAT', 2026, 'tw3') is None)
cek('unduh: lampiran milik emiten lain diabaikan', _ud.pilih_xlsx({'Results': [{'KodeEmiten': 'CASS', 'Attachments': [_lamp('FinancialStatement-2026-III-CASS.xlsx')]}]}, 'SWAT', 2026, 'tw3') is None)
cek('unduh: alamat lampiran absolut, spasi jadi %20, %20 yang ada tidak digandakan', _ud.url_lampiran('/Portals/0/a b/c%20d.xlsx') == 'https://www.idx.co.id/Portals/0/a%20b/c%20d.xlsx')

with _tf2.TemporaryDirectory() as _d:
    _pj, _pb = [], []
    def _js(url):
        _pj.append(url)
        return _api(_lamp('FinancialStatement-2026-III-SWAT.xlsx')) if 'year=2026' in url and 'periode=tw3' in url else {'Results': []}
    def _bk(url):
        _pb.append(url)
        return _xl if 'FinancialStatement-2026-III-SWAT.xlsx' in url else None
    _h = _ud.unduh_terbaru('SWAT', _js, _bk, _d, hari_ini=dt.date(2026, 11, 29))
    cek('unduh: berkas terbaru diunduh dan disimpan dengan nama IDX', _h['status'] == 'baru' and _h['periode'] == 'tw3' and _os2.path.isfile(_os2.path.join(_d, 'FinancialStatement-2026-III-SWAT.xlsx'))
        and _os2.path.getsize(_h['path']) == len(_xl) and not any(f.endswith('.unduh') for f in _os2.listdir(_d)))
    _pj.clear(); _pb.clear()
    _h2 = _ud.unduh_terbaru('SWAT', _js, _bk, _d, hari_ini=dt.date(2026, 11, 29))
    cek('unduh: berkas yang sudah ada dilewati tanpa menghubungi IDX', _h2['status'] == 'ada' and not _pj and not _pb)
    _h3 = _ud.unduh_terbaru('SWAT', _js, _bk, _d, hari_ini=dt.date(2026, 11, 29), ulang=True)
    cek('unduh: --ulang mengunduh lagi walau sudah ada', _h3['status'] == 'baru' and len(_pj) == 1)

with _tf2.TemporaryDirectory() as _d:
    _h = _ud.unduh_terbaru('SWAT', lambda u: {'Results': []}, lambda u: _xl if 'TW3/SWAT/FinancialStatement-2026-III' in u else None, _d, hari_ini=dt.date(2026, 11, 29))
    cek('unduh: API kosong -> memakai alamat folder statis', _h['status'] == 'baru' and '/TW3/SWAT/' in _h['url'])

with _tf2.TemporaryDirectory() as _d:
    _h = _ud.unduh_terbaru('SWAT', lambda u: {'Results': []}, lambda u: None, _d, hari_ini=dt.date(2026, 11, 29))
    cek('unduh: tidak ada di IDX -> tidak_ada, mencatat periode yang dicoba', _h['status'] == 'tidak_ada' and '2026 tw3' in _h['catatan'] and '2025 tw3' in _h['catatan'] and not _os2.listdir(_d))
    open(_os2.path.join(_d, 'FinancialStatement-2026-II-SWAT.xlsx'), 'wb').write(_xl)
    _h = _ud.unduh_terbaru('SWAT', lambda u: {'Results': []}, lambda u: None, _d, hari_ini=dt.date(2026, 11, 29))
    cek('unduh: Q3 belum terbit tapi Q2 sudah ada di folder -> sudah terbaru', _h['status'] == 'ada' and _h['periode'] == 'tw2')
    _h = _ud.unduh_terbaru('SWAT', lambda u: _api(_lamp('FinancialStatement-2026-III-SWAT.xlsx')), lambda u: _xl, _d, hari_ini=dt.date(2026, 11, 29), simpan=False)
    cek('unduh: simulasi tidak menulis berkas', _h['status'] == 'akan_diunduh' and not _os2.path.exists(_os2.path.join(_d, 'FinancialStatement-2026-III-SWAT.xlsx')))
    _h = _ud.unduh_terbaru('SWAT', lambda u: _api(_lamp('FinancialStatement-2026-III-SWAT.xlsx')), lambda u: b'<html>Just a moment</html>' * 100, _d, hari_ini=dt.date(2026, 11, 29))
    cek('unduh: isi yang bukan xlsx (halaman tantangan) tidak disimpan', _h['status'] == 'ada' and not _os2.path.exists(_os2.path.join(_d, 'FinancialStatement-2026-III-SWAT.xlsx')))

def _blok(u):
    raise _ud.Diblokir('ditolak')
cek('unduh: pemblokiran IDX diteruskan ke pemanggil agar proses berhenti', _raises(_ud.Diblokir, lambda: _ud.unduh_terbaru('SWAT', _blok, lambda u: None, _tf2.gettempdir(), hari_ini=dt.date(2026, 11, 29))))
cek('unduh: argumen perintah dari layar', _ud.argumen_perintah('swat, cass', True, False, True) == (['SWAT', 'CASS'], ['--kode', 'SWAT,CASS', '--kering', '--tanpa-impor'])
    and _ud.argumen_perintah('', False, False, False) == ([], []) and _raises(ValueError, _ud.argumen_perintah, 'x!'))
cek('unduh: coba_json menolak halaman HTML', _raises(ValueError, _ud.coba_json, '<html>Just a moment</html>') and _ud.coba_json(' {"a": 1}') == {'a': 1})

_hi = dt.date(2026, 11, 29)
cek('unduh: pilihan periode: kosong=otomatis, periode saja=tahun terbaru, tahun saja=semua periodenya, keduanya=satu',
    _ud.kandidat_pilihan(_hi)[0] == (2026, 'tw3') and _ud.kandidat_pilihan(_hi, None, 'audit') == [(2025, 'audit')]
    and _ud.kandidat_pilihan(_hi, None, 'tw2') == [(2026, 'tw2')] and _ud.kandidat_pilihan(_hi, 2024) == [(2024, 'audit'), (2024, 'tw3'), (2024, 'tw2'), (2024, 'tw1')]
    and _ud.kandidat_pilihan(_hi, 2025, 'tw1') == [(2025, 'tw1')])
cek('unduh: pilihan periode/tahun yang salah ditolak', _raises(ValueError, _ud.kandidat_pilihan, _hi, None, 'q9') and _raises(ValueError, _ud.kandidat_pilihan, _hi, 1999))
cek('unduh: argumen periode & tahun dari layar', _ud.argumen_perintah('swat', False, False, False, '2025', 'AUDIT') == (['SWAT'], ['--kode', 'SWAT', '--tahun', '2025', '--periode', 'audit'])
    and _ud.argumen_perintah('', False, False, False, '', '') == ([], []) and _raises(ValueError, _ud.argumen_perintah, '', False, False, False, '20x', '')
    and _raises(ValueError, _ud.argumen_perintah, '', False, False, False, '', 'q1'))
with _tf2.TemporaryDirectory() as _d:
    _q = []
    _h = _ud.unduh_terbaru('SWAT', lambda u: (_q.append(u), {'Results': []})[1], lambda u: _xl if 'FinancialStatement-2025-Tahunan-SWAT.xlsx' in u else None, _d, hari_ini=_hi, tahun=2025, periode='audit')
    cek('unduh: periode tertentu hanya menanyakan periode itu', _h['status'] == 'baru' and _h['nama'] == 'FinancialStatement-2025-Tahunan-SWAT.xlsx'
        and all('year=2025' in u and 'periode=audit' in u for u in _q))

_bs = [('Cash and cash equivalents', 10.0, None), ('Total current assets', 50.0, None),
       ('Non-current advances on purchase of property, plant and equipment', 9.0, None),
       ('Property, plant, and equipment', 255.5, None), ('Right of use assets', 7.0, None), ('Goodwill', 3.0, None),
       ('Total assets', 400.0, None), ('Total liabilities', 150.0, None), ('Total equity', 250.0, None)]
_lr = [('Sales and revenue', 100.0, None), ('Total profit (loss) before tax', 20.0, None), ('Total profit (loss)', 15.0, None)]
_t = _il._terjemah('UMUM', _bs, _lr, [])['neraca']
cek('neraca IDX: aset tetap = Property, plant, and equipment (bukan uang muka, bukan hak guna)', _t['aset_tetap'] == 255.5)
cek('neraca IDX: goodwill terbaca', _t['goodwill'] == 3.0)
_t2 = _il._terjemah('UMUM', [b for b in _bs if b[0] not in ('Goodwill', 'Property, plant, and equipment')], _lr, [])['neraca']
cek('neraca IDX: tanpa pos aset tetap/goodwill = None (bukan 0, agar isian manual tidak terhapus)', _t2['aset_tetap'] is None and _t2['goodwill'] is None)
_nyata = sorted(glob.glob(os.path.join('file import', 'file lk excel', 'FinancialStatement-*.xlsx')))
if _nyata:
    _hn = []
    for _p in _nyata[:60]:      # sebagian jenis (asuransi, bank syariah, dll) memang belum didukung importer: dilewati di sini
        try:
            _hn.append(_il.baca_file(_p))
        except _il.FileTidakDikenal:
            pass
    cek(f'neraca IDX: dari {len(_hn)} file nyata, aset tetap tidak pernah melebihi total aset dan hampir semua terisi',
        all((r['neraca']['aset_tetap'] or 0) <= r['neraca']['total_aset'] for r in _hn) and sum(1 for r in _hn if r['neraca']['aset_tetap']) >= 0.9 * len(_hn))
    _swat = next((_il.baca_file(_p) for _p in _nyata if _p.endswith('2026-III-SWAT.xlsx')), None)
    if _swat:
        cek('neraca IDX: SWAT Q3 aset tetap = 255.732.170.610 (satuan penuh)', _swat['neraca']['aset_tetap'] == 255732170610.0)

_jam = [1000.0]
_c = _ud.CacheTidakAda(None, hari=3, sekarang=lambda: _jam[0])
_c.catat('SWAT', 2026, 'tw3')
cek('cache tidak-ada: diingat, lalu kedaluwarsa setelah 3 hari', _c.kosong('SWAT', 2026, 'tw3') and not _c.kosong('SWAT', 2026, 'tw2')
    and (_jam.__setitem__(0, 1000.0 + 2 * 86400) or _c.kosong('SWAT', 2026, 'tw3')) and (_jam.__setitem__(0, 1000.0 + 4 * 86400) or not _c.kosong('SWAT', 2026, 'tw3')))
with _tf2.TemporaryDirectory() as _d:
    _jam[0] = 5000.0
    _pc = _os2.path.join(_d, '.unduh_idx.json')
    _c1 = _ud.CacheTidakAda(_pc, hari=3, sekarang=lambda: _jam[0]); _c1.catat('CASS', 2026, 'tw3'); _c1.simpan()
    _c2 = _ud.CacheTidakAda(_pc, hari=3, sekarang=lambda: _jam[0])
    cek('cache tidak-ada: tersimpan di berkas dan terbaca lagi; berkas rusak = kosong', _c2.kosong('CASS', 2026, 'tw3')
        and (open(_pc, 'w').write('{rusak') or not _ud.CacheTidakAda(_pc, sekarang=lambda: _jam[0]).kosong('CASS', 2026, 'tw3')))

with _tf2.TemporaryDirectory() as _d:
    _jam[0] = 9000.0
    _ca = _ud.CacheTidakAda(None, hari=3, sekarang=lambda: _jam[0]); _n = []
    _kosong = lambda u: (_n.append(u), {'Results': []})[1]
    _h = _ud.unduh_terbaru('AAAA', _kosong, lambda u: None, _d, hari_ini=_hi, cache=_ca)
    _sebelum = len(_n)
    _h2 = _ud.unduh_terbaru('AAAA', _kosong, lambda u: None, _d, hari_ini=_hi, cache=_ca)
    cek('unduh: periode yang sudah dipastikan belum terbit tidak ditanyakan lagi ke IDX', _h['status'] == 'tidak_ada' and _sebelum == 5 and len(_n) == _sebelum
        and _h2['status'] == 'tidak_ada' and 'diingat belum ada' in _h2['catatan'])
    _h3 = _ud.unduh_terbaru('AAAA', _kosong, lambda u: None, _d, hari_ini=_hi, cache=_ca, ulang=True)
    cek('unduh: --ulang mengabaikan ingatan dan bertanya lagi', len(_n) == _sebelum + 5)

with _tf2.TemporaryDirectory() as _d:
    _kt = {}; _bk = []
    _ada = lambda u: _api(_lamp('FinancialStatement-2026-III-SWAT.xlsx')) if 'kodeEmiten=SWAT' in u and 'periode=tw3' in u else {'Results': []}
    _ud.unduh_terbaru('SWAT', _ada, lambda u: _xl, _d, hari_ini=_hi, konteks=_kt)
    _ud.unduh_terbaru('BBBB', lambda u: {'Results': []}, lambda u: (_bk.append(u), None)[1], _d, hari_ini=_hi, konteks=_kt)
    cek('unduh: setelah API terbukti bekerja, jawaban kosong tidak memicu tebakan alamat statis', _kt.get('api_ok') is True and not _bk)
    _bk2 = []
    _ud.unduh_terbaru('CCCC', lambda u: {'Results': []}, lambda u: (_bk2.append(u), None)[1], _d, hari_ini=_hi, konteks={})
    cek('unduh: sebelum API terbukti bekerja, alamat statis tetap dicoba sebagai cadangan', len(_bk2) == 5)
    _cx = _ud.CacheTidakAda(None)
    _ud.unduh_terbaru('DDDD', lambda u: _ud.coba_json('<html>Just a moment</html>'), lambda u: None, _d, hari_ini=_hi, cache=_cx)
    cek('unduh: jawaban yang bukan JSON (mis. tantangan) tidak diingat sebagai belum terbit', not _cx.data)

# ---- watchlist / skenario / portofolio / rencana (modul murni rencana_hitung)
import rencana_hitung as _rh   # noqa: E402
cek('jarak_persen naik/turun/tak terhitung', _rh.jarak_persen(100, 110) == 10.0 and _rh.jarak_persen(200, 150) == -25.0
    and _rh.jarak_persen(None, 5) is None and _rh.jarak_persen(0, 5) is None and _rh.jarak_persen('100.00', '90.00') == -10.0)
cek('jarak ke cut loss: positif di atas, negatif bila menembus', _rh.jarak_ke_cut_loss(100, 90) == 10.0
    and _rh.jarak_ke_cut_loss(88, 90) < 0 and _rh.jarak_ke_cut_loss(None, 90) is None)
cek('rasio risiko-imbalan 1:3 dan urutan harga yang tidak masuk akal -> None', _rh.rasio_risiko_imbalan(100, 90, 130) == 3.0
    and _rh.rasio_risiko_imbalan(100, 110, 130) is None and _rh.rasio_risiko_imbalan(100, 90, 95) is None
    and _rh.rasio_risiko_imbalan(100, None, 130) is None)
_nh, _tp = _rh.nilai_harapan([(80, 25), (100, 50), (130, 25)])
cek('nilai harapan tertimbang peluang', _nh == 102.5 and _tp == 100.0)
_nh2, _tp2 = _rh.nilai_harapan([(80, 20), (100, None), (130, 0)])
cek('nilai harapan: skenario tanpa peluang diabaikan; semuanya kosong -> None', _nh2 == 80.0 and _tp2 == 20.0
    and _rh.nilai_harapan([(80, None)]) == (None, 0.0) and _rh.nilai_harapan([]) == (None, 0.0))
cek('peringatan: menembus, dekat, target tercapai, aman', _rh.peringatan_harga(89, 90, 130)[0] == 'bahaya'
    and _rh.peringatan_harga(90, 90, 130)[0] == 'bahaya' and _rh.peringatan_harga(92, 90, 130)[0] == 'waspada'
    and _rh.peringatan_harga(135, 90, 130)[0] == 'baik' and _rh.peringatan_harga(110, 90, 130) == (None, None)
    and _rh.peringatan_harga(None, 90, 130) == (None, None) and _rh.peringatan_harga(110, None, None) == (None, None))
_p = _rh.ringkas_posisi(10, 1000, 1100)
cek('posisi: 10 lot = 1.000 lembar, modal/pasar/untung dihitung', _p['jumlah_lembar'] == 1000 and _p['nilai_modal'] == 1_000_000
    and _p['nilai_pasar'] == 1_100_000 and _p['untung_rugi'] == 100_000 and _p['untung_rugi_persen'] == 10.0)
_p2 = _rh.ringkas_posisi(5, 2000, None)
cek('posisi tanpa harga pasar: modal ada, untung rugi kosong', _p2['nilai_modal'] == 1_000_000 and _p2['nilai_pasar'] is None and _p2['untung_rugi'] is None)
cek('bobot persen', _rh.bobot_persen(250, 1000) == 25.0 and _rh.bobot_persen(None, 1000) is None and _rh.bobot_persen(5, 0) is None)
cek('harga masuk acuan: rata-rata beli > titik tengah zona > satu sisi zona', _rh.harga_masuk_acuan(90, 100, 95.5) == 95.5
    and _rh.harga_masuk_acuan(90, 100) == 95.0 and _rh.harga_masuk_acuan(None, 100) == 100.0 and _rh.harga_masuk_acuan(None, None) is None)
cek('urutan rencana yang benar lolos', _rh.cek_urutan_rencana(90, 100, 80, 120, 150) == [] and _rh.cek_urutan_rencana(None, None, None, None, None) == [])
_g = dict(_rh.cek_urutan_rencana(100, 90, 105, 80, 70))
cek('urutan rencana salah terdeteksi per field', 'zona_beli_atas' in _g and 'harga_cut_loss' in _g and 'target_1' in _g and 'target_2' in _g)
cek('skenario: urutan bear<base<bull', _rh.cek_skenario({'BEAR': 70, 'BASE': 100, 'BULL': 140}, {}) == []
    and _rh.cek_skenario({'BEAR': 120, 'BASE': 100}, {})[0][0] == 'BASE' and _rh.cek_skenario({'BEAR': 70, 'BULL': 60}, {})[0][0] == 'BULL')
cek('skenario: total peluang maksimal 100%', _rh.cek_skenario({}, {'BEAR': 30, 'BASE': 50, 'BULL': 20}) == []
    and _rh.cek_skenario({}, {'BEAR': 30, 'BASE': 50, 'BULL': 30})[0][0] == 'probabilitas' and _rh.cek_skenario({}, {'BEAR': None}) == [])

cek('peringatan watchlist: belum masuk -> di bawah cut loss bahaya, di zona beli baik, di atas zona aman',
    _rh.peringatan_watchlist('WATCHING', 85, 90, 100, 88, 130)[0] == 'bahaya' and _rh.peringatan_watchlist('SIAP_BELI', 95, 90, 100, 80, 130)[0] == 'baik'
    and _rh.peringatan_watchlist('RISET', 110, 90, 100, 80, 130) == (None, None) and _rh.peringatan_watchlist('WATCHING', 95, 90, None, 80, 130)[0] == None)
cek('peringatan watchlist: HOLD memakai cut loss/target; selesai & dihindari tanpa peringatan',
    _rh.peringatan_watchlist('HOLD', 135, 90, 100, 80, 130)[0] == 'baik' and _rh.peringatan_watchlist('HOLD', 79, 90, 100, 80, 130)[0] == 'bahaya'
    and _rh.peringatan_watchlist('SELESAI', 50, 90, 100, 80, 130) == (None, None) and _rh.peringatan_watchlist('HINDARI', 50, 90, 100, 80, 130) == (None, None))
_a = _rh.ringkas_aset_lain(1000, None, 'usd', 16300, 15_500_000, hari_ini='2026-12-14')
cek('aset lain: valas dikali kurs, untung/rugi terhadap modal Rp', _a['nilai_idr'] == 16_300_000 and _a['untung_rugi'] == 800_000
    and _a['untung_rugi_persen'] == 5.16)
cek('aset lain: valas tanpa kurs -> nilai Rp kosong; IDR tanpa kurs tetap terhitung; jumlah kosong -> semua None',
    _rh.ringkas_aset_lain(1000, None, 'USD')['nilai_idr'] is None and _rh.ringkas_aset_lain(5e6)['nilai_idr'] == 5e6
    and _rh.ringkas_aset_lain(None)['nilai_idr'] is None)
cek('aset lain: emas 10 gr x harga per gram', _rh.ringkas_aset_lain(10, 1_900_000, 'IDR', None, 15e6)['nilai_idr'] == 19e6)
_d = _rh.ringkas_aset_lain(100e6, None, 'IDR', None, None, 4.5, 20, '2026-01-01', '2027-01-01', hari_ini='2026-07-02')
cek('deposito: bunga bersih 4,5% - pajak 20% = 3,6 jt/thn; berjalan 182 hari; nilai jatuh tempo; hari tersisa',
    _d['bunga_bersih_per_tahun'] == 3_600_000 and dekat(_d['bunga_berjalan'], 3_600_000 * 182 / 365, 0.01)
    and _d['nilai_saat_jatuh_tempo'] == 103_600_000 and _d['hari_ke_jatuh_tempo'] == 183)
_d2 = _rh.ringkas_aset_lain(100e6, None, 'IDR', None, None, 4.5, 20, '2026-01-01', '2027-01-01', hari_ini='2027-03-01')
cek('deposito lewat jatuh tempo: bunga berjalan berhenti di jatuh tempo, peringatan bahaya',
    _d2['bunga_berjalan'] == 3_600_000 and _d2['hari_ke_jatuh_tempo'] < 0
    and _rh.peringatan_jatuh_tempo(_d2['hari_ke_jatuh_tempo'])[0] == 'bahaya')
cek('peringatan jatuh tempo: <=7 hari waspada, jauh/tanpa tanggal aman', _rh.peringatan_jatuh_tempo(5)[0] == 'waspada'
    and _rh.peringatan_jatuh_tempo(0)[0] == 'waspada' and _rh.peringatan_jatuh_tempo(30) == (None, None) and _rh.peringatan_jatuh_tempo(None) == (None, None))

# ---- laba induk disesuaikan (EPS/PER yang mencerminkan earning power)
import eps_hitung as _eh   # noqa: E402
cek('disesuaikan: untung non-operasional dikeluarkan, beban non-operasional ditambahkan balik',
    _eh.laba_induk_disesuaikan(1000, 1000, 200, 0) == 800 and _eh.laba_induk_disesuaikan(1000, 1000, 0, 150) == 1150
    and _eh.laba_induk_disesuaikan(1000, 1000, 200, 50) == 850)
cek('disesuaikan: kerugian non-operasional (penghasilan lain negatif) menaikkan laba', _eh.laba_induk_disesuaikan(500, 500, -100, 0) == 600)
cek('disesuaikan: porsi induk proporsional (induk 80% dari konsolidasi)', dekat(_eh.laba_induk_disesuaikan(1000, 800, 200, 0), 640, 1e-6))
cek('disesuaikan: tanpa laba induk pakai laba bersih penuh; kosong -> None; pos kosong = sama dengan laporan',
    _eh.laba_induk_disesuaikan(1000, None, 100, 0) == 900 and _eh.laba_induk_disesuaikan(None, None, 100, 0) is None
    and _eh.laba_induk_disesuaikan(1000, 900, None, None) == 900 and _eh.laba_induk_disesuaikan(1000, 900, 0, 0) == 900)
cek('disesuaikan: laba konsolidasi rugi -> porsi 1 (tidak meledak); angka Decimal/teks diterima',
    _eh.laba_induk_disesuaikan(-100, -80, 0, 0) == -80 and _eh.laba_induk_disesuaikan('1000.00', '1000.00', '200.00', '0') == 800)

# ---- satuan angka PDF segmen (AADI: PDF ribuan USD, laporan skala 1000) ----
_u, _j = ps.cari_satuan({'pendapatan': 3959192}, {'pendapatan': 3959192, 'aset': 6640006}, 1000)
cek('satuan PDF ribuan terdeteksi (skala laporan 1000)', _u == 1000 and abs(_j[0][1] - 1.0) < 1e-9)
_u, _j = ps.cari_satuan({'pendapatan': 3959192000}, {'pendapatan': 3959192}, 1000)
cek('satuan PDF penuh tetap 1', _u == 1)
_u, _j = ps.cari_satuan({'pendapatan': 5}, {'pendapatan': 3959192}, 1000)
cek('tak ada satuan cocok -> None', _u is None and _j)
_bd2 = ps.ke_breakdown({'produk': [{'nama': 'X', 'pendapatan': 3723399}], 'geografi': []}, 1000.0 / 1000)
cek('nominal ke_breakdown ribuan = angka PDF', abs(_bd2[0]['nominal'] - 3723399) < 1e-6)

# ---- catatan PDF: judul wajar, kurs, pendapatan (fixtur AADI) ----
import pdf_catatan as pc            # noqa: E402
import idx_pdf as ip               # noqa: E402
import unggah_impor as ui          # noqa: E402


def _fx(nama):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtur_pdf', nama), encoding='utf-8') as f:
        return f.read()


cek('judul wajar: judul PSAB asli & frasa benda biasa diterima',
    ip.judul_wajar('Aset keuangan yang Telah Ditentukan Penggunaannya') and ip.judul_wajar('Kas dan Setara Kas'))
cek('judul wajar: butir kalimat kebijakan ditolak',
    not ip.judul_wajar('Pelanggan telah menerima barang') and not ip.judul_wajar('Menentukan harga transaksi, setelah dikurangi diskon')
    and not ip.judul_wajar('Pendapatan diakui pada saat barang diserahkan.'))
_pos = pc.parse_posisi_moneter(_fx('aadi_catatan34_moneter.txt'))
cek('posisi moneter AADI: format kolom_eq, skala ribuan, cocok total',
    _pos and _pos['format'] == 'kolom_eq' and _pos['skala_ekuivalen'] == 1000.0 and _pos['cocok'] is True)
cek('posisi moneter AADI: neto IDR = aset bersih US$52,5 juta (nilai penuh)', _pos and abs(_pos['terpapar']['neto_eq'] - 52526000) < 1)
_ris = _fx('aadi_catatan41_risiko.txt')
_sens = pc.parse_sensitivitas_perusahaan(_ris)
cek('sensitivitas perusahaan: 10%, melemah turun 4.222, menguat naik 5.160',
    _sens and _sens['persen'] == 10 and _sens['melemah'] == {'arah': 'rendah', 'nilai': 4222.0}
    and _sens['menguat'] == {'arah': 'tinggi', 'nilai': 5160.0})
_pern = pc.parse_pernyataan_kurs(_ris)
cek('pernyataan kurs: lindung nilai alami, dominan USD, tanpa derivatif', _pern and _pern['lindung_alami'] and _pern['dominan'] == 'USD' and not _pern['ada_derivatif'])
_pend = pc.parse_pendapatan(_fx('aadi_catatan27_pendapatan.txt'))
cek('pendapatan AADI: total 3.959.192 cocok dengan jumlah baris', _pend and _pend['total'] == 3959192 and _pend['cocok'] is True)
cek('pendapatan AADI: ekspor 71,1% domestik 28,9%',
    abs(_pend['ringkas']['wilayah']['Ekspor']['persen'] - 71.089) < 0.01 and abs(_pend['ringkas']['wilayah']['Domestik']['persen'] - 28.911) < 0.01)
_k = pc.ringkas_kurs(_pos, _sens, _pern, _pend, satuan=1000.0, laba_bersih=None, pelapor='USD')
cek('ringkas_kurs: angka perusahaan dalam satuan penuh (−4,222 juta / +5,160 juta)',
    _k and _k['manajemen']['melemah'] == -4222000.0 and _k['manajemen']['menguat'] == 5160000.0 and _k['manajemen']['pembanding']['rendah'] == 814000.0)
cek('ringkas_kurs: laporan USD, rupiah melemah 10% -> posisi aset rupiah bernilai lebih kecil (dampak negatif)',
    _k['posisi']['dampak'][1]['dampak'] < 0 and abs(_k['posisi']['dampak'][1]['dampak'] + 4775090.9) < 1)
cek('ringkas_kurs: tanpa sumber apa pun -> None', pc.ringkas_kurs(None, None, None, None) is None)
_ns = {}
_src = open(os.path.join(folder, 'management', 'segmen.py'), encoding='utf-8').read()
exec(_src[_src.index('def _skala_pendapatan'):_src.index('def _laporan_dokumen')], _ns)
_po = _ns['_skala_pendapatan'](_pend, 1000.0)
cek('skala pendapatan: total & ringkasan dikali satuan, persen tetap', _po['total'] == 3959192000 and abs(_po['ringkas']['wilayah']['Ekspor']['persen'] - 71.089) < 0.01)
_tmpd = tempfile.mkdtemp()
_a = os.path.join(_tmpd, 'x.pdf')
open(_a, 'wb').write(b'abc')
cek('nama cadangan berkas terkunci: x (2).pdf; hash isi sama konsisten',
    ui._nama_cadangan(_a).endswith('x (2).pdf') and ui._hash_berkas(_a) == ui._hash_berkas(_a))

# ---- PDF baru: segmen berbagai layout, pendapatan umum, sensitivitas kurs tabel/kalimat, posisi moneter gaya AALI ----
_h = ps.parse_segmen(_fx('aali_segmen_wilayah.txt'))
cek('segmen AALI: 3 wilayah + eliminasi, jumlah cocok konsolidasi 23.714.321',
    [g['nama'] for g in _h['geografi']] == ['Sumatera', 'Kalimantan', 'Sulawesi'] and _h['konsolidasi']['pendapatan'] == 23714321.0
    and _h['cocok'] == {'pendapatan': True} and _h['geografi'][0]['pendapatan'] == 8556525.0)
_h = ps.parse_segmen(_fx('aces_segmen.txt'))
cek('segmen ACES: pakai baris Penjualan Konsolidasi-Bersih periode 2026, bukan 2025',
    [p['nama'] for p in _h['produk']] == ['Produk Perbaikan Rumah', 'Produk Gaya Hidup', 'Produk Permainan']
    and _h['produk'][0]['pendapatan'] == 3855697511378.0 and _h['cocok'] == {'pendapatan': True})
_h = ps.parse_segmen(_fx('ades_segmen.txt'))
cek('segmen ADES: blok 2026 (tanpa tanggal lengkap), 3 segmen', [p['nama'] for p in _h['produk']] == ['Makanan & Minuman', 'Kosmetik', 'Sewa dan Jasa Pemeliharaan']
    and _h['konsolidasi']['pendapatan'] == 3241548.0 and _h['cocok'] == {'pendapatan': True})
_h = ps.parse_segmen(_fx('abmm_segmen.txt'))
cek('segmen ABMM: pelanggan eksternal per segmen, kolom Neto = konsolidasi', len(_h['produk']) == 4 and _h['produk'][0]['pendapatan'] == 137687801.0
    and _h['konsolidasi']['pendapatan'] == 818525199.0 and _h['cocok'] == {'pendapatan': True})
_h = ps.parse_segmen(_fx('aadi_segmen.txt'))
cek('segmen AADI: nama kolom bertingkat utuh & cocok dengan memperhitungkan eliminasi',
    _h['produk'][0]['nama'] == 'Pertambangan dan perdagangan batu bara' and _h['produk'][2]['nama'].startswith('Penyewaan aset') and _h['cocok'] == {'pendapatan': True})
cek('segmen SWAT-gaya: blok pembanding 31 Desember tidak dianggap periode berjalan', ps.parse_segmen(_fx('swat_segmen.txt')) is None)

_p = pc.parse_pendapatan(_fx('aali_pendapatan.txt'))
cek('pendapatan AALI: produk 88/11,9%, pihak ketiga 86,2% berelasi 13,8%, total 23.714.321',
    _p['total'] == 23714321.0 and abs(_p['ringkas']['produk']['Minyak sawit mentah dan turunannya']['persen'] - 88.01) < 0.05
    and abs(_p['ringkas']['pihak']['berelasi']['persen'] - 13.8) < 0.1)
_p = pc.parse_pendapatan(_fx('abmm_pendapatan.txt'))
cek('pendapatan ABMM: kelompok induk tidak menelan baris sejajar (Jasa 16,8%, Pabrikasi 2%, BBM 8,7%)',
    abs(_p['ringkas']['produk']['Jasa']['persen'] - 16.8) < 0.1 and abs(_p['ringkas']['produk']['Pabrikasi']['persen'] - 2.0) < 0.1
    and abs(_p['ringkas']['produk']['Perdagangan bahan bakar']['persen'] - 8.7) < 0.1 and _p['ringkas']['pihak']['berelasi']['nominal'] == 539227758.0)
_p = pc.parse_pendapatan(_fx('adcp_pendapatan.txt'))
cek('pendapatan ADCP: sub jumlah bertingkat digulung, total 120,75 miliar, Hotel 78,3%',
    _p['total'] == 120753166278.0 and abs(_p['ringkas']['produk']['Hotel']['persen'] - 78.3) < 0.1
    and abs(sum(v['persen'] for v in _p['ringkas']['produk'].values()) - 100) < 0.01)

_s = pc.parse_sensitivitas_perusahaan(_fx('aali_moneter_sens.txt'))
cek('sensitivitas AALI: valas menguat/melemah naik/turun Rp424.770 -> dari sisi rupiah: melemah = laba naik',
    _s['persen'] == 10 and _s['melemah'] == {'arah': 'tinggi', 'nilai': 424770.0} and _s['menguat'] == {'arah': 'rendah', 'nilai': 424770.0})
_s = pc.parse_sensitivitas_perusahaan(_fx('ades_sens_kalimat.txt'))
cek('sensitivitas ADES: rupiah melemah/menguat lebih rendah/tinggi Rp26.826 (urutan sesuai teks perusahaan)',
    _s['melemah'] == {'arah': 'rendah', 'nilai': 26826.0} and _s['menguat'] == {'arah': 'tinggi', 'nilai': 26826.0})
_s = pc.parse_sensitivitas_perusahaan(_fx('aces_sens_tabel.txt'))
cek('sensitivitas ACES (tabel Kenaikan/Penurunan 1%)', _s['persen'] == 1 and _s['melemah']['nilai'] == 10822279363.0 and _s['bentuk'] == 'tabel')
_s = pc.parse_sensitivitas_perusahaan(_fx('abda_sens_tabel.txt'))
cek('sensitivitas ABDA (header Increase/Decrease by 5%)', _s['persen'] == 5 and _s['melemah'] == {'arah': 'tinggi', 'nilai': 21590.0})
_s = pc.parse_sensitivitas_perusahaan(_fx('abmm_sens_tabel.txt'))
cek('sensitivitas ABMM (Dolar AS terhadap Rupiah 1%/(1%), USD)', _s['persen'] == 1 and _s['mata_uang'] == 'USD' and _s['melemah']['nilai'] == 135449.0)
_m = pc.parse_posisi_moneter(_fx('aali_moneter_sens.txt'))
cek('posisi moneter AALI: USD ribuan + setara Rp jutaan; neto Rp5,446 triliun; cocok',
    _m['mata_uang_pelapor'] == 'IDR' and abs(_m['total']['neto_eq'] - 5445748e6) < 1 and _m['cocok'] is True and _m['terpapar']['nama'] == 'mata uang asing')

print(f'{n} uji lolos.')
