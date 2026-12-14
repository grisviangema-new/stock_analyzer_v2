"""Uji rumus: mengekstrak method/property ASLI dari models.py & services.py (via AST) lalu menjalankannya
pada objek tiruan tanpa Django. Tidak menguji database/ORM, hanya logika hitung."""
import ast
import sys
from decimal import Decimal as D
from types import SimpleNamespace as NS

D_DIR = sys.argv[1]
src_models = open(f'{D_DIR}/models.py').read()
src_services = open(f'{D_DIR}/services.py').read()
tm, ts = ast.parse(src_models), ast.parse(src_services)


class _Dummy(Exception):
    pass


NS_GLOBAL = {'Decimal': D, '_pct': None, '_anual': None, 'ObjectDoesNotExist': _Dummy, 'ValidationError': _Dummy}
# fungsi util asli
for n in tm.body:
    if isinstance(n, ast.FunctionDef) and n.name in ('_pct', '_anual'):
        exec(compile(ast.Module([n], []), 'm', 'exec'), NS_GLOBAL)


def kelas_tiruan(nama, tambahan_dari=()):
    """Bangun class Python biasa berisi seluruh method class `nama` (dan base abstrak yang disebut)."""
    fungsi = []
    for cn in (*tambahan_dari, nama):
        for c in tm.body:
            if isinstance(c, ast.ClassDef) and c.name == cn:
                fungsi += [b for b in c.body if isinstance(b, ast.FunctionDef)]
    mod = ast.Module([ast.ClassDef(nama, [], [], fungsi, [])], [])
    ast.fix_missing_locations(mod)
    ns = dict(NS_GLOBAL)
    exec(compile(mod, nama, 'exec'), ns)
    return ns[nama]


def objek(cls, **v):
    o = cls.__new__(cls)
    o.__dict__.update(v)
    return o


GAGAL, LULUS = [], 0


def cek(nama, nilai, harapan, toleransi=D('0.01')):
    global LULUS
    ok = (nilai is None and harapan is None) or (
        nilai is not None and harapan is not None and abs(D(nilai) - D(harapan)) <= toleransi)
    if ok:
        LULUS += 1
    else:
        GAGAL.append(f"{nama}: dapat {nilai}, harapan {harapan}")


# ------------------------------------------------------------ PERBANKAN
Bank = kelas_tiruan('LaporanPerbankan', ('LaporanSpesifikBase',))
b = objek(Bank, pendapatan_bunga=D(1000), beban_bunga=D(400), pendapatan_non_bunga=D(200),
          beban_operasional_lainnya=D(400), beban_ckpn=D(50), kredit_diberikan=D(5000),
          kredit_bermasalah=D(150), cadangan_kerugian_kredit=D(300), dana_pihak_ketiga=D(6000),
          giro=D(1000), tabungan=D(1500), npl_gross_dilaporkan_persen=D('2.5'),
          laporan_keuangan=NS(jumlah_bulan=6))
cek("bank NII", b.pendapatan_bunga_bersih_hitung, 600)
cek("bank pendapatan operasional", b.total_pendapatan_operasional, 800)
cek("bank laba pra-provisi", b.laba_pra_provisi, 400)
cek("bank NPL gross (dari nominal)", b.npl_gross_persen, 3)
cek("bank coverage", b.coverage_persen, 200)
cek("bank LDR", b.ldr_persen, '83.33')
cek("bank CASA", b.casa_persen, '41.67')
cek("bank cost to income", b.cost_to_income_persen, 50)
cek("bank cost of credit (anualisasi 6 bln)", b.cost_of_credit_persen, 2)
cek("bank fee based", b.fee_based_income_persen, 25)
cek("bank kredit bersih", b.kredit_bersih, 4700)
b2 = objek(Bank, **{**b.__dict__, 'kredit_bermasalah': None})
cek("bank NPL gross fallback ke angka dilaporkan", b2.npl_gross_persen, '2.5')
cek("bank coverage tanpa NPL nominal -> None", b2.coverage_persen, None)
b3 = objek(Bank, **{**b.__dict__, 'giro': None})
cek("bank CASA tanpa giro -> None", b3.casa_persen, None)
b4 = objek(Bank, **{**b.__dict__, 'dana_pihak_ketiga': D(0)})
cek("bank LDR DPK nol -> None (tanpa ZeroDivision)", b4.ldr_persen, None)
data = b.__class__.data_ringkasan  # ada
b.laba_sebelum_pajak, b.laba_bersih, b.laba_bersih_induk = D(300), D(240), None
b.total_aset, b.total_liabilitas, b.total_ekuitas, b.ekuitas_induk, b.jumlah_lembar_saham = D(9000), D(8000), D(1000), None, D(10**9)
r = b.data_ringkasan()
cek("bank ringkasan.pendapatan_total", r['pendapatan_total'], 800)
cek("bank ringkasan.laba_induk fallback ke laba_bersih", r['laba_bersih_induk'], 240)
cek("bank ringkasan.ekuitas fallback ke total", r['total_ekuitas_induk'], 1000)

# ------------------------------------------------------------ ASURANSI
Asu = kelas_tiruan('LaporanAsuransi', ('LaporanSpesifikBase',))
a = objek(Asu, premi_bruto=D(1000), premi_neto=D(800), hasil_investasi=D(60), beban_klaim_neto=D(480),
          beban_akuisisi=D(80), beban_usaha=D(120), total_investasi=D(2000), laporan_keuangan=NS(jumlah_bulan=6))
cek("asuransi loss ratio", a.loss_ratio_persen, 60)
cek("asuransi expense ratio", a.expense_ratio_persen, 25)
cek("asuransi combined ratio", a.combined_ratio_persen, 85)
cek("asuransi retensi", a.retensi_premi_persen, 80)
cek("asuransi yield investasi (anualisasi)", a.yield_investasi_persen, 6)
a0 = objek(Asu, **{**a.__dict__, 'premi_neto': D(0)})
cek("asuransi premi neto 0 -> combined None", a0.combined_ratio_persen, None)
a.laba_sebelum_pajak = a.laba_bersih = D(100)
a.laba_bersih_induk = None
a.total_aset = a.total_liabilitas = a.total_ekuitas = D(1)
a.ekuitas_induk = None
a.jumlah_lembar_saham = D(1)
cek("asuransi ringkasan.pendapatan_total = premi neto + hasil investasi", a.data_ringkasan()['pendapatan_total'], 860)

# ------------------------------------------------------------ PEMBIAYAAN
Pem = kelas_tiruan('LaporanPembiayaan', ('LaporanSpesifikBase',))
p = objek(Pem, pendapatan_pembiayaan=D(1000), beban_bunga=D(300), beban_provisi=D(100), beban_operasional=D(250),
          piutang_pembiayaan=D(5000), piutang_bermasalah=D(200), cadangan_kerugian=D(150), pinjaman_diterima=D(3000),
          total_ekuitas=D(1000), ekuitas_induk=None, npf_dilaporkan_persen=D('3.9'),
          laporan_keuangan=NS(jumlah_bulan=12))
cek("pembiayaan NPF", p.npf_persen, 4)
cek("pembiayaan coverage", p.coverage_persen, 75)
cek("pembiayaan DER", p.der, 3)
cek("pembiayaan NIM", p.nim_persen, 14)
cek("pembiayaan cost of credit", p.cost_of_credit_persen, 2)
cek("pembiayaan opex ratio", p.opex_ratio_persen, 25)
p0 = objek(Pem, **{**p.__dict__, 'total_ekuitas': D(0)})
cek("pembiayaan DER ekuitas 0 -> None", p0.der, None)
p6 = objek(Pem, **{**p.__dict__, 'laporan_keuangan': NS(jumlah_bulan=6)})
cek("pembiayaan NIM 6 bln dianualisasi x2 (700x2/5000)", p6.nim_persen, 28)

# ------------------------------------------------------------ RINGKASAN GENERIK
Rk = kelas_tiruan('RingkasanKeuangan')
rk = objek(Rk, pendapatan_total=D(1000), laba_bersih=D(120), laba_bersih_induk=D(100), total_aset=D(5000),
           total_liabilitas=D(4000), total_ekuitas_induk=D(1000), jumlah_lembar_saham=D(20 * 10**9),
           laporan_keuangan=NS(jumlah_bulan=6, skala=10**9, neraca=NS(total_ekuitas=None)))
cek("ringkasan net margin", rk.net_margin_persen, 10)
cek("ringkasan ROE tahunan", rk.roe_tahunan_persen, 20)
cek("ringkasan ROA tahunan (laba induk, sama dengan tab Keuangan)", rk.roa_tahunan_persen, 4)
cek("ringkasan DER total", rk.der_total, 4)
cek("ringkasan EPS tahunan (Rp/lembar)", rk.eps_tahunan, 10)
cek("ringkasan BVPS (Rp/lembar)", rk.bvps, 50)
cek("pertumbuhan +20%", Rk.pertumbuhan(D(120), D(100)), 20)
cek("pertumbuhan basis 0 -> None", Rk.pertumbuhan(D(120), D(0)), None)
cek("pertumbuhan basis negatif -> None", Rk.pertumbuhan(D(120), D(-50)), None)
cek("pertumbuhan penurunan -50%", Rk.pertumbuhan(D(50), D(100)), -50)
rk0 = objek(Rk, **{**rk.__dict__, 'jumlah_lembar_saham': None})
cek("EPS tanpa jumlah saham -> None", rk0.eps_tahunan, None)

# ------------------------------------------------------------ STANDAR (laba rugi & neraca)
for c in tm.body:
    if isinstance(c, ast.ClassDef) and c.name == 'LaporanLabaRugi':
        nama_prop = [f.name for f in c.body if isinstance(f, ast.FunctionDef)]
Lr = kelas_tiruan('LaporanLabaRugi')
lr = objek(Lr, penjualan=D(1000), cogs=D(600), beban_operasional=D(200), penyusutan_amortisasi=D(50),
           laba_bersih=D(120), laba_bersih_induk=D(100),
           laba_usaha=D(200))   # GeneratedField tiruan: nilai dari database
cek("laba rugi gross margin", lr.gross_margin, 40)
cek("laba rugi operating margin", lr.operating_margin, 20)
cek("laba rugi net margin", lr.net_margin, 12)
cek("laba rugi EBITDA = EBIT + D&A", lr.ebitda, 250)
cek("laba bersih untuk EPS = laba induk", lr.laba_bersih_untuk_eps, 100)
lr2 = objek(Lr, **{**lr.__dict__, 'penyusutan_amortisasi': None})
cek("EBITDA tanpa D&A -> None", lr2.ebitda, None)
lr3 = objek(Lr, **{**lr.__dict__, 'laba_bersih_induk': None})
cek("laba untuk EPS fallback ke laba bersih", lr3.laba_bersih_untuk_eps, 120)
lr4 = objek(Lr, **{**lr.__dict__, 'penjualan': D(0)})
cek("margin penjualan 0 -> None", lr4.gross_margin, None)

Nr = kelas_tiruan('Neraca')
n = objek(Nr, aset_lancar=D(500), utang_jangka_pendek=D(250), utang_berbunga=D(800), kas=D(300),
          total_ekuitas=D(1000), ekuitas_induk=D(900), jumlah_lembar_saham=D(10 * 10**9),
          laporan_keuangan=NS(skala=10**9, jumlah_bulan=12))
cek("neraca current ratio", n.current_ratio, 2)
cek("neraca DER (utang berbunga / ekuitas)", n.der, '0.8')
cek("neraca utang bersih", n.utang_bersih, 500)
cek("neraca BVPS (ekuitas induk)", n.bvps, 90)

# ------------------------------------------------------------ SERVICES: peringkat
fn = {f.name: f for f in ts.body if isinstance(f, ast.FunctionDef)}
ns_s = {}
for nm in ('_nilai_metrik', '_peringkat'):
    exec(compile(ast.Module([fn[nm]], []), 's', 'exec'), ns_s)
baris = [
    {'emiten': 'AAAA', 'umum': {'roe_tahunan_persen': 12.0}, 'pasar': {'per': 10.0}, 'spesifik': {'npl_gross_persen': 3.0}, 'kpi': {'SSSG': {'nilai': 5.0}}},
    {'emiten': 'BBBB', 'umum': {'roe_tahunan_persen': 20.0}, 'pasar': {'per': 8.0}, 'spesifik': {'npl_gross_persen': 1.5}, 'kpi': {'SSSG': {'nilai': -2.0}}},
    {'emiten': 'CCCC', 'umum': {'roe_tahunan_persen': None}, 'pasar': {'per': None}, 'spesifik': {'npl_gross_persen': 2.0}, 'kpi': {}},
]
pr = ns_s['_peringkat'](baris, {'roe_tahunan_persen': 'desc', 'per': 'asc', 'npl_gross_persen': 'asc', 'kpi:SSSG': 'desc', 'tidak_ada': 'desc'})
cek("peringkat ROE desc (None dikeluarkan)", pr['roe_tahunan_persen'] == ['BBBB', 'AAAA'], True)
cek("peringkat PER asc", pr['per'] == ['BBBB', 'AAAA'], True)
cek("peringkat NPL asc (3 emiten)", pr['npl_gross_persen'] == ['BBBB', 'CCCC', 'AAAA'], True)
cek("peringkat KPI SSSG desc", pr['kpi:SSSG'] == ['AAAA', 'BBBB'], True)
cek("metrik tak ada -> tidak diperingkat", 'tidak_ada' not in pr, True)
sat = ns_s['_peringkat']([baris[0]], {'roe_tahunan_persen': 'desc'})
cek("satu emiten -> tanpa peringkat", sat == {}, True)

print(f"LULUS: {LULUS} | GAGAL: {len(GAGAL)}")
for g in GAGAL:
    print("  GAGAL ->", g)