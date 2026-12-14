"""Pembaca & penerjemah workbook "Cheat Sheet" (sheet Database, Perbankan, Reference) menjadi data siap simpan.

Modul murni (tanpa Django) agar bisa diuji: lihat stock_app/management/alat_cek/uji_cheatsheet.py.

Aturan penting yang ditemukan dari workbook:
  * Satuan angka keuangan = Rp MILIAR  -> LaporanKeuangan.skala = 1_000_000_000.
  * Kolom tahun terakhir pada blok laba rugi bertanda "ANLZ" = DIANUALISASI. Untuk memperoleh angka semester
    asli, nilai itu dikali (bulan/12). Neraca & arus kas tidak diannualisasi (nilai mentah periode).
  * "JUMLAH SAHAM BEREDAR" dalam JUTA lembar -> dikali 1_000_000 menjadi lembar asli.
  * Rasio pada sheet Perbankan berbentuk pecahan (0,1639 = 16,39%).
"""
import datetime as dt
import re
from decimal import Decimal

SKALA = 1_000_000_000
POLA_KODE = re.compile(r'^[A-Z0-9]{4}$')

# kunci -> awalan judul blok pada baris judul sheet Database (huruf besar)
BLOK_DATABASE = [
    ('harga', 'HARGA SAHAM'), ('mcap', 'MARKET CAP'), ('revenue', 'REVENUE'), ('gross', 'GROSS PROFIT ('),
    ('ebitda', 'EBITDA'), ('operating', 'OPERATING PROFIT ('), ('net', 'NET PROFIT ('), ('cash', 'CASH ('),
    ('piutang', 'PIUTANG'), ('inventory', 'INVENTORY'), ('aset_lancar', 'ASSET LANCAR'),
    ('aset_tidak_lancar', 'ASSET TIDAK LANCAR'), ('aset', 'ASSET ('), ('liab_pendek', 'LIABILITIES JANGKA PENDEK'),
    ('liab_panjang', 'LIABILITIES JANGKA PANJANG'), ('liabilitas', 'LIABILITIES ('),
    ('debt', 'INTEREST-BEARING DEBT'), ('bunga', 'INTEREST EXPENSE'), ('ekuitas', 'EKUITAS'),
    ('cfo', 'OPERATING CASH FLOW'), ('cfi', 'INVESTING CASH FLOW'), ('cff', 'FINANCING CASH FLOW'),
    ('saham', 'JUMLAH SAHAM BEREDAR'), ('dps', 'DIVIDENDS PER SHARE'),
    ('dividen_total', 'DIVIDENDS AMOUNT'), ('payout', 'DIVIDEND PAYOUT RATIO'),
]
BLOK_PERBANKAN = [
    ('car', 'CAPITAL ADEQUACY'), ('nim', 'NET INTEREST MARGIN'), ('npl_gross', 'NON PERFORMING LOAN GROSS'),
    ('npl_net', 'NON PERFORMING LOAN NET'), ('ldr', 'LOAN TO DEPOSIT'),
    ('casa', 'CURRENT ACCOUNT SAVING ACCOUNT'), ('bopo', 'BEBAN OPERATIONAL'),
]
ALIRAN = ('revenue', 'gross', 'ebitda', 'operating', 'net', 'bunga')    # butuh anualisasi bila bertanda ANLZ

# Kode sektor IDX -> nama sektor IDX-IC berbahasa Indonesia (sama dengan yang dipakai profil IDX/sync_profiles),
# supaya satu sektor tidak muncul tiga kali (kode, Inggris, Indonesia) di pilihan sektor.
SEKTOR_IDX = {
    'IDXENERGY': 'Energi', 'IDXBASIC': 'Barang Baku', 'IDXINDUST': 'Perindustrian',
    'IDXNONCYC': 'Barang Konsumen Primer', 'IDXCYCLIC': 'Barang Konsumen Non-Primer', 'IDXHEALTH': 'Kesehatan',
    'IDXFINANCE': 'Keuangan', 'IDXPROPERT': 'Properti & Real Estat', 'IDXTECHNO': 'Teknologi',
    'IDXINFRA': 'Infrastruktur', 'IDXTRANS': 'Transportasi & Logistik',
}
# Nama sektor berbahasa Inggris (impor Cheat Sheet versi lama) -> nama Indonesia. Dipakai rapikan_klasifikasi.
SEKTOR_INGGRIS = {
    'Energy': 'Energi', 'Basic Materials': 'Barang Baku', 'Industrials': 'Perindustrian',
    'Consumer Non-Cyclicals': 'Barang Konsumen Primer', 'Consumer Cyclicals': 'Barang Konsumen Non-Primer',
    'Healthcare': 'Kesehatan', 'Financials': 'Keuangan', 'Properties & Real Estate': 'Properti & Real Estat',
    'Technology': 'Teknologi', 'Infrastructures': 'Infrastruktur', 'Transportation & Logistic': 'Transportasi & Logistik',
}
NAMA_BULAN = {'januari': 1, 'februari': 2, 'maret': 3, 'april': 4, 'mei': 5, 'juni': 6, 'juli': 7, 'agustus': 8,
              'september': 9, 'oktober': 10, 'november': 11, 'desember': 12}
BULAN_ID = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'mei': 5, 'jun': 6, 'jul': 7, 'agu': 8, 'agt': 8,
            'sep': 9, 'okt': 10, 'nov': 11, 'des': 12}


def angka(v):
    """Ubah sel Excel menjadi float; None untuk kosong/galat/teks."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return None if v != v else float(v)
    if isinstance(v, Decimal):
        return float(v)
    s = str(v).replace('\xa0', ' ').strip().replace(' ', '')
    if not s or s.startswith('#') or s in ('-', '--', 'n/a', 'N/A', 'NA'):
        return None
    try:
        return float(s)
    except ValueError:
        try:      # format Indonesia: 1.234,56
            return float(s.replace('.', '').replace(',', '.'))
        except ValueError:
            return None


def _teks(v):
    return re.sub(r'\s+', ' ', str(v).replace('\xa0', ' ')).strip() if v is not None else ''


def tanggal_dari_nama(nama, default=None):
    """'... (Update 23 Okt 2026).xlsx' -> date(2026,10,23)."""
    m = re.search(r'(\d{1,2})\s+([A-Za-z]{3})[A-Za-z]*\s+(20\d\d)', nama or '')
    if m and m.group(2).lower() in BULAN_ID:
        try:
            return dt.date(int(m.group(3)), BULAN_ID[m.group(2).lower()], int(m.group(1)))
        except ValueError:
            pass
    return default


def akhir_periode(tahun, periode):
    return {'Q1': dt.date(tahun, 3, 31), 'Q2': dt.date(tahun, 6, 30),
            'Q3': dt.date(tahun, 9, 30), 'Q4': dt.date(tahun, 12, 31)}[periode]


# ------------------------------------------------------------------ pembacaan sheet

def _cari_header(baris, kandidat=40):
    for i, r in enumerate(baris[:kandidat]):
        if r and _teks(r[0]).lower() == 'stock code':
            return i
    return None


def _peta_blok(judul_row, tahun_row, daftar):
    """Kembalikan {kunci: {'kolom': {tahun: indeks}, 'anlz': tahun|None}} dari baris judul & baris tahun."""
    awal = []
    for j, c in enumerate(judul_row):
        t = _teks(c).upper()
        if not t:
            continue
        for kunci, awalan in daftar:
            if t.startswith(awalan) and kunci not in [a[0] for a in awal]:
                awal.append((kunci, j))
                break
    awal.sort(key=lambda x: x[1])
    hasil = {}
    for n, (kunci, j) in enumerate(awal):
        batas = awal[n + 1][1] if n + 1 < len(awal) else len(tahun_row)
        kolom, anlz = {}, None
        for k in range(j, min(batas, len(tahun_row))):
            h = _teks(tahun_row[k])
            m = re.match(r'^(20\d\d)', h)
            if not m:
                continue
            th = int(m.group(1))
            if th in kolom:
                continue
            kolom[th] = k
            if 'ANLZ' in h.upper():
                anlz = th
        hasil[kunci] = {'kolom': kolom, 'anlz': anlz}
    return hasil


def baca_database(ws):
    """Sheet Database -> {kode: {nama, sektor, subsektor, seri:{kunci:{tahun:nilai}}, anlz:{kunci:tahun}}}."""
    baris = list(ws.iter_rows(values_only=True))
    h = _cari_header(baris)
    if h is None:
        raise ValueError("Sheet Database: baris 'Stock Code' tidak ditemukan.")
    peta = _peta_blok(baris[h], baris[h + 1], BLOK_DATABASE)
    # kolom sektor & subsektor
    kol = {_teks(c).lower(): j for j, c in enumerate(baris[h]) if c is not None}
    j_sektor, j_sub = kol.get('sektor', 18), kol.get('sub sektor', 19)
    hasil = {}
    for r in baris[h + 2:]:
        if not r or r[0] is None:
            continue
        kode = _teks(r[0]).upper()
        if not POLA_KODE.match(kode):
            continue
        seri, anlz = {}, {}
        for kunci, info in peta.items():
            d = {}
            for th, k in info['kolom'].items():
                if k < len(r):
                    v = angka(r[k])
                    if v is not None:
                        d[th] = v
            seri[kunci] = d
            if info['anlz']:
                anlz[kunci] = info['anlz']
        hasil[kode] = {
            'kode': kode, 'nama': _teks(r[1]) if len(r) > 1 else '',
            'sektor': _teks(r[j_sektor]) if len(r) > j_sektor else '',
            'subsektor': _teks(r[j_sub]) if len(r) > j_sub else '',
            'seri': seri, 'anlz': anlz,
        }
    return hasil


def baca_perbankan(ws):
    """Sheet Perbankan -> {kode: {nama, seri:{kunci:{tahun:pecahan}}}}."""
    baris = list(ws.iter_rows(values_only=True))
    h = _cari_header(baris)
    if h is None:
        return {}
    peta = _peta_blok(baris[h], baris[h + 1], BLOK_PERBANKAN)
    hasil = {}
    for r in baris[h + 2:]:
        if not r or r[0] is None:
            continue
        kode = _teks(r[0]).upper()
        if not POLA_KODE.match(kode):
            continue
        seri = {}
        for kunci, info in peta.items():
            d = {}
            for th, k in info['kolom'].items():
                if k < len(r):
                    v = angka(r[k])
                    if v is not None:
                        d[th] = v
            seri[kunci] = d
        hasil[kode] = {'kode': kode, 'nama': _teks(r[1]) if len(r) > 1 else '', 'seri': seri}
    return hasil


def baca_reference(ws):
    """Sheet Reference -> {kode: {nama, close, saham_tercatat}} (lembar asli)."""
    hasil = {}
    for r in ws.iter_rows(values_only=True):
        if not r or r[0] is None:
            continue
        kode = _teks(r[0]).upper()
        if not POLA_KODE.match(kode):
            continue
        hasil[kode] = {'nama': _teks(r[1]) if len(r) > 1 else '',
                       'close': angka(r[2]) if len(r) > 2 else None,
                       'saham_tercatat': angka(r[3]) if len(r) > 3 else None}
    return hasil


# ------------------------------------------------------------------ data makro bulanan (sheet Reference)

# (awalan judul blok, kode indikator, pengali). Pecahan -> persen untuk BI Rate & inflasi.
BLOK_MAKRO = [
    ('BI RATE', 'BI_RATE', 100.0), ('INFLATION RATE', 'ID_CPI_YOY', 100.0), ('UANG BEREDAR', 'ID_M2', 1.0),
    ('CADANGAN DEVISA', 'ID_CADEV', 1.0), ('UTANG LN', 'ID_UTANG_LN', 1.0),
]


def angka_makro(v):
    """Sel makro -> float. Menangani '4497,6 triliun', '5218.5 triliun', '1.59%' (->0.0159)."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return None if v != v else float(v)
    if v is None:
        return None
    t = str(v).replace('\xa0', ' ').strip().lower()
    pct = t.endswith('%')
    t = re.sub(r'[^0-9,.\-]', '', t)
    if not t or t in ('-', '.', ','):
        return None
    if ',' in t and '.' in t:
        t = t.replace('.', '').replace(',', '.')
    else:
        t = t.replace(',', '.')
    try:
        x = float(t)
    except ValueError:
        return None
    return x / 100 if pct else x


def _akhir_bulan(th, bl):
    return (dt.date(th + (bl == 12), bl % 12 + 1, 1) - dt.timedelta(days=1))


def baca_makro(ws):
    """Sheet Reference -> {kode_indikator: [(tanggal_akhir_bulan, nilai)]} (bulanan, urut tanggal)."""
    baris = list(ws.iter_rows(min_row=1, max_row=40, values_only=True))
    if len(baris) < 15:
        return {}
    judul = baris[0]
    hasil = {}

    def tahun_kolom(mulai, langkah=1):
        out, j = {}, mulai
        while j < len(judul):
            m = re.match(r'^(20\d\d)$', _teks(judul[j]))
            if not m:
                break
            out[int(m.group(1))] = j
            j += langkah
        return out

    def baris_bulan(kol_label):
        """{bulan: indeks baris} untuk baris yang kolom labelnya nama bulan."""
        out = {}
        for i, r in enumerate(baris[1:], 1):
            if len(r) > kol_label:
                b = NAMA_BULAN.get(_teks(r[kol_label]).lower())
                if b and b not in out:
                    out[b] = i
        return out

    for j, c in enumerate(judul):
        t = _teks(c).upper()
        if not t:
            continue
        for awalan, kode, kali in BLOK_MAKRO:
            if t.startswith(awalan):
                tahun, bulan = tahun_kolom(j + 1), baris_bulan(j)
                seri = []
                for th, k in tahun.items():
                    for bl, i in bulan.items():
                        v = angka_makro(baris[i][k]) if len(baris[i]) > k else None
                        if v is not None:
                            seri.append((_akhir_bulan(th, bl), round(v * kali, 6)))
                hasil[kode] = sorted(seri)
        if t.startswith('NERACA PERDAGANGAN'):
            tahun, bulan = tahun_kolom(j + 1, 3), baris_bulan(j)
            for kode, off in (('ID_EKSPOR', 0), ('ID_IMPOR', 1), ('ID_NERACA_DAGANG', 2)):
                seri = []
                for th, k in tahun.items():
                    for bl, i in bulan.items():
                        v = angka_makro(baris[i][k + off]) if len(baris[i]) > k + off else None
                        if v is not None:
                            seri.append((_akhir_bulan(th, bl), round(v, 6)))
                hasil[kode] = sorted(seri)
    # sel surplus di workbook berupa rumus yang sering ter-cache 0; hitung sendiri = ekspor - impor
    if 'ID_EKSPOR' in hasil and 'ID_IMPOR' in hasil:
        imp = dict(hasil['ID_IMPOR'])
        hasil['ID_NERACA_DAGANG'] = [(d, round(v - imp[d], 6)) for d, v in hasil['ID_EKSPOR'] if d in imp]
    return hasil


def baca_workbook(sumber):
    """sumber: path atau file-like. Mengembalikan dict database/perbankan/reference."""
    import openpyxl
    wb = openpyxl.load_workbook(sumber, read_only=True, data_only=True)
    try:
        return {
            'database': baca_database(wb['Database']),
            'perbankan': baca_perbankan(wb['Perbankan']) if 'Perbankan' in wb.sheetnames else {},
            'reference': baca_reference(wb['Reference']) if 'Reference' in wb.sheetnames else {},
            'makro': baca_makro(wb['Reference']) if 'Reference' in wb.sheetnames else {},
        }
    finally:
        wb.close()


# ------------------------------------------------------------------ penerjemahan ke record laporan

def _ambil(rec, kunci, tahun, bulan):
    """Nilai blok pada tahun; aliran yang bertanda ANLZ diubah ke angka periode (x bulan/12)."""
    v = rec['seri'].get(kunci, {}).get(tahun)
    if v is None:
        return None
    if kunci in ALIRAN and rec['anlz'].get(kunci) == tahun:
        return v * bulan / 12.0
    return v


def bangun_laporan(rec, periode_terkini='Q2', abaikan_tahun=()):
    """Daftar record laporan (satu per tahun) dari satu emiten sheet Database.

    Tahun yang kolomnya bertanda ANLZ dianggap laporan interim (`periode_terkini`), tahun lain Q4 (setahun).
    Laporan dilewati bila pendapatan, laba bersih, total aset, atau ekuitas kosong.
    """
    bulan_int = {'Q1': 3, 'Q2': 6, 'Q3': 9, 'Q4': 12}[periode_terkini]
    tahun_anlz = {t for t in rec['anlz'].values()}
    semua = set()
    for d in rec['seri'].values():
        semua |= set(d)
    harga = rec['seri'].get('harga', {})
    hasil, lompat = [], []
    for th in sorted(semua):
        if th in abaikan_tahun:
            continue
        interim = th in tahun_anlz
        periode = periode_terkini if interim else 'Q4'
        bulan = bulan_int if interim else 12
        g = lambda k: _ambil(rec, k, th, bulan)   # noqa: E731
        rev, net, aset, ekuitas = g('revenue'), g('net'), g('aset'), g('ekuitas')
        if rev is None or net is None or aset is None or ekuitas is None:
            lompat.append(th)
            continue
        gp, op, ebitda = g('gross'), g('operating'), g('ebitda')
        if gp is not None and op is not None:
            cogs, opex = rev - gp, gp - op
        elif op is not None:
            cogs, opex = 0.0, rev - op
        elif gp is not None:
            cogs, opex = rev - gp, 0.0
        else:
            cogs, opex = 0.0, 0.0
        da = ebitda - op if (ebitda is not None and op is not None and ebitda >= op) else None
        liab = g('liabilitas')
        if liab is None:
            liab = aset - ekuitas
        saham = rec['seri'].get('saham', {}).get(th)
        saham = saham * 1_000_000 if saham else None
        if not saham:
            mc, px = rec['seri'].get('mcap', {}).get(th), harga.get(th)
            if mc and px:
                saham = mc * SKALA / px
        hasil.append({
            'tahun': th, 'periode': periode, 'bulan': bulan, 'periode_laporan': akhir_periode(th, periode),
            'laba_rugi': {
                'penjualan': rev, 'cogs': cogs, 'beban_operasional': opex, 'penyusutan_amortisasi': da,
                'beban_keuangan': abs(g('bunga') or 0.0), 'laba_bersih': net, 'laba_bersih_induk': net,
            },
            'neraca': {
                'kas': g('cash') or 0.0, 'piutang_usaha': g('piutang') or 0.0, 'persediaan': g('inventory') or 0.0,
                'aset_lancar': g('aset_lancar') or 0.0, 'total_aset': aset,
                'utang_jangka_pendek': g('liab_pendek') or 0.0, 'liabilitas_jangka_panjang': g('liab_panjang'),
                'utang_berbunga': g('debt') or 0.0, 'total_utang': liab,
                'total_ekuitas': ekuitas, 'ekuitas_induk': ekuitas, 'jumlah_lembar_saham': saham,
            },
            'arus_kas': {
                'arus_kas_operasi': g('cfo'), 'arus_kas_investasi': g('cfi'), 'arus_kas_pendanaan': g('cff'),
            },
        })
    # saham kosong -> pakai angka terdekat dari tahun lain
    ada = [(r['tahun'], r['neraca']['jumlah_lembar_saham']) for r in hasil if r['neraca']['jumlah_lembar_saham']]
    for r in hasil:
        if not r['neraca']['jumlah_lembar_saham']:
            if not ada:
                r['neraca']['jumlah_lembar_saham'] = 0.0
            else:
                r['neraca']['jumlah_lembar_saham'] = min(ada, key=lambda x: abs(x[0] - r['tahun']))[1]
    return hasil, lompat


def bangun_dividen(rec, tahun_terakhir_penuh):
    """[(tahun_fiskal, dps, total_rupiah_penuh|None, payout_persen|None)] untuk DPS > 0."""
    out = []
    for th, dps in sorted(rec['seri'].get('dps', {}).items()):
        if th > tahun_terakhir_penuh or dps <= 0:
            continue
        total = rec['seri'].get('dividen_total', {}).get(th)
        payout = rec['seri'].get('payout', {}).get(th)
        out.append((th, dps,
                    total * SKALA if total and total > 0 else None,
                    round(payout * 100, 2) if payout is not None and 0 <= payout <= 10 else None))
    return out


def bangun_kpi_bank(rec_bank, periode_terkini='Q2', tahun_terkini=None):
    """[(kode_kpi, tanggal, nilai_persen)] dari sheet Perbankan. Tahun terkini diberi tanggal akhir periode interim."""
    out = []
    for kunci, d in rec_bank['seri'].items():
        for th, v in sorted(d.items()):
            if abs(v) > 20:      # >2000%: kemungkinan salah ketik di workbook
                continue
            tgl = akhir_periode(th, periode_terkini if th == tahun_terkini else 'Q4')
            out.append((kunci.upper(), tgl, round(v * 100, 4)))
    return out


def bangun_harga(rec, tanggal_terkini, tahun_terkini):
    """[(tanggal, close)]: penutupan akhir tahun (31 Des) untuk tahun lalu, tanggal_terkini untuk tahun berjalan."""
    out = []
    for th, px in sorted(rec['seri'].get('harga', {}).items()):
        if px is None or px <= 0:
            continue
        out.append((tanggal_terkini if th == tahun_terkini else dt.date(th, 12, 31), px))
    return out
