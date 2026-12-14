"""Pembaca catatan PDF tambahan untuk analisis kurs & pendapatan (modul murni, tanpa Django).

- parse_posisi_moneter: tabel "Aset dan liabilitas moneter neto dalam mata uang asing" berkolom banyak (satu kolom per mata uang,
  kolom ekuivalen mata uang pelapor, sebagian kolom bersatuan ribuan). Kolom dikenali dari POSISI (bukan dari jumlah angka), jadi
  sel yang kosong tidak menggeser kolom.
- parse_sensitivitas_perusahaan: kalimat sensitivitas kurs yang diungkap manajemen ("jika Rupiah melemah/menguat 10% ... laba
  setelah pajak akan lebih rendah AS$4.222 atau lebih tinggi AS$5.160").
- parse_pernyataan_kurs: pernyataan kualitatif (lindung nilai alami, mata uang dominan pendapatan/biaya).
- parse_pendapatan: rincian "Pendapatan usaha" (pihak ketiga/berelasi x jenis usaha x Domestik/Ekspor).

Semua fungsi mengembalikan None bila format tidak dikenali (tidak menebak).
"""
import re

try:
    from .pdf_segmen import nilai, rapikan, sel_baris
except ImportError:          # dipakai sebagai modul biasa saat uji
    from pdf_segmen import nilai, rapikan, sel_baris

# ---------------------------------------------------------------- utilitas
_SIMBOL_MU = [
    (r'(?<![A-Za-z])S\$|\bSGD\b|\bSG\$', 'SGD'), (r'(?<![A-Za-z])A\$(?!\w)|\bAUD\b|\bAU\$', 'AUD'),
    (r'€|\bEUR\b|\bEURO\b', 'EUR'), (r'JP¥|\bJPY\b|\bJP\s?Y\b|¥', 'JPY'), (r'\bCNY\b|\bRMB\b|\bCN¥', 'CNY'),
    (r'(?<![A-Za-z])(?:US|AS)\$|\bUSD\b|\bUS\s+Dollars?\b|\bDolar\s+AS\b', 'USD'), (r'\bHK\$|\bHKD\b', 'HKD'),
    (r'\bRM\b|\bMYR\b', 'MYR'), (r'£|\bGBP\b', 'GBP'), (r'\bTHB\b', 'THB'), (r'\bKRW\b', 'KRW'), (r'\bCHF\b', 'CHF'),
    (r'\bNZ\$|\bNZD\b', 'NZD'), (r'\bCAD\b|\bC\$', 'CAD'), (r'\bPHP\b', 'PHP'), (r'\bINR\b', 'INR'),
    (r'(?<![A-Za-z])Rp(?![a-z])|\bIDR\b|\bRupiah\b', 'IDR'),
]


def _kode_di(baris):
    """[(posisi, kode)] semua simbol mata uang di satu baris."""
    out = []
    for pola, kode in _SIMBOL_MU:
        for m in re.finditer(pola, baris):
            out.append((m.start(), kode))
    return sorted(out)


def _angka_sel(cs):
    """Sel numerik (termasuk '-' = 0): [(awal, akhir, nilai)]."""
    return [(c[0], c[1], c[3]) for c in cs if c[3] is not None]


def _label_kiri(cs):
    """Label baris = sel teks pertama bila berada SEBELUM angka pertama; selain itu ''."""
    if not cs:
        return ''
    if cs[0][3] is not None:
        return ''
    return cs[0][2].strip()


def _skala_dari_teks(t):
    t = t.lower()
    if re.search(r'miliar|billion', t):
        return 1e9
    if re.search(r'jutaan|million', t):
        return 1e6
    if re.search(r'ribuan|thousand', t):
        return 1e3
    return 1.0


def pisah_kolom(teks):
    """(kiri, kanan) untuk teks dua kolom (Indonesia | Inggris) sebagai dua string; (teks, '') bila tak jelas dua kolom."""
    baris = teks.splitlines()
    awal = []
    for b in baris:
        m = re.match(r'^(\s*\S.*?\S)\s{3,}(\S.*)$', b)
        if m and len(m.group(1)) >= 12:
            awal.append(m.start(2))
    if len(awal) < 5:
        return teks, ''
    kol = max(set(awal), key=awal.count)
    if awal.count(kol) < 0.5 * len(awal):
        return teks, ''
    kiri, kanan = [], []
    for b in baris:
        kiri.append(b[:kol].rstrip())
        kanan.append(b[kol:].strip() if len(b) > kol else '')
    return '\n'.join(kiri), '\n'.join(kanan)


# ---------------------------------------------------------------- posisi moneter (banyak kolom)
_RE_ASET = re.compile(r'^aset\s+moneter\b|^monetary\s+assets\b', re.I)
_RE_LIAB = re.compile(r'^liabilitas\s+moneter\s*$|^monetary\s+liabilities\b', re.I)
_RE_NETO = re.compile(r'(moneter\s+neto|net\s+monetary|aset\s+moneter\s+bersih|liabilitas\s+moneter\s+bersih)', re.I)
_RE_EKUIV = re.compile(r'ekuivalen|ekivalen|equivalent', re.I)
_RE_TOTAL = re.compile(r'^(total|jumlah)\b', re.I)
_RE_TGL = re.compile(r'\b\d{1,2}\s+(?:Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember|'
                     r'January|February|March|May|June|July|August|October|December)\s+\d{4}|'
                     r'(?:Desember|December)\s*/\s*(?:Desember|December)\s+\d{4}', re.I)


def _pelapor_moneter(teks):
    t = teks
    if re.search(r'(?i)selain\s+dolar\s+(?:as|amerika)|other\s+than\s+(?:the\s+)?(?:US|United\s+States)\s+dollars?|ekuivalen\s+(?:AS|US)\$|'
                 r'equivalent\s+in\s+(?:thousands?\s+of\s+|millions?\s+of\s+)?(?:US\$|USD|US\s+dollars?)|setara\s+(?:ribuan\s+|jutaan\s+)?dolar\s+as', t):
        return 'USD'
    if re.search(r'(?i)selain\s+rupiah|other\s+than\s+(?:the\s+)?rupiah|ekuivalen\s+rp|equivalent\s+(?:in\s+)?rp|setara\s+rupiah', t):
        return 'IDR'
    return None


def _blok_data(baris):
    """Baris-baris blok periode pertama yang berisi baris angka (blok = dipisah baris tanggal)."""
    mulai = [i for i, b in enumerate(baris) if _RE_TGL.search(b)]
    if not mulai:
        return baris, None
    # gabung baris tanggal berurutan jadi satu awal blok
    awal = [mulai[0]] + [m for p, m in zip(mulai, mulai[1:]) if m - p > 6]
    for j, a in enumerate(awal):
        akhir = awal[j + 1] if j + 1 < len(awal) else len(baris)
        blok = baris[a:akhir]
        if sum(1 for b in blok if len(_angka_sel(sel_baris(b))) >= 3) >= 3:
            m = _RE_TGL.search('\n'.join(baris[a:a + 3]))
            return blok, (m.group().strip() if m else None)
    return baris, None


def _parse_posisi_kolom(teks):
    """Hasil (kompatibel dengan PdfMataUangParsed) atau None:
    {'format':'kolom','mata_uang_pelapor','periode','skala_ekuivalen','mata_uang':[{kode,satuan,aset_asli,liab_asli,neto_asli,
     neto_eq,aset_eq,liab_eq,kurs_implisit}],'total':{aset_eq,liab_eq,neto_eq},'terpapar','cocok','peringatan'}.
    Jumlah asli = nilai penuh dalam mata uang itu (kolom Rp'000 sudah dikali 1000); *_eq dalam satuan penuh mata uang pelapor."""
    if not teks:
        return None
    baris = [rapikan(b) for b in teks.splitlines()]
    blok, periode = _blok_data(baris)
    # --- baris data
    seksi, jml_total = None, 0
    baris_data = []          # (jenis, label, angka[(awal,akhir,nilai)])
    awal_data = None
    for i, b in enumerate(blok):
        cs = sel_baris(b)
        label = _label_kiri(cs)
        ang = _angka_sel(cs)
        if not ang:
            if _RE_ASET.match(label):
                seksi = 'ASET'
                awal_data = awal_data if awal_data is not None else i
            elif _RE_LIAB.match(label):
                seksi = 'LIAB'
            continue
        if _RE_NETO.search(label) and not _RE_EKUIV.search(label):
            baris_data.append(('NETO', label, ang))
        elif _RE_ASET.match(label) or _RE_LIAB.match(label):
            continue
        elif _RE_EKUIV.search(label):
            baris_data.append(('EKUIV', label, ang))
        elif _RE_TOTAL.match(label):
            jml_total += 1
            baris_data.append(('TOTAL_ASET' if jml_total == 1 else 'TOTAL_LIAB', label, ang))
        elif seksi:
            baris_data.append((seksi, label, ang))
    jangkar = next((b for b in baris_data if b[0] == 'TOTAL_ASET'), None) or next((b for b in baris_data if b[0] == 'NETO'), None)
    if jangkar is None or len(jangkar[2]) < 3:
        return None
    tepi = [a[1] for a in jangkar[2]]            # tepi kanan tiap kolom (kolom terakhir = ekuivalen total)
    n = len(tepi) - 1
    # --- header: urutan mata uang dari kiri ke kanan
    sebelum = blok[:awal_data] if awal_data is not None else blok[:6]
    teks_header = '\n'.join(sebelum)
    pos = []
    for b in sebelum:
        for x, k in _kode_di(b):
            pos.append((x, k))
    urut = []
    for _, k in sorted(pos):
        if k not in urut:
            urut.append(k)
    pelapor = _pelapor_moneter(teks)
    if pelapor in urut and len(urut) > n:
        urut = [k for k in urut if k != pelapor]
    if len(urut) != n:
        return None
    # satuan per kolom (Rp'000 dst.)
    satuan = {k: 1.0 for k in urut}
    for b in sebelum:
        for m in re.finditer(r"(?<![A-Za-z])Rp\W{0,2}000", b):
            satuan['IDR'] = 1000.0 if 'IDR' in satuan else 1.0
    skala_eq = _skala_dari_teks(teks_header)          # 'Jumlah setara ribuan Dolar AS' / 'Equivalent in thousands of US Dollars'
    # --- isi sel per kolom menurut posisi
    peringatan = []

    def tempatkan(ang):
        kol = [None] * (n + 1)
        for a, e, v in ang:
            j = min(range(n + 1), key=lambda q: abs(tepi[q] - e))
            if abs(tepi[j] - e) > 7 or kol[j] is not None:
                return None
            kol[j] = v
        return kol

    jml = {'ASET': [0.0] * (n + 1), 'LIAB': [0.0] * (n + 1)}
    tot = {}
    for jenis, label, ang in baris_data:
        kol = tempatkan(ang)
        if kol is None:
            peringatan.append(f'Baris "{label[:40]}" tidak sejajar dengan kolom; dilewati.')
            continue
        if jenis in ('ASET', 'LIAB'):
            for j in range(n + 1):
                jml[jenis][j] += kol[j] or 0.0
        else:
            tot[jenis] = kol
    ta, tl, tn, te = tot.get('TOTAL_ASET'), tot.get('TOTAL_LIAB'), tot.get('NETO'), tot.get('EKUIV')
    if ta is None and tn is None:
        return None
    mu = []
    for j, k in enumerate(urut):
        u = satuan[k]
        a_asli = (ta[j] if ta else jml['ASET'][j])
        l_asli = (tl[j] if tl else jml['LIAB'][j])
        n_asli = tn[j] if tn else (a_asli or 0.0) + (l_asli or 0.0)
        eq = te[j] if te else None
        kurs = None
        if eq not in (None, 0.0) and n_asli:
            kurs = eq * skala_eq / (n_asli * u)          # mata uang pelapor per 1 unit mata uang ini
        a_eq = a_asli * u * kurs if (kurs is not None and a_asli is not None) else None
        l_eq = l_asli * u * kurs if (kurs is not None and l_asli is not None) else None
        mu.append({'kode': k, 'satuan': u, 'aset_asli': (a_asli or 0.0) * u if a_asli is not None else None,
                   'liab_asli': abs(l_asli) * u if l_asli is not None else None, 'neto_asli': n_asli * u,
                   'neto_eq': eq * skala_eq if eq is not None else None,
                   'aset_eq': a_eq, 'liab_eq': abs(l_eq) if l_eq is not None else None, 'kurs_implisit': kurs})
    tot_aset = ta[n] * skala_eq if ta else None
    tot_liab = abs(tl[n]) * skala_eq if tl else None
    tot_neto = (tn[n] * skala_eq) if tn else ((tot_aset or 0.0) - (tot_liab or 0.0))
    # cek silang: jumlah ekuivalen per mata uang = kolom total (kolom ekuivalen)
    cocok = None
    if te is not None and tn is not None:
        s = sum(x or 0.0 for x in te[:n])
        cocok = abs(s - tn[n]) <= max(2.0, abs(tn[n]) * 0.01)
    h = {'format': 'kolom_eq', 'mata_uang_pelapor': pelapor, 'periode': periode, 'skala_ekuivalen': skala_eq, 'mata_uang': mu,
         'total': {'aset_eq': tot_aset, 'liab_eq': tot_liab, 'neto_eq': tot_neto}, 'cocok': cocok, 'peringatan': peringatan}
    h['terpapar'] = _terpapar_moneter(h)
    return h


# ---------------------------------------------------------------- posisi moneter gaya 'USD ribuan + setara Rupiah jutaan'
_SATUAN_KATA = {'ribuan': 1e3, 'thousands': 1e3, 'jutaan': 1e6, 'millions': 1e6, 'miliar': 1e9, 'billions': 1e9}


def _pisah_kurung_c(b):
    return re.sub(r'\)[ ](?=\()', ')  ', b)


def _parse_posisi_ringkas(teks):
    """Tabel: kolom per mata uang (Dolar AS, mata uang asing lainnya) untuk dua periode + kolom 'Setara Rupiah' dua periode, dengan baris
    aset moneter, liabilitas moneter dan 'Jumlah aset moneter bersih'. Enam angka per baris: [USD, lain, USD lalu, lain lalu, Rp, Rp lalu].
    Hasil sebentuk parse_posisi_moneter (nilai Rp dalam satuan penuh) atau None."""
    if not teks or not re.search(r'(?i)setara\s+rupiah|rupiah\s+equivalent|ekuivalen\s+rupiah', teks):
        return None
    baris = [_pisah_kurung_c(rapikan(b)) for b in teks.splitlines()]
    satuan = [_SATUAN_KATA[m.lower()] for m in re.findall(r'(?i)dalam\s+(ribuan|jutaan|miliar)', teks)]
    if not satuan:
        return None
    u_asing, u_eq = satuan[0], satuan[-1]
    baris_data = []                    # (label, [6 angka])
    sisa = ''
    for b in baris:
        cs = sel_baris(b)
        ang = [c[3] for c in cs if c[3] is not None]
        lab = ' '.join(c[2] for c in cs[:next((i for i, c in enumerate(cs) if c[3] is not None), len(cs))] if c[3] is None).strip()
        if len(ang) == 6:
            baris_data.append((lab or '', ang))
            sisa = ''
        elif not ang:
            sisa = cs[0][2] if cs else ''
    # indeks: aset total = baris tanpa label pertama setelah baris berlabel; neto = label 'moneter bersih'
    idx_neto = next((i for i, (l, _) in enumerate(baris_data) if re.search(r'(?i)moneter\s+bersih|net\s+monetary', l)), None)
    if idx_neto is None:
        return None
    idx_total = next((i for i, (l, _) in enumerate(baris_data) if not l and i > 0), None)
    if idx_total is None or idx_total >= idx_neto:
        return None
    total_aset, neto = baris_data[idx_total][1], baris_data[idx_neto][1]
    liab = baris_data[idx_total + 1:idx_neto]
    def kol(a, j):
        return a[j]
    liab_usd = sum(abs(a[0]) for _, a in liab)
    liab_lain = sum(abs(a[1]) for _, a in liab)
    liab_eq = sum(abs(a[4]) for _, a in liab) * u_eq
    mu = [
        {'kode': 'USD', 'satuan': u_asing, 'aset_asli': total_aset[0] * u_asing, 'liab_asli': liab_usd * u_asing, 'neto_asli': neto[0] * u_asing,
         'neto_eq': None, 'aset_eq': None, 'liab_eq': None, 'kurs_implisit': None},
        {'kode': 'Lainnya (setara USD)', 'satuan': u_asing, 'aset_asli': total_aset[1] * u_asing, 'liab_asli': liab_lain * u_asing,
         'neto_asli': neto[1] * u_asing, 'neto_eq': None, 'aset_eq': None, 'liab_eq': None, 'kurs_implisit': None},
    ]
    aset_eq, neto_eq = total_aset[4] * u_eq, neto[4] * u_eq
    cocok = abs(aset_eq - liab_eq - neto_eq) <= max(2 * u_eq, abs(neto_eq) * 0.005)
    m = _RE_TGL.search(teks)
    tgl = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', '\n'.join(baris))
    periode = m.group().strip() if m else (f'{tgl.group(1)}/{tgl.group(2)}/{tgl.group(3)}' if tgl else None)
    h = {'format': 'kolom_eq', 'mata_uang_pelapor': 'IDR', 'periode': periode, 'skala_ekuivalen': u_eq, 'mata_uang': mu,
         'total': {'aset_eq': aset_eq, 'liab_eq': liab_eq, 'neto_eq': neto_eq}, 'cocok': cocok,
         'peringatan': ['Kolom per mata uang hanya dalam jumlah asli; ekuivalen rupiah hanya tersedia untuk total semua mata uang asing.'],
         'terpapar': {'nama': 'mata uang asing', 'aset_eq': aset_eq, 'liab_eq': liab_eq, 'neto_eq': neto_eq}}
    return h


def parse_posisi_moneter(teks):
    """Posisi moneter valas dari catatan PDF: tabel kolom per mata uang (gaya AADI) atau tabel 'USD + setara Rupiah' (gaya AALI)."""
    for fungsi in (_parse_posisi_kolom, _parse_posisi_ringkas):
        try:
            h = fungsi(teks)
        except Exception:
            h = None
        if h:
            return h
    return None


def _terpapar_moneter(h):
    """Posisi neto yang peka terhadap RUPIAH dalam mata uang pelapor. Pelapor USD: kolom IDR; pelapor IDR: semua selain IDR."""
    p = h['mata_uang_pelapor']
    if p == 'USD':
        r = next((m for m in h['mata_uang'] if m['kode'] == 'IDR'), None)
        if r is None or r['neto_eq'] is None:
            return None
        return {'nama': 'rupiah (IDR)', 'aset_eq': r['aset_eq'] or 0.0, 'liab_eq': r['liab_eq'] or 0.0, 'neto_eq': r['neto_eq']}
    if p == 'IDR':
        lain = [m for m in h['mata_uang'] if m['kode'] != 'IDR' and m['neto_eq'] is not None]
        if not lain:
            return None
        return {'nama': 'mata uang asing', 'aset_eq': sum(m['aset_eq'] or 0.0 for m in lain),
                'liab_eq': sum(m['liab_eq'] or 0.0 for m in lain), 'neto_eq': sum(m['neto_eq'] for m in lain)}
    return None


# ---------------------------------------------------------------- sensitivitas yang diungkap manajemen
_MU_TEKS = r'(?:AS\$|US\$|USD|Rp\.?|IDR)'
_NOMINAL = r'([\d]{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?|\d+)'


def _angka_teks(s):
    v = nilai(s)
    return v


def _sensitivitas_kalimat(teks):
    """Kalimat 'jika Rupiah melemah/menguat sebesar X% ... laba ... lebih rendah/tinggi AS$a atau ... AS$b'.
    Hasil: {'persen','sasaran','melemah':{'arah','nilai'},'menguat':{...},'pembanding':{...}|None,'mata_uang','kutipan','keandalan'} atau None.
    Pasangan melemah/menguat dengan nilai dibaca menurut URUTAN penyebutan di kalimat; nilai dalam angka tercetak (belum dikali satuan)."""
    if not teks:
        return None
    kiri, kanan = pisah_kolom(teks)
    for sumber, bahasa in ((kiri, 'id'), (kanan, 'en')):
        if not sumber:
            continue
        t = re.sub(r'\s+', ' ', sumber)
        if bahasa == 'id':
            m = re.search(r'(?:jika|apabila|bila|seandainya)\s+(?:nilai\s+tukar\s+)?(rupiah|dolar\s+as|usd|idr)[^.%]{0,60}?'
                          r'(melemah|menguat|terdepresiasi|terapresiasi)(?:/(melemah|menguat))?[^%]{0,50}?(\d+(?:[.,]\d+)?)\s*%', t, re.I)
        else:
            m = re.search(r'(?:if|should)\s+(?:the\s+)?(rupiah|us\s+dollar|usd|idr)[^.%]{0,60}?'
                          r'(weakens?|strengthens?|depreciates?|appreciates?)(?:/(weakens?|strengthens?))?[^%]{0,50}?(\d+(?:[.,]\d+)?)\s*%', t, re.I)
        if not m:
            continue
        persen = float(m.group(4).replace(',', '.'))
        sisa = t[m.end():m.end() + 900]
        if bahasa == 'id':
            sas = re.search(r'(laba\s+(?:setelah|sebelum)\s+pajak|laba\s+bersih|laba\s+rugi|ekuitas)', sisa, re.I)
            pola = r'lebih\s+(rendah|tinggi|kecil|besar)\s+(?:sebesar\s+)?(' + _MU_TEKS + r')\s?' + _NOMINAL
        else:
            sas = re.search(r'(profit\s+(?:after|before)\s+tax|net\s+profit|profit\s+or\s+loss|equity)', sisa, re.I)
            pola = r'(lower|higher|smaller|greater)\s+(?:by\s+)?(' + _MU_TEKS + r')\s?' + _NOMINAL
        hit = [(x.group(1).lower(), x.group(2), _angka_teks(x.group(3)), x.start()) for x in re.finditer(pola, sisa, re.I)]
        hit = [h for h in hit if h[2] is not None]
        if not hit:
            continue
        # nilai periode berjalan = dua yang pertama; pembanding (dalam kurung tahun lalu) = dua berikutnya
        arah = lambda a: 'rendah' if a in ('rendah', 'kecil', 'lower', 'smaller') else 'tinggi'
        sekarang = hit[:2]
        pembanding = hit[2:4] if len(hit) >= 4 else None
        urut = [m.group(2).lower(), (m.group(3) or '').lower()]
        pertama_melemah = bool(re.match(r'(melemah|weaken|depresi|depreciate)', urut[0]))
        if len(sekarang) == 2:
            a, b = sekarang
            melemah, menguat = (a, b) if pertama_melemah else (b, a)
        else:
            melemah = menguat = None
        # pastikan arah berbeda (rendah vs tinggi); bila sama, urutan tak dapat dipercaya
        konsisten = len(sekarang) == 2 and arah(sekarang[0][0]) != arah(sekarang[1][0])
        bagian = lambda x: None if x is None else {'arah': arah(x[0]), 'nilai': x[2]}
        mu = {'AS$': 'USD', 'US$': 'USD', 'USD': 'USD', 'RP': 'IDR', 'RP.': 'IDR', 'IDR': 'IDR'}.get(sekarang[0][1].upper(), 'USD')
        return {
            'persen': persen, 'bahasa': bahasa, 'mata_uang': mu,
            'sasaran': (re.sub(r'\s+', ' ', sas.group(1).lower()) if sas else None),
            'melemah': bagian(melemah) if konsisten else None, 'menguat': bagian(menguat) if konsisten else None,
            'pembanding': ({'rendah': next((x[2] for x in pembanding if arah(x[0]) == 'rendah'), None),
                            'tinggi': next((x[2] for x in pembanding if arah(x[0]) == 'tinggi'), None)} if pembanding else None),
            'kutipan': t[max(0, m.start() - 20):m.end() + min(len(sisa), 420)].strip(),
            'keandalan': 'tinggi' if konsisten else 'rendah',
        }
    return None


# ---------------------------------------------------------------- sensitivitas: kalimat simetris & tabel
_ARAH_NAIK = r'naik|meningkat|tinggi|bertambah|increase[sd]?|higher'
_ARAH_TURUN = r'turun|menurun|rendah|berkurang|decrease[sd]?|lower'


def _arah_hasil(kata):
    return 'tinggi' if re.match(_ARAH_NAIK, kata.strip(), re.I) else 'rendah'


def _prosa_kiri(teks):
    """Kolom Indonesia dari halaman dua bahasa yang kolomnya tidak terpisah rapi: tiap baris dipotong pada jarak >= 4 spasi pertama."""
    out = []
    for b in teks.splitlines():
        m = re.search(r'\S(\s{4,})\S', b.lstrip())
        out.append(b.lstrip()[:m.start() + 1] if m else b.strip())
    return ' '.join(out)


def _sensitivitas_simetris(t, bahasa='id'):
    """'jika rupiah melemah/menguat 10% ... laba akan lebih rendah/tinggi sebesar Rp 26.826' (satu nilai untuk dua arah),
    atau subjeknya kurs mata uang asing ('kurs mata uang asing ... menguat/melemah 10% ... naik/turun sebesar Rp 424.770').
    Pasangan verba dan hasil dibaca menurut urutan; subjek mata uang asing dibalik ke sudut pandang rupiah."""
    m = re.search(r'(rupiah|kurs\s+mata\s+uang\s+asing|mata\s+uang\s+asing|dolar\s+as|usd)\b[^.%]{0,90}?'
                  r'(menguat|melemah)\s*/\s*(menguat|melemah)[^%]{0,90}?(\d+(?:[.,]\d+)?)\s*%', t, re.I)
    if not m:
        return None
    sisa = t[m.end():m.end() + 700]
    h = re.search(r'(' + _ARAH_NAIK + '|' + _ARAH_TURUN + r')\s*/\s*(' + _ARAH_NAIK + '|' + _ARAH_TURUN + r')\s+(?:sebesar\s+)?(' + _MU_TEKS + r')\s?' + _NOMINAL, sisa, re.I)
    if not h:
        return None
    v1, v2 = m.group(2).lower(), m.group(3).lower()
    if v1 == v2:
        return None
    o1, o2 = _arah_hasil(h.group(1)), _arah_hasil(h.group(2))
    if o1 == o2:
        return None
    nilai_ = _angka_teks(h.group(4))
    if nilai_ is None:
        return None
    subjek_rupiah = bool(re.match(r'rupiah', m.group(1), re.I))
    hasil = {(v1, o1), (v2, o2)}                       # (verba subjek, arah laba)
    peta = {}
    for v, o in hasil:
        r = v if subjek_rupiah else ('melemah' if v == 'menguat' else 'menguat')   # valas menguat = rupiah melemah
        peta[r] = {'arah': o, 'nilai': nilai_}
    mu = {'AS$': 'USD', 'US$': 'USD', 'USD': 'USD', 'RP': 'IDR', 'RP.': 'IDR', 'IDR': 'IDR'}.get(h.group(3).upper(), 'IDR')
    sas = re.search(r'(laba\s+(?:setelah|sebelum)\s+(?:beban\s+)?pajak(?:\s+penghasilan)?|laba\s+bersih|laba\s+rugi|ekuitas)', t[max(0, m.start() - 200):m.end() + 400], re.I)
    return {'persen': float(m.group(4).replace(',', '.')), 'bahasa': bahasa, 'mata_uang': mu,
            'sasaran': re.sub(r'\s+', ' ', sas.group(1).lower()) if sas else None,
            'melemah': peta.get('melemah'), 'menguat': peta.get('menguat'), 'pembanding': None,
            'kutipan': t[max(0, m.start() - 60):m.end() + 360].strip(), 'keandalan': 'tinggi', 'bentuk': 'kalimat'}


def _sensitivitas_tabel(teks):
    """Tabel sensitivitas: baris 'Kenaikan (1%) a' / 'Penurunan (1%) (a)'; atau header 'Increase by 5% | Decrease by 5%' dengan baris
    tanggal berangka dua; atau 'Nilai tukar Dolar AS 1%/(1%) US$ a/ (US$ a)' terhadap Rupiah. Kenaikan = kurs mata uang asing naik
    terhadap rupiah = rupiah melemah."""
    kiri, _ = pisah_kolom(teks)
    sumber = kiri or teks
    baris = [rapikan(b) for b in sumber.splitlines()]
    # A) baris Kenaikan / Penurunan dengan persen di baris yang sama
    naik = turun = None
    for b in baris:
        m = re.match(r'\s*(kenaikan|peningkatan|apresiasi|increase)[^\d\n]{0,30}\(?(\d+(?:[.,]\d+)?)\s*%\)?\s+(\(?-?[\d.,]+\)?)(?:\s{2,}.*)?$', b, re.I)
        if m and naik is None:
            naik = (float(m.group(2).replace(',', '.')), nilai(m.group(3)))
            continue
        m = re.match(r'\s*(penurunan|pelemahan|depresiasi|decrease)[^\d\n]{0,30}\(?(\d+(?:[.,]\d+)?)\s*%\)?\s+(\(?-?[\d.,]+\)?)(?:\s{2,}.*)?$', b, re.I)
        if m and naik is not None and turun is None:
            turun = (float(m.group(2).replace(',', '.')), nilai(m.group(3)))
    if naik and turun and naik[1] is not None and turun[1] is not None and abs(abs(naik[1]) - abs(turun[1])) <= max(1.0, abs(naik[1]) * 0.001):
        return _hasil_tabel(naik[0], naik[1], turun[1], sumber, 'laba sebelum pajak' if re.search(r'(?i)sebelum', sumber) else None)
    # B) header 'Increase by 5%' / 'Decrease by 5%' lalu baris tanggal berangka
    for i, b in enumerate(baris):
        m = re.search(r'(?:increase|peningkatan|kenaikan)\s+(?:by\s+)?(\d+(?:[.,]\d+)?)\s*%', b, re.I)
        if not m:
            continue
        for b2 in baris[i + 1:i + 10]:
            if re.match(r'\s*\d{1,2}\s+\w+\s+(?:19|20)\d\d', b2):
                ang = [c[3] for c in sel_baris(b2) if c[3] is not None and not (1990 <= abs(c[3]) <= 2100)]
                if len(ang) >= 2 and abs(ang[0] + ang[1]) <= max(1.0, abs(ang[0]) * 0.001):
                    return _hasil_tabel(float(m.group(1).replace(',', '.')), ang[0], ang[1], sumber, 'laba sebelum pajak' if re.search(r'(?i)sebelum', sumber) else None)
                break
    # C) 'Nilai tukar Dolar AS  1%/(1%)  US$ 135.449/' lalu baris berikut 'terhadap Rupiah  (US$ 135.449)'
    for i, b in enumerate(baris):
        m = re.search(r'(?i)nilai tukar dolar as\s+(\d+(?:[.,]\d+)?)\s*%\s*/\s*\(\s*\d+(?:[.,]\d+)?\s*%\s*\)\s+\(?US\$\s?([\d.,]+)\)?\s*/', b)
        if not m or i + 1 >= len(baris) or not re.search(r'(?i)terhadap\s+rupiah', baris[i + 1]):
            continue
        m2 = re.search(r'\(\s*(?:US\$\s?)?([\d.,]+)\s*\)', baris[i + 1])
        a = nilai(m.group(2))
        b_ = nilai(m2.group(1)) if m2 else None
        if a is not None and b_ is not None and abs(a - b_) <= max(1.0, a * 0.001):
            r = _hasil_tabel(float(m.group(1).replace(',', '.')), a, -b_, sumber, 'laba sebelum pajak')
            r['mata_uang'] = 'USD'
            return r
    return None


def _hasil_tabel(persen, naik_nilai, turun_nilai, sumber, sasaran):
    """naik_nilai = dampak laba saat kurs valas naik (rupiah melemah); turun_nilai = saat valas turun (rupiah menguat)."""
    def bag(v):
        return {'arah': 'tinggi' if v >= 0 else 'rendah', 'nilai': abs(v)}
    mu = 'USD' if re.search(r'(?i)\bUS\$|\bUSD\b|\bAS\$', sumber[:3000]) and not re.search(r'(?i)\bRp\b', sumber[:3000]) else 'IDR'
    return {'persen': persen, 'bahasa': 'id', 'mata_uang': mu, 'sasaran': sasaran, 'melemah': bag(naik_nilai), 'menguat': bag(turun_nilai),
            'pembanding': None, 'kutipan': '', 'keandalan': 'sedang', 'bentuk': 'tabel'}


def parse_sensitivitas_perusahaan(teks):
    """Sensitivitas kurs yang diungkap manajemen: kalimat berpasangan (melemah/menguat -> lebih rendah/tinggi a atau b), kalimat simetris
    (naik/turun sebesar a), lalu tabel (Kenaikan/Penurunan X%). Hasil seragam {'persen','sasaran','melemah','menguat',...,'keandalan'}."""
    if not teks:
        return None
    try:
        r = _sensitivitas_kalimat(teks)
    except Exception:
        r = None
    if r and r.get('melemah') and r.get('menguat'):
        return r
    kiri, kanan = pisah_kolom(teks)
    for sumber, bahasa in ((kiri, 'id'), (_prosa_kiri(teks), 'id'), (kanan, 'en')):
        if sumber:
            try:
                x = _sensitivitas_simetris(re.sub(r'\s+', ' ', sumber), bahasa)
            except Exception:
                x = None
            if x:
                return x
    try:
        x = _sensitivitas_tabel(teks)
    except Exception:
        x = None
    return x or r


# ---------------------------------------------------------------- pernyataan kualitatif tentang kurs
def parse_pernyataan_kurs(teks):
    """Penanda dari kalimat manajemen: lindung nilai alami, mata uang dominan, dan eksposur Rupiah yang diakui.
    {'lindung_alami':bool,'dominan':'USD'|'IDR'|None,'rupiah_diakui':[...],'ada_derivatif':bool,'kutipan':str} atau None."""
    if not teks:
        return None
    kiri, kanan = pisah_kolom(teks)
    t = re.sub(r'\s+', ' ', kiri or teks)
    alami = bool(re.search(r'lindung\s+nilai\s+alami|natural\s+hedg', t, re.I))
    dominan = None
    m = re.search(r'sebagian\s+besar\s+(?:pendapatan|penjualan)[^.]{0,120}?didenominasi\s+dalam\s+(?:mata\s+uang\s+)?(dolar\s+as|rupiah|usd|idr)', t, re.I)
    if m:
        dominan = 'USD' if re.match(r'dolar|usd', m.group(1), re.I) else 'IDR'
    diakui = []
    for pola, nama in ((r'pembayaran\s+dividen', 'dividen'), (r'biaya\s+operasi\s+lainnya\s+dalam\s+mata\s+uang\s+rupiah|biaya\s+operasi[^.]{0,40}rupiah', 'biaya operasi dalam Rupiah'),
                       (r'utang\s+dalam\s+rupiah|pinjaman\s+dalam\s+rupiah', 'utang dalam Rupiah')):
        if re.search(pola, t, re.I):
            diakui.append(nama)
    derivatif = bool(re.search(r'(kontrak\s+(?:berjangka|forward)|forward\s+contract|swap\s+(?:mata\s+uang|tingkat|currency)|cross[- ]currency|instrumen\s+derivatif)', t, re.I)
                     and not re.search(r'tidak\s+(?:memiliki|menggunakan)\s+[^.]{0,40}derivatif', t, re.I))
    if not (alami or dominan or diakui or derivatif):
        return None
    k = re.search(r'[^.]*(?:lindung\s+nilai\s+alami|natural\s+hedg)[^.]*\.(?:[^.]*\.)?', t, re.I)
    return {'lindung_alami': alami, 'dominan': dominan, 'rupiah_diakui': diakui, 'ada_derivatif': derivatif,
            'kutipan': (k.group().strip()[:500] if k else '')}


# ---------------------------------------------------------------- pendapatan usaha
_RE_WILAYAH = re.compile(r'^(ekspor|export|domestik|domestic|lokal|local|dalam\s+negeri|luar\s+negeri|overseas)\s*:?$', re.I)
_RE_PIHAK = re.compile(r'^pihak\s+(ketiga|berelasi)\s*:?$|^(third|related)\s+part(?:y|ies)\s*:?$', re.I)
_RE_SUB = re.compile(r'^(sub\s*-?\s*total|subjumlah|jumlah\s+bagian)', re.I)
_RE_GRAND = re.compile(r'^(total|jumlah)(\s+pendapatan(\s+usaha)?)?\s*$', re.I)
_RE_STOP = re.compile(r'rincian\s+pelanggan|details\s+of\s+customers|pelanggan\s+yang\s+memiliki', re.I)


def _wilayah_baku(label):
    t = label.lower().strip(' :')
    if re.match(r'ekspor|export|luar\s+negeri|overseas', t):
        return 'Ekspor'
    return 'Domestik'


def _parse_pendapatan_bertingkat(teks):
    """Rincian pendapatan: {'baris':[{pihak,produk,wilayah,rincian,nominal,pembanding}], 'total','total_pembanding','cocok','ringkas':{...}}.
    pihak 'ketiga'|'berelasi'|None; wilayah 'Domestik'|'Ekspor'|None. Nominal = angka tercetak kolom pertama (periode berjalan)."""
    if not teks:
        return None
    pihak, produk, wilayah = None, None, None
    baris_hasil, total, total_lalu = [], None, None
    produk_terakhir_baris = False
    for b in (rapikan(x) for x in teks.splitlines()):
        if _RE_STOP.search(b) and total is not None:
            break
        cs = sel_baris(b)
        if not cs or cs[0][3] is not None and False:
            continue
        label = _label_kiri(cs)
        ang = [a[2] for a in _angka_sel(cs)]
        if not label:
            continue
        if not ang:
            # baris judul tanpa angka
            if _RE_PIHAK.match(label):
                pihak = 'ketiga' if re.search(r'ketiga|third', label, re.I) else 'berelasi'
                produk, wilayah, produk_terakhir_baris = None, None, False
            elif _RE_WILAYAH.match(label):
                wilayah = _wilayah_baku(label)
                produk_terakhir_baris = False
            elif re.match(r'^\d{1,2}\.\s', label) or re.search(r'dinyatakan|expressed|30\s+september|tahun|year|catatan|notes', label, re.I):
                continue
            elif re.match(r'^[a-z]', label) and produk and produk_terakhir_baris:
                produk = f'{produk} {label}'                 # lanjutan label yang terpotong
            else:
                produk, wilayah, produk_terakhir_baris = label, None, True
            continue
        produk_terakhir_baris = False
        if _RE_GRAND.match(label):
            total, total_lalu = ang[0], (ang[1] if len(ang) > 1 else None)
            continue
        if _RE_SUB.match(label):
            continue
        if _RE_WILAYAH.match(label):
            baris_hasil.append({'pihak': pihak, 'produk': produk, 'wilayah': _wilayah_baku(label), 'rincian': None,
                                'nominal': ang[0], 'pembanding': ang[1] if len(ang) > 1 else None})
            continue
        if re.match(r'^[a-z]', label) and produk:
            label = f'{produk} {label}'
        baris_hasil.append({'pihak': pihak, 'produk': produk, 'wilayah': wilayah, 'rincian': label,
                            'nominal': ang[0], 'pembanding': ang[1] if len(ang) > 1 else None})
    baris_hasil = [x for x in baris_hasil if x['nominal'] is not None]
    if not baris_hasil or total is None:
        return None
    jumlah = sum(x['nominal'] for x in baris_hasil)
    cocok = abs(jumlah - total) <= max(2.0, abs(total) * 0.005)

    def kelompok(kunci, fungsi=lambda x: x):
        out = {}
        for x in baris_hasil:
            k = fungsi(x[kunci]) if x[kunci] is not None else 'Tidak dirinci'
            d = out.setdefault(k, {'nominal': 0.0, 'pembanding': 0.0, 'ada_pembanding': False})
            d['nominal'] += x['nominal']
            if x['pembanding'] is not None:
                d['pembanding'] += x['pembanding']
                d['ada_pembanding'] = True
        return {k: {'nominal': v['nominal'], 'persen': (v['nominal'] / total * 100) if total else None,
                    'pembanding': v['pembanding'] if v['ada_pembanding'] else None} for k, v in out.items()}

    def jenis_usaha(p):
        return re.sub(r'\s+', ' ', p).strip()

    wil = kelompok('wilayah')
    ringkas = {'wilayah': wil, 'produk': kelompok('produk', jenis_usaha), 'pihak': kelompok('pihak')}
    # wilayah x produk (mis. batu bara ekspor vs domestik)
    silang = {}
    for x in baris_hasil:
        k = (x['produk'] or 'Tidak dirinci', x['wilayah'] or 'Tidak dirinci')
        silang[k] = silang.get(k, 0.0) + x['nominal']
    ringkas['produk_wilayah'] = [{'produk': p, 'wilayah': w, 'nominal': v, 'persen': (v / total * 100) if total else None}
                                 for (p, w), v in sorted(silang.items(), key=lambda kv: -kv[1])]
    ringkas['cakupan_wilayah_persen'] = (100 - wil.get('Tidak dirinci', {}).get('persen', 0.0)) if wil else 0.0
    return {'baris': baris_hasil, 'total': total, 'total_pembanding': total_lalu, 'jumlah_baris': jumlah, 'cocok': cocok, 'ringkas': ringkas}


# ---------------------------------------------------------------- pendapatan: pembaca umum (tabel yang jumlahnya cocok)
_RE_WIL_UMUM = re.compile(
    r'(?i)^(domestik|domestic|dalam\s+negeri|lokal|local|ekspor|export|luar\s+negeri|overseas|indonesia|tiongkok|china|cina|jepang|japan|korea|india|'
    r'malaysia|singapura|singapore|thailand|vietnam|filipina|philippines|taiwan|hong\s*kong|eropa|europe|amerika|america|asia|australia|afrika|africa|'
    r'timur\s+tengah|middle\s+east|bangladesh|pakistan|belanda|netherlands|inggris|jerman|jawa|sumatera|kalimantan|sulawesi|papua|bali|nusa\s+tenggara|maluku)\b')
_RE_PIHAK_UMUM = re.compile(r'(?i)pihak\s+(ketiga|berelasi)|(third|related)\s+part|berelasi')
_RE_TOTAL_UMUM = re.compile(r'(?i)^(total|jumlah|sub\s*-?\s*(total|jumlah)|pendapatan\s+(bersih|neto|usaha)|penjualan\s+(bersih|neto))\b')


def _pisah_angka_ujung(b):
    """'Minyak sawit mentah dan turunannya 20,871,372      19,827,032' -> label dan angka pertama dipisah (label panjang tanpa jarak lebar)."""
    return re.sub(r'(?<=[A-Za-z\)])[ ](\(?\d{1,3}(?:[.,]\d{3})+\)?)(?=\s{2,}\(?\d)', r'   \1', b)


def _baris_angka(teks):
    """[(konteks, label, [angka...])] untuk tiap baris yang memuat angka; label = sel non-angka di kiri angka pertama.
    konteks = judul tanpa angka yang mendahului dan lebih menjorok ke kiri (mis. 'Pihak ketiga', 'Properti'); label huruf kecil =
    lanjutan label sebelumnya."""
    out, konteks, kol_konteks, sisa_label, kol_sisa = [], None, -1, None, 0
    for b in (_pisah_angka_ujung(rapikan(x)) for x in teks.splitlines()):
        cs = sel_baris(b)
        if not cs:
            sisa_label = None
            continue
        pertama = next((i for i, c in enumerate(cs) if c[3] is not None), None)
        if pertama is None:
            lab = cs[0][2].strip()
            if (lab.endswith(':') or len(lab) > 70 or re.fullmatch(r'(?i)(rp|us\$|usd|idr)', lab)
                    or re.search(r'(?i)dinyatakan|expressed|catatan|notes|bulan|month|september|desember|december|juni|maret|tahun|year', lab)):
                sisa_label = None
                continue
            if re.match(r'[a-z]', lab) and sisa_label:
                sisa_label = f'{sisa_label} {lab}'
            else:
                sisa_label, kol_sisa = lab, cs[0][0]
            continue
        label = ' '.join(c[2] for c in cs[:pertama] if c[3] is None).strip()
        ang = [c[3] for c in cs if c[3] is not None]
        if not label and all(1990 <= a <= 2100 for a in ang):
            continue                                   # baris tahun '2026  2025'
        kol = cs[0][0] if label else 0
        if label and sisa_label:
            if re.match(r'[a-z]', label):
                label = f'{sisa_label} {label}'            # label terpotong dua baris
                kol = kol_sisa
            elif kol > kol_sisa:
                konteks, kol_konteks = sisa_label, kol_sisa     # judul kelompok (mis. 'Properti')
        elif not label and sisa_label and not _RE_TOTAL_UMUM.match(sisa_label):
            label = sisa_label
        if not label or kol <= kol_konteks:
            konteks, kol_konteks = None, -1                  # baris total / sejajar dengan judul = kelompok berakhir
        sisa_label = None
        out.append((konteks, label, ang))
    return out


def _gulung(baris):
    """Gulung baris berurutan yang jumlahnya sama dengan baris berikutnya (subtotal/total). Hasil: simpul tingkat atas
    {'label','nilai','pembanding','anak':[...],'konteks'}."""
    simpul = []
    for konteks, label, ang in baris:
        n = {'label': label, 'nilai': ang[0], 'pembanding': ang[1] if len(ang) > 1 else None, 'anak': [], 'konteks': konteks}
        if n['nilai']:
            for k in range(min(len(simpul), 12), 1, -1):
                grup = simpul[-k:]
                tol = max(3.0, abs(n['nilai']) * 0.0005)
                if abs(sum(g['nilai'] for g in grup) - n['nilai']) <= tol and sum(1 for g in grup if g['nilai']) >= 1:
                    n['anak'] = grup
                    del simpul[-k:]
                    break
        simpul.append(n)
    return simpul


def _daun(n):
    if not n['anak']:
        return [n]
    out = []
    for a in n['anak']:
        out += _daun(a)
    return out


def parse_pendapatan_umum(teks):
    """Rincian pendapatan dari tabel apa pun yang baris-barisnya berjumlah sama dengan baris total (swa-verifikasi).
    Format hasil sama dengan parse_pendapatan. None bila tidak ada tabel yang jumlahnya cocok."""
    if not teks:
        return None
    akar = [n for n in _gulung(_baris_angka(teks)) if n['anak']]
    if not akar:
        return None
    total = max(n['nilai'] for n in akar)
    akar = [n for n in akar if abs(n['nilai'] - total) <= max(3.0, total * 0.0005)]
    total_lalu = akar[0]['pembanding']
    per_jenis = {}
    for n in akar:
        daun = [d for d in _daun(n) if d['nilai']]
        if any(_RE_PIHAK_UMUM.search(f"{d.get('konteks') or ''} {d['label']}") for d in daun):
            jenis = 'pihak'
        elif sum(1 for d in daun if _RE_WIL_UMUM.match(d['label'].strip())) >= max(1, (len(daun) + 1) // 2):
            jenis = 'wilayah'
        else:
            jenis = 'produk'
        per_jenis.setdefault(jenis, daun)
    utama = per_jenis.get('produk') or per_jenis.get('wilayah') or per_jenis.get('pihak')
    baris_hasil = [{'pihak': None, 'produk': d['konteks'] or d['label'], 'wilayah': None,
                    'rincian': d['label'] if d['konteks'] else None, 'nominal': d['nilai'], 'pembanding': d['pembanding']} for d in utama]
    ringkas = {'wilayah': {}, 'produk': {}, 'pihak': {}}

    def isi(kunci, daun, nama):
        for d in daun:
            x = ringkas[kunci].setdefault(nama(d), {'nominal': 0.0, 'pembanding': 0.0, 'ada_pembanding': False})
            x['nominal'] += d['nilai']
            if d['pembanding'] is not None:
                x['pembanding'] += d['pembanding']
                x['ada_pembanding'] = True

    def spasi(t):
        return re.sub(r'\s+', ' ', t).strip()

    if 'wilayah' in per_jenis:
        isi('wilayah', per_jenis['wilayah'],
            lambda d: _wilayah_baku(d['label']) if re.match(r'(?i)(ekspor|export|luar|overseas|domestik|domestic|dalam|lokal|local)', d['label']) else spasi(d['label']))
    isi('produk', per_jenis.get('produk') or utama, lambda d: spasi(d['konteks'] or d['label']))
    if 'pihak' in per_jenis:
        isi('pihak', per_jenis['pihak'], lambda d: 'berelasi' if re.search(r'(?i)berelasi|related', f"{d.get('konteks') or ''} {d['label']}") else 'ketiga')
    for kunci in ringkas:
        ringkas[kunci] = {k: {'nominal': v['nominal'], 'persen': (v['nominal'] / total * 100) if total else None,
                              'pembanding': v['pembanding'] if v['ada_pembanding'] else None} for k, v in ringkas[kunci].items()}
    ringkas['produk_wilayah'] = []
    ringkas['cakupan_wilayah_persen'] = sum(v['nominal'] for v in ringkas['wilayah'].values()) / total * 100 if total and ringkas['wilayah'] else 0.0
    return {'baris': baris_hasil, 'total': total, 'total_pembanding': total_lalu, 'jumlah_baris': sum(b['nominal'] for b in baris_hasil),
            'cocok': True, 'ringkas': ringkas, 'sumber': 'umum'}


def _pendapatan_wajar(p):
    """Hasil pembaca bertingkat dipercaya hanya bila ia memang membedakan wilayah atau pihak, tiap kelompok berjumlah <= 100,5%,
    dan nama produk bukan simbol mata uang / tanggal."""
    if not p or not p.get('cocok'):
        return False
    r = p['ringkas']
    if not any(k != 'Tidak dirinci' for kunci in ('wilayah', 'pihak') for k in r[kunci]):
        return False
    for kunci in ('wilayah', 'produk', 'pihak'):
        if sum((v['persen'] or 0) for v in r[kunci].values()) > 100.5:
            return False
    return not any(re.fullmatch(r'(?i)rp|us\$|usd|idr', k.strip()) or re.search(r'(?i)\b(ended|periode|period|19\d\d|20\d\d)\b', k) for k in r['produk'])


def parse_pendapatan(teks):
    """Rincian pendapatan: pembaca bertingkat (pihak x produk x domestik/ekspor, gaya AADI) bila hasilnya wajar,
    selain itu pembaca umum (tabel yang jumlahnya cocok)."""
    try:
        p = _parse_pendapatan_bertingkat(teks)
    except Exception:
        p = None
    if _pendapatan_wajar(p):
        return p
    return parse_pendapatan_umum(teks)


# ---------------------------------------------------------------- ringkasan eksposur kurs dari PDF
def _faktor_rupiah(pelapor, x):
    """Perubahan nilai (mata uang pelapor) satu unit rupiah bila rupiah melemah x (0.1 = 10%)."""
    return -x / (1 + x) if pelapor == 'USD' else x


def ringkas_kurs(posisi, manajemen, pernyataan, pendapatan, satuan=1.0, laba_bersih=None, pelapor=None, skenario=(5, 10)):
    """Gabungkan semua sumber kurs di PDF menjadi satu ringkasan berlabel keandalan. Semua angka dalam satuan penuh mata uang pelapor.

    posisi = parse_posisi_moneter; manajemen = parse_sensitivitas_perusahaan; pernyataan = parse_pernyataan_kurs;
    pendapatan = parse_pendapatan; satuan = pengali angka tercetak di PDF (mis. 1000 bila 'dalam ribuan').
    Hasil: {'posisi','manajemen','pendapatan','pernyataan','kesimpulan','peringatan','ada'} (None bila tak ada sumber)."""
    pelapor = pelapor or (posisi or {}).get('mata_uang_pelapor') or (manajemen or {}).get('mata_uang')
    out = {'posisi': None, 'manajemen': None, 'pendapatan': None, 'pernyataan': pernyataan, 'mata_uang_pelapor': pelapor,
           'kesimpulan': None, 'peringatan': []}
    if posisi and posisi.get('terpapar'):
        t = posisi['terpapar']
        dampak = [{'rupiah_melemah_persen': x, 'dampak': t['neto_eq'] * _faktor_rupiah(pelapor, x / 100)} for x in skenario]
        out['posisi'] = {
            'periode': posisi.get('periode'), 'nama': t['nama'], 'neto': t['neto_eq'],
            'arah': 'ASET' if t['neto_eq'] >= 0 else 'LIABILITAS', 'dampak': dampak, 'hanya_aset': bool(t.get('hanya_aset')),
            'dampak_laba_bersih_persen': ([(d['dampak'] / abs(laba_bersih) * 100) for d in dampak] if laba_bersih else None),
            'per_mata_uang': [{'kode': m['kode'], 'neto_eq': m['neto_eq'], 'aset_eq': m['aset_eq'], 'liab_eq': m['liab_eq']}
                              for m in posisi['mata_uang'] if m.get('neto_eq') is not None],
            'cocok': posisi.get('cocok'),
        }
    if out['posisi'] and out['posisi']['hanya_aset']:
        out['peringatan'].append('Catatan hanya memuat aset moneter valas; liabilitas valas (pinjaman, utang usaha) tidak diungkap, sehingga posisi neto bisa lebih kecil.')
    if manajemen and manajemen.get('melemah') and manajemen.get('menguat'):
        def tanda(b):
            return (-1 if b['arah'] == 'rendah' else 1) * b['nilai'] * satuan
        mel, men = tanda(manajemen['melemah']), tanda(manajemen['menguat'])
        out['manajemen'] = {
            'persen': manajemen['persen'], 'sasaran': manajemen['sasaran'], 'melemah': mel, 'menguat': men,
            'bentuk': manajemen.get('bentuk', 'kalimat'), 'keandalan': manajemen.get('keandalan'),
            'melemah_laba_bersih_persen': (mel / abs(laba_bersih) * 100) if laba_bersih else None,
            'menguat_laba_bersih_persen': (men / abs(laba_bersih) * 100) if laba_bersih else None,
            'pembanding': ({k: (v * satuan if v is not None else None) for k, v in manajemen['pembanding'].items()}
                            if manajemen.get('pembanding') else None),
            'kutipan': manajemen.get('kutipan'),
        }
    if pendapatan and pendapatan.get('ringkas'):
        w = pendapatan['ringkas']['wilayah']
        out['pendapatan'] = {
            'ekspor_persen': w.get('Ekspor', {}).get('persen'), 'domestik_persen': w.get('Domestik', {}).get('persen'),
            'tidak_dirinci_persen': w.get('Tidak dirinci', {}).get('persen'), 'cocok': pendapatan.get('cocok'),
        }
    if not (out['posisi'] or out['manajemen'] or out['pendapatan'] or pernyataan):
        return None
    # --- cek silang & kesimpulan
    k = []
    if pernyataan and pernyataan.get('lindung_alami') and pernyataan.get('dominan'):
        k.append(f"Manajemen menyatakan sebagian besar pendapatan dan pengeluaran operasi dalam {pernyataan['dominan']} (lindung nilai alami)"
                 + (f", dengan eksposur {', '.join(pernyataan['rupiah_diakui'])}." if pernyataan.get('rupiah_diakui') else '.'))
    if out['manajemen']:
        m = out['manajemen']
        arah = 'turun' if m['melemah'] < 0 else 'naik'
        k.append(f"Sensitivitas yang diungkap perusahaan: rupiah melemah {m['persen']:g}% → {m['sasaran'] or 'laba'} {arah} "
                 f"{abs(m['melemah']):,.0f}; menguat → {'naik' if m['menguat'] > 0 else 'turun'} {abs(m['menguat']):,.0f}.")
    if out['posisi']:
        p = out['posisi']
        k.append(f"Posisi moneter neto {p['nama']}: {'aset' if p['arah'] == 'ASET' else 'liabilitas'} bersih {abs(p['neto']):,.0f}.")
        if out['manajemen']:
            ref = next((d['dampak'] for d in p['dampak'] if d['rupiah_melemah_persen'] == out['manajemen']['persen']), None)
            if ref is not None and out['manajemen']['melemah']:
                rasio = abs(ref) / abs(out['manajemen']['melemah'])
                if rasio > 3 or rasio < 1 / 3:
                    out['peringatan'].append('Dampak posisi moneter dan sensitivitas perusahaan berbeda jauh (selisih > 3x); '
                                             'perusahaan mungkin memperhitungkan mata uang fungsional entitas anak atau lindung nilai.')
                elif (ref < 0) != (out['manajemen']['melemah'] < 0):
                    out['peringatan'].append('Arah dampak posisi moneter berbeda dari sensitivitas perusahaan (perusahaan mungkin menulis arah terbalik, atau ada liabilitas valas yang tidak diungkap); periksa teks asli.')
    if out['pendapatan'] and out['pendapatan']['ekspor_persen'] is not None:
        k.append(f"Pendapatan: ekspor {out['pendapatan']['ekspor_persen']:.1f}%, domestik {out['pendapatan']['domestik_persen'] or 0:.1f}% "
                 "(mata uang penagihan tidak diungkap per baris; ekspor umumnya dalam dolar).")
    out['kesimpulan'] = ' '.join(k)
    return out
