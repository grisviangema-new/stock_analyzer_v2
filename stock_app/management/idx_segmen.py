"""Pembaca catatan segmen dari file laporan keuangan IDX (xlsx XBRL) untuk tabel Breakdown.

Modul murni (tanpa Django). Sheet dikenali dari JUDUL (baris 1), bukan nomor, karena nomor berbeda tiap jenis industri.
Hanya blok tahun berjalan (kolom sebelum penanda "PriorYear...") yang dibaca. Angka dalam satuan laporan (skala laporan).

Yang dihasilkan (list dict: item, kategori, nama, nominal, kode_mu, negara, notes):
- Pendapatan menurut tipe pendapatan (produk/jasa)         -> PENJUALAN / PRODUK
- Pendapatan domestik vs ekspor                            -> PENJUALAN / GEOGRAFI
- Pelanggan dengan pendapatan > 10%                        -> PENJUALAN / PELANGGAN
- Utang bank (jangka panjang + pendek) per mata uang       -> LIABILITAS / MATA_UANG
- Piutang usaha per mata uang  (PROKSI mata uang pendapatan) -> ASET / MATA_UANG, nama "Piutang usaha XXX"
- Utang usaha per mata uang    (PROKSI mata uang biaya)      -> LIABILITAS / MATA_UANG, nama "Utang usaha XXX"
"""
import re

try:
    from . import idx_laporan as _I
except ImportError:      # dijalankan sebagai skrip uji tanpa paket
    import idx_laporan as _I

MARK = 'Impor IDX'
POLA_MU = re.compile(r'^[A-Z]{3}$')


def _jenis_sheet(judul):
    t = (judul or '').lower()
    if 'revenue by type' in t:
        return 'tipe'
    if 'revenue by source' in t:
        return 'sumber'
    if 'revenue with value more than' in t:
        return 'pelanggan'
    if 'trade receivables, by currency' in t:
        return 'piutang'
    if 'trade payable, by currency' in t or 'trade payables, by currency' in t:
        return 'utang_usaha'
    if 'bank loans (breakdown)' in t and 'interest' not in t and 'liquidity' not in t:
        return 'utang_bank'
    return None


def _blok_ini(rows):
    """Baris -> tiap baris dipotong ke kolom blok tahun berjalan (sebelum penanda tahun lalu)."""
    batas = None
    for r in rows[:6]:
        for j, c in enumerate(r):
            if isinstance(c, str) and c.startswith('Prior') and j > 0:
                batas = j if batas is None else min(batas, j)
        if batas is not None:
            break
    if batas is None:
        lebar = max((len(r) for r in rows), default=0)
        batas = max(1, lebar // 2) if lebar > 8 else lebar
    return [list(r[:batas]) for r in rows]


def _teks(v):
    if v is None or isinstance(v, (int, float)) or _I._num(v) is not None:
        return None
    t = str(v).strip()
    return t or None


def _tambah(out, item, kategori, nama, nominal, notes, kode_mu=None, negara=None):
    if nominal is None:
        return
    out.append({'item': item, 'kategori': kategori, 'nama': nama[:200], 'nominal': float(nominal),
                'kode_mu': kode_mu, 'negara': negara, 'notes': f'{MARK}: {notes}'})


def _per_mata_uang(rows, kolom_nilai):
    peta = {}
    for r in rows:
        if len(r) <= max(1, kolom_nilai):
            continue
        kode = _teks(r[1])
        v = _I._num(r[kolom_nilai])
        if v is None or kode is None:
            continue
        if POLA_MU.match(kode):
            peta[kode] = peta.get(kode, 0.0) + v
        elif kode.lower() in ('mata uang lainnya', 'other currency'):
            peta['LAINNYA'] = peta.get('LAINNYA', 0.0) + v
    return {k: v for k, v in peta.items() if v}


def baca_segmen(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    hasil = {}
    try:
        for ws in wb.worksheets:
            nama = ws.title
            if nama in ('Context', 'InlineXBRL', 'hidden', 'Token') or nama.startswith('1000000'):
                continue
            rows = [list(r) for r in ws.iter_rows(values_only=True)]
            if not rows:
                continue
            jenis = _jenis_sheet(str(rows[0][0] if rows[0] else ''))
            if jenis:
                hasil.setdefault(jenis, []).append(_blok_ini(rows))
    finally:
        wb.close()          # lepas kunci berkas (Windows menolak mengganti berkas yang masih terbuka)
    return urai(hasil)


def urai(per_jenis):
    """`per_jenis`: {jenis: [daftar_baris_blok_ini, ...]} -> list baris Breakdown."""
    out = []

    # --- tipe pendapatan (produk/jasa)
    bernama, lainnya = [], []
    for rows in per_jenis.get('tipe', []):
        for r in rows[6:]:
            if len(r) < 3:
                continue
            lab, nama, v = _teks(r[0]) or '', _teks(r[1]), _I._num(r[2])
            if v is None:
                continue
            if nama:
                bernama.append((nama, v))
            elif 'lainnya' in lab.lower():
                lainnya.append((lab, v))
    if bernama:
        for nama, v in bernama + lainnya:
            _tambah(out, 'PENJUALAN', 'PRODUK', nama, v, 'catatan pendapatan menurut tipe')

    # --- domestik vs ekspor
    dom = exp = None
    for rows in per_jenis.get('sumber', []):
        for r in rows[6:]:
            if len(r) < 3:
                continue
            lab, v = (_teks(r[0]) or '').lower(), _I._num(r[2])
            if v is None or re.search(r'\d', lab) or 'lainnya' in lab:
                continue
            if 'domestik' in lab:
                dom = v
            elif 'ekspor' in lab:
                exp = v
    if dom:
        _tambah(out, 'PENJUALAN', 'GEOGRAFI', 'Domestik', dom, 'pendapatan domestik', negara='Indonesia')
    if exp:
        _tambah(out, 'PENJUALAN', 'GEOGRAFI', 'Ekspor', exp, 'pendapatan ekspor')

    # --- pelanggan > 10%
    for rows in per_jenis.get('pelanggan', []):
        for r in rows[6:]:
            if len(r) < 3:
                continue
            nama, v = _teks(r[1]), _I._num(r[2])
            if nama and v:
                _tambah(out, 'PENJUALAN', 'PELANGGAN', nama, v, 'pelanggan dengan pendapatan > 10%')

    # --- utang bank per mata uang (gabungan jangka panjang + pendek), kolom nilai = jumlah kotor (kolom 3)
    bank = {}
    for rows in per_jenis.get('utang_bank', []):
        for k, v in _per_mata_uang(rows[6:], 3).items():
            bank[k] = bank.get(k, 0.0) + v
    for k, v in bank.items():
        _tambah(out, 'LIABILITAS', 'MATA_UANG', k, v, 'utang bank jangka panjang + pendek', kode_mu=None if k == 'LAINNYA' else k)

    # --- proksi: piutang & utang usaha per mata uang
    for jenis, item, awalan, ket in (
            ('piutang', 'ASET', 'Piutang usaha', 'piutang usaha per mata uang (proksi pangsa mata uang pendapatan)'),
            ('utang_usaha', 'LIABILITAS', 'Utang usaha', 'utang usaha per mata uang (proksi pangsa mata uang biaya)')):
        total = {}
        for rows in per_jenis.get(jenis, []):
            for k, v in _per_mata_uang(rows[6:], 2).items():
                total[k] = total.get(k, 0.0) + v
        for k, v in total.items():
            _tambah(out, item, 'MATA_UANG', f'{awalan} {k}', v, ket, kode_mu=None if k == 'LAINNYA' else k)
    return out
