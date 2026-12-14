"""Pembaca file laporan keuangan resmi IDX (FinancialStatement-<tahun>-<periode>-<KODE>.xlsx, format XBRL).

Modul murni (tanpa Django). Alur: baca sheet "1000000" (informasi umum: kode, periode, mata uang, pembulatan), lalu
sheet posisi keuangan, laba rugi, dan arus kas yang BERISI (judul sheet dikenali dari teks, bukan dari nomor, karena
tiap jenis industri memakai nomor berbeda: 1xxxxxx umum, 4xxxxxx perbankan, 8xxxxxx pembiayaan, dst.).
Baris dicocokkan lewat LABEL INGGRIS di kolom terakhir (stabil antar emiten).

Angka dikembalikan APA ADANYA dalam satuan pelaporan (mis. USD ribuan); `skala` & `mata_uang` menyertainya.
"""
import datetime as dt
import re

BULAN_EN = {m: i for i, m in enumerate(['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august',
                                        'september', 'october', 'november', 'december'], 1)}
PERIODE_TEKS = [('IV', 'Q4'), ('III', 'Q3'), ('II', 'Q2'), ('I', 'Q1')]
POLA_NAMA_FILE = re.compile(r'FinancialStatement-(\d{4})-(I{1,3}|IV|Tahunan)-([A-Za-z0-9]{1,4})', re.I)


class FileTidakDikenal(Exception):
    pass


def _num(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return None if v != v else float(v)
    t = str(v).strip()
    if re.fullmatch(r'-?\d+(\.\d+)?([eE][-+]?\d+)?', t):
        return float(t)
    return None


def _tgl(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    t = str(v or '').strip()
    for f in ('%Y-%m-%d', '%B %d, %Y'):
        try:
            return dt.datetime.strptime(t, f).date()
        except ValueError:
            pass
    return None


def _skala(teks):
    t = (teks or '').lower()
    if 'ribu' in t or 'thousand' in t:
        return 1000
    if 'juta' in t or 'million' in t:
        return 1_000_000
    if 'miliar' in t or 'billion' in t:
        return 1_000_000_000
    return 1


def _normal_kurs(kurs, mata_uang):
    """Kurs ke Rp per 1 unit mata uang. Sebagian emiten mengisinya dalam satuan pembulatan laporan, mis. ADRO 0,017998
    (Rp juta per USD ribu) atau ARII 17,998 (Rp ribu per USD) untuk 17.998; USD/IDR selalu di kisaran ribuan-puluhan ribu,
    jadi geser per kelipatan 1.000 sampai masuk kisaran itu."""
    if not kurs or kurs <= 0:
        return None
    if mata_uang == 'USD':
        for _ in range(4):
            if kurs >= 1000:
                break
            kurs *= 1000
        while kurs > 100_000:
            kurs /= 1000
        return round(kurs, 6) if 1000 <= kurs <= 100_000 else None
    return kurs


def _baca_umum(ws):
    info = {}
    for r in ws.iter_rows(min_row=1, values_only=True):
        teks = [c for c in r if c is not None]
        if len(teks) >= 3 and isinstance(teks[-1], str):
            info[teks[-1].strip().lower()] = teks[1] if len(teks) >= 3 else None
    return info


def _baca_sheet(ws):
    """-> (judul, [(label_en, nilai_sekarang, nilai_sebelumnya)]) dengan urutan baris asli."""
    baris = list(ws.iter_rows(values_only=True))
    if not baris:
        return '', []
    judul = str(baris[0][0] or '')
    kol = None
    for r in baris[:6]:
        for j, c in enumerate(r):
            if isinstance(c, str) and c.startswith('CurrentYear'):
                kol = j
                break
        if kol is not None:
            break
    if kol is None:
        return judul, []
    out = []
    for r in baris[5:]:
        if len(r) <= kol:
            continue
        en = None
        for c in reversed(r):
            if isinstance(c, str) and c.strip() and _num(c) is None:
                en = c.strip()
                break
        if not en:
            continue
        sekarang = _num(r[kol])
        if sekarang is None:
            continue
        sebelum = _num(r[kol + 1]) if len(r) > kol + 1 else None
        out.append((en, sekarang, sebelum))
    return judul, out


def _jenis(judul):
    j = judul.lower()
    # properti & infrastruktur memakai pos laba rugi yang sama dengan industri umum
    if 'general industry' in j or 'property industry' in j or 'infrastructure industry' in j:
        return 'UMUM'
    if 'financial and sharia' in j or 'bank' in j:
        return 'BANK'
    if 'financing' in j:
        return 'PEMBIAYAAN'
    if 'insurance' in j:
        return 'ASURANSI'
    if 'securit' in j:
        return 'EFEK'
    return 'LAIN'


def _ambil(rows, *label, awalan=False):
    """Nilai pertama yang labelnya cocok (persis, tanpa beda huruf besar/kecil; atau diawali bila awalan=True)."""
    for target in label:
        t = target.lower()
        for en, v, _ in rows:
            e = en.lower()
            if e == t or (awalan and e.startswith(t)):
                return v
    return None


def _ambil_isi(rows, *label):
    """Seperti _ambil, tetapi lewati baris bernilai 0 (template IDX memuat semua pos, banyak yang kosong = 0)."""
    for target in label:
        t = target.lower()
        for en, v, _ in rows:
            if en.lower() == t and v:
                return v
    return None


def _jumlah(rows, *label):
    nilai = [_ambil(rows, l) for l in label]
    nilai = [v for v in nilai if v is not None]
    return sum(nilai) if nilai else None


def _kode_klasifikasi(teks):
    """'A12. Coal' -> 'Coal'; 'A. Energy' -> 'Energy'."""
    return re.sub(r'^[A-Z]\d*\.\s*', '', (teks or '').strip())


def _nama_sheet_umum(nama_sheet):
    """Nama sheet 'Informasi umum'. Sebagian file IDX memakai akhiran 'm' pada semua nama sheet (mis. '1000000m', '1210000m')."""
    return next((n for n in nama_sheet if re.fullmatch(r'1000000m?', n)), None)


def baca_file(path_atau_file, nama_file=None):
    """Baca satu file xlsx laporan keuangan IDX -> dict hasil terstruktur. Lempar FileTidakDikenal bila bukan format IDX."""
    import openpyxl
    wb = openpyxl.load_workbook(path_atau_file, read_only=True, data_only=True)
    try:
        nama_umum = _nama_sheet_umum(wb.sheetnames)
        if nama_umum is None:
            raise FileTidakDikenal("Sheet '1000000' (Informasi umum) tidak ada; bukan file XBRL IDX.")
        umum = _baca_umum(wb[nama_umum])
        kode = str(umum.get('entity code') or '').strip().upper()
        akhir = _tgl(umum.get('current period end date'))
        if not kode or not akhir:
            raise FileTidakDikenal("Kode entitas / tanggal akhir periode tidak terbaca.")
        kirim = str(umum.get('period of financial statements submissions') or '')
        periode = None
        m = re.search(r'Kuartal\s+(IV|III|II|I)\b', kirim)
        if m:
            periode = dict(PERIODE_TEKS)[m.group(1)]
        elif re.search(r'tahunan|annual', kirim, re.I):
            periode = 'Q4'
        if periode is None:
            periode = {3: 'Q1', 6: 'Q2', 9: 'Q3', 12: 'Q4'}.get(akhir.month)
        if periode is None:
            raise FileTidakDikenal(f"Periode laporan tidak dikenali ({kirim!r}).")
        mata = str(umum.get('description of presentation currency') or '')
        mata_uang = 'USD' if 'USD' in mata.upper() else ('IDR' if 'IDR' in mata.upper() or 'rupiah' in mata.lower() else mata[-3:] or 'IDR')
        skala = _skala(str(umum.get('level of rounding used in financial statements') or ''))
        # "Conversion rate at reporting date if presentation currency is other than rupiah" (Rp per 1 unit mata uang laporan)
        kurs = None
        if mata_uang != 'IDR':
            kurs = _normal_kurs(next((_num(v) for k, v in umum.items() if k.startswith('conversion rate')), None), mata_uang)

        bs = lr = ak = None
        jenis = None
        for n in wb.sheetnames[2:]:
            if n.endswith('PY') or n in ('hidden', 'Token'):
                continue
            ws = wb[n]
            judul = str(next(ws.iter_rows(min_row=1, max_row=1, values_only=True))[0] or '')
            low = judul.lower()
            if 'statement of financial position' in low and bs is None:
                j, rows = _baca_sheet(ws)
                if rows:
                    bs, jenis = rows, _jenis(j)
            elif 'statement of profit or loss' in low and lr is None:
                j, rows = _baca_sheet(ws)
                if rows:
                    lr = rows
            elif 'statement of cash flows' in low and ak is None:
                j, rows = _baca_sheet(ws)
                if rows:
                    ak = rows
        if bs is None or lr is None:
            raise FileTidakDikenal("Sheet posisi keuangan atau laba rugi yang terisi tidak ditemukan.")
        hasil = _terjemah(jenis, bs, lr, ak or [])
        jenis = hasil.pop('jenis', jenis)
        # Tahun buku: pakai tahun pada nama file IDX bila ada. Emiten dengan tahun buku tidak berakhir Desember
        # (mis. CNTX, April-Maret) melaporkan "2025 Tahunan" dengan tanggal akhir 31-03-2026 -> tetap tahun 2025.
        tahun = akhir.year
        nama = nama_file or (path_atau_file if isinstance(path_atau_file, str) else getattr(path_atau_file, 'name', ''))
        m = POLA_NAMA_FILE.search(str(nama or ''))
        if m and abs(int(m.group(1)) - akhir.year) <= 1:
            tahun = int(m.group(1))
        hasil.update({
            'kode': kode, 'tahun': tahun, 'periode': periode, 'periode_laporan': akhir,
            'mata_uang': mata_uang, 'skala': skala, 'kurs': kurs, 'jenis': jenis,
            'tanggal_rilis': _tgl(umum.get("date of board of directors' statement letter")),
            'diaudit': 'unaudit' not in str(umum.get('type of report on financial statements') or '').lower()
                       and 'audit' in str(umum.get('type of report on financial statements') or '').lower(),
            'profil': {
                'nama': str(umum.get('entity name') or '').strip(),
                'sektor': _kode_klasifikasi(str(umum.get('sector') or '')),
                'subsektor': _kode_klasifikasi(str(umum.get('subsector') or '')),
                'industri': _kode_klasifikasi(str(umum.get('industry') or '')),
                'subindustri': _kode_klasifikasi(str(umum.get('subindustry') or '')),
                'papan': str(umum.get('type of board on which the entity is listed') or ''),
            },
        })
        return hasil
    finally:
        wb.close()


def pos_nonoperasional(lr):
    """Pos non-operasional / sekali jalan pada laba rugi industri umum, hanya yang berada SEBELUM laba sebelum pajak.

    Mengembalikan (untung, beban):
      untung = jumlah BERTANDA dari pos 'Other income', 'Gains (losses) on ...' (selisih kurs, nilai wajar efek, transaksi efek,
               derivatif, dst.), 'Other gains (losses)', dan 'Share of profit (loss) of associates/joint ventures' (ekuitas).
               Kerugian bernilai negatif sehingga menambah laba disesuaikan.
      beban  = 'Other expenses' (IDX melaporkannya sebagai angka positif = beban).
    Laba bersih disesuaikan = laba bersih - untung + beban (pos dianggap sebelum pajak)."""
    akhir = next((i for i, (e, _, _) in enumerate(lr) if e.lower() == 'total profit (loss) before tax'), None)
    if akhir is None:
        akhir = next((i for i, (e, _, _) in enumerate(lr) if e.lower().startswith('total profit (loss)')), len(lr))
    untung = beban = 0.0
    for e, v, _ in lr[:akhir]:
        el = e.lower()
        if el == 'other income' or el.startswith('gains (losses)') or el.startswith('other gains') or el.startswith('share of profit'):
            untung += v
        elif el.startswith('other expenses'):
            beban += v
    return untung, beban


PENDAPATAN_SYARIAH = ('Revenue from fund management as mudharib',)
BEBAN_SYARIAH = ('Third parties share on return of temporary syirkah funds',)

# Laba rugi asuransi. Premi reasuransi/retrosesi DIKURANGKAN apa adanya (bertanda): mayoritas emiten melaporkannya
# positif (= pengurang), sebagian negatif (mis. ASJT) dan angka labanya hanya cocok bila tanda dipertahankan.
_ASR_PREMI = 'revenue from insurance premiums'
_ASR_KURANG = ('reinsurance premiums', 'retrocession premiums')
_ASR_TAMBAH_PREMI = ('decrease (increase) in unearned premiums', 'decrease (increase) in premium income ceded to reinsurancer')
_ASR_PENDAPATAN = ('net investment income', 'investments income', 'commission income', 'insurance commission income',
                   'ujrah received', 'other underwriting income', 'other insurance income', 'other operating income',
                   'other income', 'finance income', 'interest income')
_ASR_OPEX = ('general and administrative expenses', 'selling expenses', 'other operating expenses',
             'interest and finance costs', 'other expenses')


def _laba_rugi_asuransi(lr, pbt):
    """-> (pendapatan, beban underwriting, beban usaha).
    pendapatan = premi bruto - premi reasuransi/retrosesi +/- perubahan premi belum merupakan pendapatan
                 + hasil investasi + pendapatan underwriting/komisi/ujrah lain + keuntungan (kerugian) efek.
    beban usaha = umum & administrasi + pemasaran + beban operasional lain + beban keuangan.
    beban underwriting (klaim neto, komisi, akuisisi, perubahan cadangan) = sisa agar pendapatan - beban = laba usaha;
    dihitung sebagai sisa karena tanda pos klaim/cadangan tidak seragam antar emiten."""
    akhir = next((i for i, (e, _, _) in enumerate(lr) if e.lower() in ('total profit from operation', 'total profit (loss) before tax')),
                 len(lr))
    laba_usaha = lr[akhir][1] if akhir < len(lr) else pbt
    rev = opex = 0.0
    ada_premi = False
    for e, v, _ in lr[:akhir]:
        el = e.lower()
        if el == _ASR_PREMI:
            rev += v
            ada_premi = ada_premi or bool(v)
        elif el in _ASR_KURANG:
            rev -= v
        elif el in _ASR_TAMBAH_PREMI or el in _ASR_PENDAPATAN or el.startswith(('gains (losses)', 'unrealised fair value gains')):
            rev += v
        elif el in _ASR_OPEX:
            opex += v
    if not ada_premi:
        raise FileTidakDikenal("Pendapatan premi (Revenue from insurance premiums) tidak ditemukan pada laba rugi asuransi.")
    cogs = rev - opex - (laba_usaha if laba_usaha is not None else 0.0)
    return rev, cogs, opex


def _terjemah(jenis, bs, lr, ak):
    """Petakan baris berlabel ke field LaporanLabaRugi / Neraca / LaporanArusKas."""
    # ---- neraca
    total_aset = _ambil(bs, 'Total assets')
    total_liab = _ambil(bs, 'Total liabilities')
    ek_induk = _ambil(bs, 'Total equity attributable to equity owners of the parent entity', 'Total equity attributable', awalan=True)
    ek_total = _ambil(bs, 'Total equity')
    if ek_total is None:
        ek_total = ek_induk
    if ek_induk is None:
        ek_induk = ek_total
    if total_aset is None or ek_total is None:
        raise FileTidakDikenal("Total aset / total ekuitas tidak ditemukan pada neraca.")
    if total_liab is None:
        total_liab = total_aset - ek_total
    # utang berbunga: seluruh pos pinjaman pada bagian liabilitas
    berbunga = 0.0
    mulai = next((i for i, (e, _, _) in enumerate(bs) if e.lower() == 'total assets'), 0)
    akhir_liab = next((i for i, (e, _, _) in enumerate(bs) if e.lower() == 'total liabilities'), len(bs))
    if jenis == 'UMUM':
        for e, v, _ in bs[mulai:akhir_liab]:
            el = e.lower()
            if el.startswith('total') or 'trade' in el:
                continue
            if re.search(r'bank loans|bonds payable|other borrowings|finance lease liabilit|sukuk|medium term notes|notes payable|'
                         r'short-term loans|long-term loans|loans from|borrowings', el):
                berbunga += v
    neraca = {
        'kas': _ambil(bs, 'Cash and cash equivalents', 'Cash') or 0.0,
        'piutang_usaha': _jumlah(bs, 'Trade receivables third parties', 'Trade receivables related parties') or 0.0,
        'persediaan': _ambil(bs, 'Current inventories', 'Inventories') or 0.0,
        'aset_lancar': _ambil(bs, 'Total current assets') or 0.0,
        # aset tetap = 'Property, plant, and equipment' (bersih); tidak termasuk hak guna, properti pertambangan, tanaman perkebunan
        'aset_tetap': _ambil(bs, 'Property, plant, and equipment', 'Property, plant and equipment', 'Fixed assets'),
        'goodwill': _ambil(bs, 'Goodwill'),
        'total_aset': total_aset,
        'utang_jangka_pendek': _ambil(bs, 'Total current liabilities') or 0.0,
        'liabilitas_jangka_panjang': _ambil(bs, 'Total non-current liabilities'),
        'utang_berbunga': berbunga, 'total_utang': total_liab,
        'total_ekuitas': ek_total, 'ekuitas_induk': ek_induk,
    }

    # ---- laba rugi
    pbt = _ambil(lr, 'Total profit (loss) before tax')
    laba = _ambil(lr, 'Total profit (loss)')
    laba_induk = _ambil(lr, 'Profit (loss) attributable to parent entity')
    if laba is None:
        laba = laba_induk
    if laba_induk is None:
        laba_induk = laba
    if laba is None:
        raise FileTidakDikenal("Laba (rugi) periode berjalan tidak ditemukan.")
    pajak = _ambil(lr, 'Tax benefit (expenses)')
    beban_bunga = _ambil(lr, 'Interest and finance costs', 'Interest expenses')
    catatan = []
    if jenis == 'BANK' and not (_ambil_isi(lr, 'Interest income') or _ambil_isi(lr, *PENDAPATAN_SYARIAH)) \
            and _ambil_isi(lr, 'Revenue from insurance premiums'):
        jenis = 'ASURANSI'   # mis. BHAT: memakai template keuangan & syariah, isinya laba rugi asuransi
    if jenis == 'UMUM':
        rev = _ambil(lr, 'Sales and revenue', 'Revenue', 'Total revenue', 'Net revenue')
        if rev is None:
            # emiten pra-operasi / belum berpendapatan (mis. tambang yang belum produksi): laba rugi tetap diimpor
            rev = 0.0
            catatan.append('pendapatan tidak dilaporkan, dicatat 0')
        cogs = _ambil(lr, 'Cost of sales and revenue', 'Cost of goods sold') or 0.0
        opex = (_ambil(lr, 'Selling expenses') or 0.0) + (_ambil(lr, 'General and administrative expenses') or 0.0)
    elif jenis == 'BANK':
        # bank konvensional: pendapatan bunga; bank syariah: pendapatan pengelolaan dana sebagai mudharib (dijumlahkan
        # karena bank konvensional dengan unit usaha syariah bisa memuat keduanya)
        bunga = _ambil_isi(lr, 'Interest income') or 0.0
        syariah = sum(_ambil_isi(lr, l) or 0.0 for l in PENDAPATAN_SYARIAH)
        rev = bunga + syariah
        if not rev:
            raise FileTidakDikenal("Pendapatan bunga / pendapatan pengelolaan dana (mudharib) tidak ditemukan pada laba rugi bank.")
        # bagi hasil untuk pemilik dana syirkah temporer dilaporkan negatif -> beban
        cogs = abs(_ambil_isi(lr, 'Interest expenses') or 0.0) + sum(abs(_ambil_isi(lr, l) or 0.0) for l in BEBAN_SYARIAH)
        laba_usaha = _ambil(lr, 'Total profit from operation')
        opex = rev - cogs - (laba_usaha if laba_usaha is not None else (pbt if pbt is not None else laba))
    elif jenis == 'ASURANSI':
        rev, cogs, opex = _laba_rugi_asuransi(lr, pbt if pbt is not None else laba)
    else:   # pembiayaan, dll: jumlahkan pendapatan sebelum baris beban pertama
        idx_beban = next((i for i, (e, _, _) in enumerate(lr) if e.lower() in
                          ('interest and finance costs', 'interest expenses', 'provision for impairment losses')), None)
        if idx_beban is None:
            raise FileTidakDikenal(f"Struktur laba rugi jenis {jenis} belum dikenali.")
        rev = sum(v for e, v, _ in lr[:idx_beban] if not e.lower().startswith('total'))
        cogs = beban_bunga or 0.0
        opex = rev - cogs - (pbt if pbt is not None else laba)
    nonop = pos_nonoperasional(lr) if jenis == 'UMUM' else (0.0, 0.0)
    laba_rugi = {
        'penjualan': rev, 'cogs': cogs, 'beban_operasional': opex,
        'beban_keuangan': abs(beban_bunga or 0.0) if jenis == 'UMUM' else 0.0,
        'penghasilan_lainnya': nonop[0] if jenis == 'UMUM' else 0.0,
        'beban_lainnya': nonop[1] if jenis == 'UMUM' else 0.0,
        'laba_sebelum_pajak': pbt, 'beban_pajak': -pajak if pajak is not None else 0.0,
        'laba_bersih': laba, 'laba_bersih_induk': laba_induk,
    }
    eps = _ambil(lr, 'Basic earnings (loss) per share from continuing operations', 'Basic earnings (loss) per share')

    # ---- arus kas
    def kas(kata):
        for e, v, _ in ak:
            el = e.lower()
            if el.startswith('total net cash flows') and kata in el and 'increase' not in el:
                return v
        return None

    def kas_jumlah(awalan, wajib=(), tolak=()):
        total, ada = 0.0, False
        for e, v, _ in ak:
            el = e.lower()
            if v is None or not el.startswith(awalan):
                continue
            if wajib and not any(k in el for k in wajib):
                continue
            if any(k in el for k in tolak):
                continue
            total += abs(v)
            ada = True
        return total if ada else None

    # capex = pembayaran perolehan aset berwujud/tak berwujud/tanaman/properti investasi (bukan investasi keuangan/anak usaha)
    capex = kas_jumlah('payments for acquisition of',
                       wajib=('property, plant', 'plantation', 'investment property', 'intangible', 'fixed asset', 'mining', 'oil and gas', 'biological'),
                       tolak=('financial', 'subsidiar', 'associate', 'joint', 'business'))
    dividen = kas_jumlah('dividends paid')
    arus = {'arus_kas_operasi': kas('operating'), 'arus_kas_investasi': kas('investing'),
            'arus_kas_pendanaan': kas('financing'), 'capex': capex, 'dividen_dibayar': dividen}
    return {'neraca': neraca, 'laba_rugi': laba_rugi, 'arus_kas': arus, 'eps': eps, 'jenis': jenis, 'catatan': catatan}


def kode_dari_nama_file(nama):
    m = POLA_NAMA_FILE.search(nama or '')
    return m.group(3).upper() if m else None
