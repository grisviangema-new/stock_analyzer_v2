"""Baca file 'Ringkasan Saham-YYYYMMDD.xlsx' (IDX > Data Pasar > Ringkasan Saham, semua kolom). Tanpa Django: mudah diuji."""
import os
import re
from datetime import date
from decimal import Decimal, InvalidOperation

BULAN = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'mei': 5, 'may': 5, 'jun': 6, 'jul': 7, 'agu': 8, 'agt': 8, 'aug': 8,
         'sep': 9, 'okt': 10, 'oct': 10, 'nov': 11, 'des': 12, 'dec': 12}

# judul kolom (huruf kecil) -> (nama field model, tipe)
KOLOM = {
    'remarks': ('remarks', 'teks'), 'sebelumnya': ('harga_sebelumnya', 'des'), 'open price': ('harga_buka', 'des'),
    'tanggal perdagangan terakhir': ('tanggal_perdagangan_terakhir', 'tgl'), 'first trade': ('first_trade', 'des'),
    'tertinggi': ('harga_tertinggi', 'des'), 'terendah': ('harga_terendah', 'des'), 'penutupan': ('harga_penutupan', 'des'),
    'selisih': ('selisih', 'des'), 'volume': ('volume', 'int'), 'nilai': ('nilai', 'int'), 'frekuensi': ('frekuensi', 'int'),
    'index individual': ('index_individual', 'des'), 'offer': ('offer', 'des'), 'offer volume': ('offer_volume', 'int'),
    'bid': ('bid', 'des'), 'bid volume': ('bid_volume', 'int'), 'listed shares': ('saham_tercatat', 'int'),
    'tradeble shares': ('saham_tradable', 'int'), 'tradable shares': ('saham_tradable', 'int'),
    'weight for index': ('weight_for_index', 'int'), 'foreign sell': ('foreign_sell', 'int'), 'foreign buy': ('foreign_buy', 'int'),
    'non regular volume': ('non_regular_volume', 'int'), 'non regular value': ('non_regular_value', 'int'),
    'non regular frequency': ('non_regular_frekuensi', 'int'),
}


def angka(x):
    """'1,234.5' / 12 / 3.5 / '-' / None -> Decimal atau None. Pemisah ribuan = koma, desimal = titik (format IDX)."""
    if x is None or isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return Decimal(str(x))
    t = str(x).strip().replace(',', '').replace(' ', '')
    if t in ('', '-', '--'):
        return None
    try:
        return Decimal(t)
    except InvalidOperation:
        return None


def bulat(x):
    d = angka(x)
    return None if d is None else int(d.to_integral_value())


def tanggal_teks(x):
    """'13 Nov 2026' / datetime / '2026-11-13' -> date atau None."""
    if x is None:
        return None
    if hasattr(x, 'date') and callable(x.date):
        return x.date()
    if isinstance(x, date):
        return x
    t = str(x).strip()
    m = re.match(r'^(\d{1,2})[ \-/]([A-Za-z]{3,})[a-z]*[ \-/](\d{4})$', t)
    if m and m.group(2)[:3].lower() in BULAN:
        return date(int(m.group(3)), BULAN[m.group(2)[:3].lower()], int(m.group(1)))
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})', t)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def tanggal_dari_nama(nama):
    m = re.search(r'(\d{4})[-_]?(\d{2})[-_]?(\d{2})', os.path.basename(nama))
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def baca_ringkasan(path, tanggal=None):
    """Mengembalikan {'tanggal': date|None, 'baris': [{'kode':..., <field model>...}], 'peringatan': [...]}."""
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        rows = iter(list(wb.worksheets[0].iter_rows(values_only=True)))
    finally:
        wb.close()          # lepas kunci berkas (Windows menolak mengganti berkas yang masih terbuka)
    peringatan = []
    judul = None
    for r in rows:
        low = [str(c).strip().lower() if c is not None else '' for c in r]
        if 'kode saham' in low:
            judul = low
            break
    if judul is None:
        raise ValueError("Kolom 'Kode Saham' tidak ditemukan; apakah ini file Ringkasan Saham IDX?")
    idx_kode = judul.index('kode saham')
    peta = {i: KOLOM[h] for i, h in enumerate(judul) if h in KOLOM}
    hilang = sorted({v[0] for v in KOLOM.values()} - {v[0] for v in peta.values()})
    if hilang:
        peringatan.append("Kolom tidak ada di file: " + ', '.join(hilang))
    baris, terakhir_tgl = [], []
    for r in rows:
        kode = (str(r[idx_kode]).strip().upper() if idx_kode < len(r) and r[idx_kode] is not None else '')
        if not kode:
            continue
        b = {'kode': kode}
        for i, (nama, tipe) in peta.items():
            v = r[i] if i < len(r) else None
            b[nama] = (str(v).strip() if v not in (None, '') else '') if tipe == 'teks' else \
                tanggal_teks(v) if tipe == 'tgl' else bulat(v) if tipe == 'int' else angka(v)
        if b.get('tanggal_perdagangan_terakhir'):
            terakhir_tgl.append(b['tanggal_perdagangan_terakhir'])
        baris.append(b)
    tgl = tanggal or tanggal_dari_nama(path) or (max(terakhir_tgl) if terakhir_tgl else None)
    if tgl is None:
        peringatan.append("Tanggal data tidak terbaca dari nama file; pakai --tanggal YYYY-MM-DD.")
    return {'tanggal': tgl, 'baris': baris, 'peringatan': peringatan}
