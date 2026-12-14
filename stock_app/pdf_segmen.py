"""Pembaca tabel catatan PDF: segmen operasi dan aset/liabilitas moneter dalam mata uang asing.

Modul murni (tanpa Django) agar mudah diuji. Masukan: teks tata letak (`CatatanLaporan.teks`) hasil pdfplumber.

Format yang dikenali:
- Segmen, KOLOM = segmen (mis. ADHI): header berlapis, baris Pendapatan / Beban pokok / Aset segmen / Liabilitas segmen,
  kolom terakhir Eliminasi & Konsolidasian. Dipakai juga untuk tabel geografis (Pendapatan ekstern).
- Segmen, BARIS = segmen (mis. BULL): blok "Aset segmen", "Liabilitas segmen", "Pendapatan segmen / Laba segmen".
- Mata uang asing, KOLOM = mata uang (mis. ADHI): satu kolom per mata uang + kolom ekuivalen rupiah.
- Mata uang asing, BARIS = mata uang (mis. PSAB): kode mata uang per baris, jumlah asli, ekuivalen mata uang pelapor.

Semua fungsi mengembalikan None bila format tidak dikenali (tidak menebak). Angka apa adanya seperti tercetak di PDF
(bisa satuan penuh, ribuan, atau jutaan); satuan itu dicari lewat `cari_satuan` dengan membandingkan ke laporan di database.
"""
import re

try:
    from .segmen import _faktor
except ImportError:          # dipakai sebagai modul biasa saat uji
    from segmen import _faktor

MARK = 'Impor PDF'

KODE_MU = ('IDR', 'USD', 'SGD', 'MYR', 'AUD', 'EUR', 'JPY', 'CNY', 'GBP', 'THB', 'HKD', 'PHP', 'KRW', 'INR', 'NZD', 'CHF', 'CAD')
_RE_KODE = re.compile(r'^(?:' + '|'.join(KODE_MU) + r')$')
_RE_KODE_AKHIR = re.compile(r'\s(' + '|'.join(KODE_MU) + r')$')

# nama mata uang di header tabel -> kode
_NAMA_MU = [
    (r'dolar\s+singapura|singapore', 'SGD'), (r'dolar\s+australia|australia', 'AUD'), (r'dolar\s+hong\s*kong', 'HKD'),
    (r'dolar\s+as\b|us\s+dollar|dollar\s+as', 'USD'), (r'yen', 'JPY'), (r'euro', 'EUR'),
    (r'peso\s+filipina|philip+ine?|philipina', 'PHP'), (r'ringgit|malaysia', 'MYR'), (r'yuan|renminbi|\brmb\b|china', 'CNY'),
    (r'poundsterling|pound\s+sterling|\bgbp\b', 'GBP'), (r'baht', 'THB'), (r'\bwon\b', 'KRW'), (r'rupee', 'INR'),
]
_BULAN = (r'(?:Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember|'
          r'January|February|March|May|June|July|August|October|December)')
_RE_TGL = re.compile(r'\b\d{1,2}\s+' + _BULAN + r'\b|\b\d{1,2}/\d{1,2}/\d{4}\b|\b' + _BULAN + r'\s+\d{1,2},\s*\d{4}', re.I)
_RE_SEL = re.compile(r'\S+(?: \S+)*')
_RE_ANGKA = re.compile(r'(\()?\s*(-)?\s*(\d[\d.,]*)\s*(\))?')


# ---------------------------------------------------------------- dasar
def rapikan(teks):
    """Satukan angka yang terpecah PDF: '4 47,623' -> '447,623', '1 ,455' -> '1,455', '( 807' -> '(807'."""
    t = re.sub(r'\(\s+', '(', teks)
    t = re.sub(r'\s+\)', ')', t)
    return re.sub(r'(?<=\d) (?=[.,]?\d)', '', t)


def nilai(sel):
    """Teks satu sel -> float (kurung / minus = negatif, '-' atau '--' = 0). None bila bukan angka."""
    c = rapikan(sel).strip()
    if c and re.fullmatch(r'-+(?:\s+-+)*', c):
        return 0.0
    m = _RE_ANGKA.fullmatch(c)
    if not m:
        return None
    neg = bool(m.group(1) or m.group(2))
    t = m.group(3)
    if re.fullmatch(r'\d{1,3}([.,]\d{3})+', t) and not t.startswith('0'):
        v = float(re.sub(r'[.,]', '', t))
    elif re.fullmatch(r'\d+', t):
        v = float(t)
    elif re.fullmatch(r'\d+[.,]\d+', t):
        v = float(t.replace(',', '.'))
    else:
        return None
    return -v if neg else v


def sel_baris(baris):
    """[(mulai, akhir, teks, nilai|None)] untuk tiap sel (dipisah >= 2 spasi)."""
    return [(m.start(), m.end(), m.group(), nilai(m.group())) for m in _RE_SEL.finditer(baris)]


def _angka_baris(cs):
    return [c[3] for c in cs if c[3] is not None]


def _label_baris(cs):
    return ' '.join(c[2] for c in cs if c[3] is None).strip()


def _blok_tanggal(baris):
    """Pisah baris menjadi blok menurut baris tanggal (baris tanggal berurutan = satu blok). Teks sebelum tanggal pertama dibuang."""
    mulai, prev_tgl = [], False
    for i, b in enumerate(baris):
        ada = bool(_RE_TGL.search(b)) or bool(re.fullmatch(r'\s*(?:19|20)\d\d\s*', b))     # baris tanggal atau tahun saja ('2026')
        if ada and not prev_tgl:
            mulai.append(i)
        if b.strip():
            prev_tgl = ada
    if not mulai:
        return [baris]
    return [baris[a:(mulai[j + 1] if j + 1 < len(mulai) else len(baris))] for j, a in enumerate(mulai)]


def _mu_pelapor(teks):
    if re.search(r'(?i)equivalent\s+in\s+(?:US\$|USD)|ekuivalen[^\n]*US\$', teks):
        return 'USD'
    if re.search(r'(?i)rupiah\s+equivalents?|ekuivalen\s+rupiah|ekivalen\s+rupiah|setara\s+rupiah', teks):
        return 'IDR'
    sel = {c[2] for b in teks.splitlines() for c in sel_baris(b)}
    if 'Rp' in sel:
        return 'IDR'
    if 'US$' in sel:
        return 'USD'
    return None


def _periode_header(baris):
    """Tanggal laporan pertama di teks, ditulis '30 September 2026'. None bila tidak ada."""
    teks = ' '.join(baris[:60])
    m = re.search(r'\b(\d{1,2})\s+(' + _BULAN + r')\s+(\d{4})', teks, re.I)
    if m:
        return f'{m.group(1)} {m.group(2).capitalize()} {m.group(3)}'
    m = re.search(r'\b(' + _BULAN + r')\s+(\d{1,2}),\s*(\d{4})', teks, re.I)
    if m:
        return f'{m.group(2)} {m.group(1).capitalize()} {m.group(3)}'
    m = re.search(r'\b\d{1,2}/\d{1,2}/\d{4}\b', teks)
    return m.group() if m else None


def _dekat(a, b, tol=0.005):
    return a is not None and b is not None and abs(a - b) <= max(2.0, abs(b) * tol)


# ---------------------------------------------------------------- mata uang asing
def _kode_header(baris):
    """Urutan kode mata uang yang disebut di header (tanpa duplikat), dari kiri ke kanan baris demi baris."""
    out = []
    for b in baris:
        pos = []
        for pola, kode in _NAMA_MU:
            for m in re.finditer(pola, b, re.I):
                pos.append((m.start(), kode))
        for _, kode in sorted(pos):
            if kode not in out:
                out.append(kode)
    return out


def _seksi_baru(label):
    t = label.strip().lower()
    return 'ASET' if t == 'aset' else 'LIABILITAS' if t == 'liabilitas' else None


_RE_TOTAL_ASET = re.compile(r'^(jumlah|total)\s+aset\b', re.I)
_RE_TOTAL_LIAB = re.compile(r'^(jumlah|total)\s+liabilitas\b', re.I)
_RE_BERSIH = re.compile(r'^(aset\s*\(liabilitas\)|liabilitas\s*\(aset\))\s+bersih|^(aset|liabilitas)\s+bersih', re.I)


def parse_mata_uang_asing(teks):
    """Hasil: {'format','mata_uang_pelapor','periode','mata_uang':[{kode,aset_asli,liab_asli,aset_eq,liab_eq}],
    'total':{aset_eq,liab_eq,neto_eq},'terpapar','cocok','peringatan'} atau None."""
    if not teks:
        return None
    baris = teks.splitlines()
    pelapor = _mu_pelapor(teks)
    periode = _periode_header(baris)
    ada_kode = any(_RE_KODE.match(c[2]) or _RE_KODE_AKHIR.search(c[2])
                   for b in baris for c in sel_baris(b) if c[3] is None and len(c[2]) <= 40)
    if ada_kode:
        return _mu_baris(baris, pelapor, periode)
    return _mu_kolom(baris, pelapor, periode)


def _mu_baris(baris, pelapor, periode):
    aset, liab = {}, {}
    total = {'aset_eq': None, 'liab_eq': None, 'neto_eq': None}
    seksi, urut, mulai = None, [], False
    for b in baris:
        if not mulai:
            mulai = bool(_RE_TGL.search(b))      # data dimulai setelah header tanggal
            continue
        cs = sel_baris(b)
        if not cs:
            continue
        teks_sel = [c for c in cs if c[3] is None]
        angka = _angka_baris(cs)
        awal = teks_sel[0][2] if teks_sel else ''
        if not angka:
            s = _seksi_baru(awal)
            if s:
                seksi = s
            continue
        if _RE_TOTAL_ASET.match(awal):
            total['aset_eq'] = angka[0]
            continue
        if _RE_TOTAL_LIAB.match(awal):
            total['liab_eq'] = angka[0]
            continue
        if _RE_BERSIH.match(awal):
            total['neto_eq'] = angka[0]
            continue
        kode = None
        for c in teks_sel:
            if _RE_KODE.match(c[2]):
                kode = c[2]
                break
            m = _RE_KODE_AKHIR.search(c[2])
            if m:
                kode = m.group(1)
                break
        if not kode or seksi is None or len(angka) < 2:
            continue
        d = (aset if seksi == 'ASET' else liab).setdefault(kode, {'asli': 0.0, 'eq': 0.0})
        d['asli'] += angka[0]
        d['eq'] += angka[1]
        if kode not in urut:
            urut.append(kode)
    if not urut:
        return None
    mu = [{'kode': k, 'aset_asli': aset.get(k, {}).get('asli'), 'liab_asli': liab.get(k, {}).get('asli'),
           'aset_eq': aset.get(k, {}).get('eq'), 'liab_eq': liab.get(k, {}).get('eq')} for k in urut]
    mu = [m for m in mu if any(m[x] for x in ('aset_asli', 'liab_asli', 'aset_eq', 'liab_eq'))]
    jml_aset = sum((d['eq'] for d in aset.values()), 0.0)
    jml_liab = sum((d['eq'] for d in liab.values()), 0.0)
    t_aset = total['aset_eq'] if total['aset_eq'] is not None else jml_aset
    t_liab = total['liab_eq'] if total['liab_eq'] is not None else jml_liab
    cocok = None
    if total['aset_eq'] is not None:
        cocok = _dekat(jml_aset, total['aset_eq'])
        if total['liab_eq'] is not None:
            cocok = cocok and _dekat(jml_liab, total['liab_eq'])
    neto = total['neto_eq'] if total['neto_eq'] is not None else t_aset - t_liab
    h = {'format': 'baris', 'mata_uang_pelapor': pelapor, 'periode': periode, 'mata_uang': mu,
         'total': {'aset_eq': t_aset, 'liab_eq': t_liab, 'neto_eq': neto}, 'cocok': cocok, 'peringatan': []}
    h['terpapar'] = _terpapar(h)
    return h


def _mu_kolom(baris, pelapor, periode):
    def label0(x):
        c = sel_baris(x)
        return c[0][2] if c else ''

    blok = next((b for b in _blok_tanggal(baris) if any(_seksi_baru(label0(x)) for x in b)), None)
    if blok is None:
        return None
    awal = next((i for i, b in enumerate(blok) if _seksi_baru(label0(b))), None)
    kode = _kode_header(blok[:awal])
    if not kode:
        return None
    n = len(kode)
    aset = {k: 0.0 for k in kode}
    liab = {k: 0.0 for k in kode}
    eq_aset = eq_liab = None
    total = {'aset_eq': None, 'liab_eq': None, 'neto_eq': None}
    seksi, ada_liab, ada_baris, peringatan = None, False, False, []
    for b in blok[awal:]:
        cs = sel_baris(b)
        teks_sel = [c for c in cs if c[3] is None]
        angka = _angka_baris(cs)
        awal_t = teks_sel[0][2] if teks_sel else ''
        if not angka:
            s = _seksi_baru(awal_t)
            if s:
                seksi = s
                ada_liab = ada_liab or s == 'LIABILITAS'
            continue
        if len(angka) not in (n, n + 1):
            if len(angka) > 1:
                peringatan.append(f'Baris "{awal_t[:40]}" berisi {len(angka)} angka, diharapkan {n + 1}; dilewati.')
            continue
        eq = angka[n] if len(angka) == n + 1 else None
        if _RE_TOTAL_ASET.match(awal_t):
            total['aset_eq'] = eq
            continue
        if _RE_TOTAL_LIAB.match(awal_t):
            total['liab_eq'] = eq
            continue
        if _RE_BERSIH.match(awal_t) or seksi is None:
            continue
        ada_baris = True
        tujuan = aset if seksi == 'ASET' else liab
        for k, v in zip(kode, angka[:n]):
            tujuan[k] += v
        if eq is not None:
            if seksi == 'ASET':
                eq_aset = (eq_aset or 0.0) + eq
            else:
                eq_liab = (eq_liab or 0.0) + eq
    if not ada_baris:
        return None
    t_aset = total['aset_eq'] if total['aset_eq'] is not None else eq_aset
    t_liab = total['liab_eq'] if total['liab_eq'] is not None else eq_liab
    cocok = _dekat(eq_aset, total['aset_eq']) if (eq_aset is not None and total['aset_eq'] is not None) else None
    neto = (t_aset or 0.0) - (t_liab or 0.0)
    mu = [{'kode': k, 'aset_asli': aset[k], 'liab_asli': liab[k] if ada_liab else None, 'aset_eq': None, 'liab_eq': None}
          for k in kode]
    h = {'format': 'kolom', 'mata_uang_pelapor': pelapor, 'periode': periode, 'mata_uang': mu,
         'total': {'aset_eq': t_aset, 'liab_eq': t_liab if ada_liab else None, 'neto_eq': neto},
         'cocok': cocok, 'peringatan': peringatan}
    h['terpapar'] = _terpapar(h)
    return h


def _terpapar(h):
    """Posisi moneter bersih yang peka terhadap pelemahan rupiah, dalam mata uang pelapor.
    Pelapor IDR: semua mata uang selain IDR. Pelapor USD: hanya IDR. Lainnya: None."""
    p = h['mata_uang_pelapor']
    if p == 'IDR':
        if h['format'] == 'kolom':
            a, l = h['total']['aset_eq'], h['total']['liab_eq']
        else:
            a = sum((m['aset_eq'] or 0.0) for m in h['mata_uang'] if m['kode'] != 'IDR')
            l = sum((m['liab_eq'] or 0.0) for m in h['mata_uang'] if m['kode'] != 'IDR')
        if a is None and l is None:
            return None
        return {'nama': 'mata uang asing', 'aset_eq': a or 0.0, 'liab_eq': l or 0.0, 'neto_eq': (a or 0.0) - (l or 0.0)}
    if p == 'USD':
        r = next((m for m in h['mata_uang'] if m['kode'] == 'IDR'), None)
        if r is None:
            return None
        a, l = r['aset_eq'] or 0.0, r['liab_eq'] or 0.0
        return {'nama': 'rupiah (IDR)', 'aset_eq': a, 'liab_eq': l, 'neto_eq': a - l}
    return None


def sensitivitas_moneter(h, skenario=(5, 10)):
    """Dampak pelemahan rupiah pada nilai posisi moneter bersih (dalam mata uang pelapor). None bila tak dapat dihitung."""
    t = h.get('terpapar') if h else None
    if not t:
        return None
    pel = h['mata_uang_pelapor']
    return [{'rupiah_melemah_persen': x, 'dampak': t['neto_eq'] * _faktor(pel, x / 100)} for x in skenario]


# ---------------------------------------------------------------- segmen
_METRIK = {
    'pendapatan': re.compile(r'^pendapatan (usaha|ekstern|segmen|di luar segmen)\b|^revenues?\b|^external revenue'),
    'beban_pokok': re.compile(r'^beban pokok|^cost of revenue'),
    'aset': re.compile(r'^aset segmen|^segment assets?'),
    'liabilitas': re.compile(r'^liabilitas segmen|^segment liabilit'),
    'laba': re.compile(r'^laba usaha|^profit from operation'),
}
_RE_BUKAN_SEGMEN = re.compile(r'elimin|konsolid|consolid|jumlah|total|^neto\b|^net\b', re.I)
_RE_KOLOM_TOTAL = re.compile(r'konsolid|consolid|jumlah|total|^neto\b|^net\b', re.I)
# Baris pendapatan segmen: pola paling spesifik lebih dulu (mis. 'Penjualan Konsolidasi - Bersih' sebelum 'Penjualan' yang belum dieliminasi).
_POLA_PENDAPATAN = (
    _METRIK['pendapatan'],
    re.compile(r'^pelanggan eksternal|^external customers?|^(pendapatan|penjualan)\s+(konsolidasi|bersih|neto)\b|^net (revenues?|sales)\b|^sales\s*$'),
    re.compile(r'^(pendapatan|penjualan)\s*$|^(pendapatan|penjualan)\b'),
)


def _baris_pendapatan(blok, minimal=3):
    """(indeks, sel angka, label) baris pendapatan segmen dengan >= minimal angka; pola yang lebih spesifik didahulukan."""
    for pola in _POLA_PENDAPATAN:
        for i, b in enumerate(blok):
            cs = sel_baris(b)
            ac = [c for c in cs if c[3] is not None]
            lab = _label_baris(cs).lower()
            if len(ac) >= minimal and pola.search(lab):
                return i, ac, lab
    return None



def _nama_garis_miring(header, n, pusat=None):
    """Header dua bahasa 'Indonesia/ English': nama = sel yang berakhir '/' beserta sel di atasnya yang rata kiri (+-3).
    Tidak bergantung pada posisi kolom angka (header PDF sering bergeser). None bila jumlahnya bukan n."""
    baris = [sel_baris(b) for b in header]
    akhir = []
    for i, cs in enumerate(baris):
        for s, e, t, v in cs:
            if v is None and t.rstrip().endswith('/'):
                bagian, kiri = [t.rstrip().rstrip('/').strip()], s
                for l in range(i - 1, -1, -1):
                    cocok = next((c for c in baris[l] if c[3] is None and abs(c[0] - kiri) <= 6 and not c[2].rstrip().endswith('/')
                                  and c[2] not in ('Rp', 'US$', 'USD')), None)
                    if not cocok:
                        break
                    bagian.insert(0, cocok[2].strip())
                    kiri = cocok[0]
                akhir.append((s, ' '.join(bagian), (s + e) / 2))
    if len(akhir) != n:
        return None
    akhir.sort()
    if pusat and len(pusat) > 1:        # nama '/' paling kanan harus berada dekat kolom angka paling kanan; bila tidak, kolom 'Total' tanpa '/'
        lebar = min(pusat[i + 1] - pusat[i] for i in range(len(pusat) - 1))     # dan terjemahan Inggris ikut terhitung -> pakai posisi
        if abs(akhir[-1][2] - pusat[-1]) > lebar * 1.25:
            return None
    return [nm for _, nm, _c in akhir]


def _nama_kolom(header, pusat, longgar=1.2):
    """Nama tiap kolom angka dari header berlapis (bagian Indonesia sebelum '/'). Sel header dipetakan ke kolom terdekat dalam batas
    `longgar` x lebar kolom; bila ada kolom tanpa nama, pemetaan diulang dengan batas yang lebih longgar."""
    lebar = min(pusat[i + 1] - pusat[i] for i in range(len(pusat) - 1)) if len(pusat) > 1 else 20
    for batas in (longgar, 2.5):
        teks = [[] for _ in pusat]
        for b in header:
            for s, e, t, v in sel_baris(b):
                if v is not None or t in ('Rp', 'US$', 'USD') or _RE_TGL.search(t):
                    continue
                c = (s + e) / 2
                j = min(range(len(pusat)), key=lambda i: abs(pusat[i] - c))
                if abs(pusat[j] - c) > lebar * batas + 6:
                    continue
                teks[j].append(t)
        nama = []
        for ts in teks:
            gabung = ' '.join(ts).strip()
            nama.append(re.split(r'\s*/\s*', gabung)[0].strip() or gabung)
        if all(nama):
            break
    return nama


def _angka_tersebar(baris, k, n):
    """n angka untuk baris metrik yang labelnya di baris ke-k; angka bisa tersebar di baris k..k+2."""
    angka = []
    for j in range(k, min(k + 3, len(baris))):
        angka += _angka_baris(sel_baris(baris[j]))
        if len(angka) >= n:
            break
    return angka[:n] if len(angka) == n else None


def _parse_kolom(blok):
    """Tabel dengan kolom per segmen. None bila tidak ada baris pendapatan dengan >= 3 angka."""
    ketemu = _baris_pendapatan(blok)
    if ketemu is None:
        return None
    k, angka_cs, label = ketemu
    n = len(angka_cs)
    pusat = [(c[0] + c[1]) / 2 for c in angka_cs]
    header = [x for x in blok[:k] if not _RE_TGL.search(x)]
    nama = _nama_garis_miring(header, n, pusat) or _nama_kolom(header, pusat)
    if any(not x for x in nama):
        return None
    metrik = {'pendapatan': _angka_tersebar(blok, k, n)}
    if metrik['pendapatan'] is None:
        return None
    for kunci, pola in _METRIK.items():
        if kunci == 'pendapatan':
            continue
        for j, bj in enumerate(blok):
            if pola.search(_label_baris(sel_baris(bj)).lower()):
                a = _angka_tersebar(blok, j, n)
                if a is not None:
                    metrik[kunci] = a
                    break
    if 'pendapatan' not in metrik:
        return None
    segmen, konsol, elim = [], {}, 0.0
    for i, nm in enumerate(nama):
        if re.search(r'elimin', nm, re.I):
            elim += metrik['pendapatan'][i]
        if _RE_BUKAN_SEGMEN.search(nm):
            if _RE_KOLOM_TOTAL.search(nm):
                konsol = {kk: v[i] for kk, v in metrik.items()}
            continue
        segmen.append({'nama': nm, **{kk: v[i] for kk, v in metrik.items()}})
    return {'jenis': 'geografi' if re.search(r'ekstern|external', label) and not re.search(r'pelanggan', label) else 'produk',
            'segmen': segmen, 'konsolidasi': konsol, 'kolom': nama, 'eliminasi': elim}


def _parse_baris(baris):
    """Blok 'Aset segmen' / 'Liabilitas segmen' / 'Pendapatan segmen & Laba segmen' dengan baris per segmen.
    Mengembalikan ({nama: {aset, liabilitas, pendapatan, laba}}, {pendapatan?, aset?} baris Konsolidasian)."""
    out, konsol = {}, {}
    i = 0
    while i < len(baris):
        cs = sel_baris(baris[i])
        awal = (cs[0][2] if cs else '').strip().lower()
        if awal in ('aset segmen', 'liabilitas segmen') and not _angka_baris(cs):
            kunci = 'aset' if awal.startswith('aset') else 'liabilitas'
            i += 1
            while i < len(baris):
                c2 = sel_baris(baris[i])
                lab, ang = _label_baris(c2), _angka_baris(c2)
                if re.match(r'(?i)total\b', lab):
                    for x in baris[i + 1:i + 5]:        # Konsolidasian ada setelah Total / Eliminasi / Aset tidak dialokasikan
                        cx = sel_baris(x)
                        if cx and re.match(r'(?i)konsolid', cx[0][2]) and _angka_baris(cx):
                            konsol[kunci] = _angka_baris(cx)[0]
                    break
                if c2 and ang and c2[0][3] is None:
                    out.setdefault(c2[0][2], {})[kunci] = ang[0]
                i += 1
        elif awal.rstrip('/ ') == 'pendapatan segmen' and not _angka_baris(cs):
            ada_laba = 'laba' in ' '.join(baris[i:i + 5]).lower()
            i += 1
            while i < len(baris):
                c2 = sel_baris(baris[i])
                lab, ang = _label_baris(c2), _angka_baris(c2)
                if re.match(r'(?i)total\b', lab):
                    for x in baris[i + 1:i + 4]:        # baris Konsolidasian ada setelah Total / Eliminasi
                        cx = sel_baris(x)
                        if cx and re.match(r'(?i)konsolid', cx[0][2]) and _angka_baris(cx):
                            konsol['pendapatan'] = _angka_baris(cx)[0]
                    break
                if c2 and len(ang) >= 2 and c2[0][3] is None:
                    d = out.setdefault(c2[0][2], {})
                    if 'pendapatan' in d:       # tabel lain dengan nama segmen sama: jangan menimpa
                        i += 1
                        continue
                    d['pendapatan'] = ang[0]
                    if ada_laba and len(ang) >= 3:
                        d['laba'] = ang[2]
                i += 1
        i += 1
    return out, konsol


def _pisah_kurung(b):
    """'(10,432,827) (8,948,929)' -> dua sel (angka negatif berurutan hanya dipisah satu spasi)."""
    return re.sub(r'\)[ ](?=\()', ')  ', b)


def _parse_geo_metrik(baris):
    """Tabel dengan baris per wilayah/segmen dan kolom metrik x periode (mis. 'Pendapatan bersih | Laba bruto | Laba | Total aset',
    tiap metrik dua periode). Angka periode berjalan = angka pertama tiap metrik. None bila bentuknya bukan itu."""
    teks = '\n'.join(baris)
    for i, b in enumerate(baris):
        cs = sel_baris(_pisah_kurung(rapikan(b)))
        nama = sorted((c[0], c[2].rstrip().rstrip('/').strip()) for c in cs if c[3] is None and c[2].rstrip().endswith('/'))
        if len(nama) < 3 or not any(re.search(r'(?i)pendapatan|penjualan|revenue|sales', x) for _, x in nama):
            continue
        m = len(nama)
        kolom = []
        for l in range(i - 1, max(i - 3, -1), -1):         # nama metrik bisa dua baris ('Laba tahun / berjalan/')
            pass
        rows = []
        for b2 in baris[i + 1:i + 60]:
            c2 = sel_baris(_pisah_kurung(rapikan(b2)))
            ang = [c[3] for c in c2 if c[3] is not None]
            lab = ''
            if c2 and c2[0][3] is None:
                lab = c2[0][2].strip()
            if len(ang) >= m * 2 and len(ang) % m == 0:
                rows.append((lab, ang))
            elif rows and b2.strip() and not ang and not rows[-1][0].endswith('lainnya') and len(rows) >= 3 and re.match(r'(?i)^\s*(catatan|pt\s)', b2):
                break
        if len(rows) < 2:
            continue
        k = len(rows[0][1])
        rows = [r for r in rows if len(r[1]) == k]
        p = k // m
        idx = {}
        for j, (_, x) in enumerate(nama):
            xl = x.lower()
            if re.search(r'pendapatan|penjualan|revenue|sales', xl) and 'pendapatan' not in idx:
                idx['pendapatan'] = j * p
            elif re.search(r'total aset|segment assets|^aset', xl):
                idx['aset'] = j * p
            elif re.search(r'laba (tahun|periode|bersih|usaha)|profit (for|from)|net income', xl):
                idx['laba'] = j * p
        if 'pendapatan' not in idx:
            continue
        pertama_total = next((n for n, r in enumerate(rows) if not r[0]), None)
        if pertama_total is None or pertama_total == 0:
            continue
        segmen = [r for r in rows[:pertama_total] if not _RE_BUKAN_SEGMEN.search(r[0])]
        penyesuai = rows[pertama_total + 1:]
        akhir = [r for r in penyesuai if not r[0]]
        konsol_baris = akhir[-1] if akhir else None
        jumlah = rows[pertama_total]
        lainnya = [r for r in penyesuai if r[0]]
        out_seg = []
        for lab, ang in segmen:
            d = {'nama': lab}
            for kk, ix in idx.items():
                d[kk] = ang[ix]
            out_seg.append(d)
        konsol = {kk: konsol_baris[1][ix] for kk, ix in idx.items()} if konsol_baris else {}
        cocok = None
        if konsol_baris:
            tot = jumlah[1][idx['pendapatan']] + sum(r[1][idx['pendapatan']] for r in lainnya)
            cocok = abs(tot - konsol['pendapatan']) <= abs(konsol['pendapatan']) * 0.005 + 2
        wilayah = bool(re.search(r'(?i)geograf|wilayah|region|area', teks))
        return {'jenis': 'geografi' if wilayah else 'produk', 'segmen': out_seg, 'konsolidasi': konsol, 'cocok': cocok}
    return None


def parse_segmen(teks):
    """Hasil: {'mata_uang','periode','produk':[{nama,pendapatan,beban_pokok,aset,liabilitas,laba}],'geografi':[{nama,pendapatan}],
    'konsolidasi':{...},'cocok':{...},'peringatan':[]} atau None."""
    if not teks:
        return None
    baris = teks.splitlines()
    produk, geografi, konsol = [], [], {}
    elim_pend = 0.0
    dipakai = set()
    m_th = re.search(r'(?:19|20)\d\d', _periode_header(baris) or '')
    thn_utama = int(m_th.group()) if m_th else None
    for blok in _blok_tanggal(baris):          # blok pertama tiap jenis = periode berjalan
        thn_blok = [int(x) for x in re.findall(r'\b(?:19|20)\d\d\b', ' '.join(blok[:4]))]
        if thn_utama and thn_blok and max(thn_blok) < thn_utama:
            continue                           # blok periode pembanding (mis. 31 Desember tahun lalu) jangan dianggap periode berjalan
        r = _parse_kolom(blok)
        if not r or r['jenis'] in dipakai:
            continue
        dipakai.add(r['jenis'])
        if r['jenis'] == 'geografi':
            geografi = [{'nama': s['nama'], 'pendapatan': s.get('pendapatan')} for s in r['segmen']]
        else:
            produk, konsol, elim_pend = r['segmen'], r['konsolidasi'], r.get('eliminasi', 0.0)
    if not produk:
        peta, konsol = _parse_baris(baris)
        produk = [{'nama': nm, **d} for nm, d in peta.items() if not _RE_BUKAN_SEGMEN.search(nm)]
    cocok_geo = None
    if not produk and not geografi:
        g = _parse_geo_metrik(baris)
        if g:
            cocok_geo = g['cocok']
            konsol = g['konsolidasi']
            if g['jenis'] == 'geografi':
                geografi = [{'nama': x['nama'], 'pendapatan': x.get('pendapatan')} for x in g['segmen']]
                produk = []
            else:
                produk = g['segmen']
    if not produk and not geografi:
        return None
    cocok = {}
    if cocok_geo is not None:
        cocok['pendapatan'] = cocok_geo
    if produk and konsol.get('pendapatan') is not None and cocok_geo is None:
        s = sum((p.get('pendapatan') or 0.0) for p in produk)
        cocok['pendapatan'] = (abs(s - konsol['pendapatan']) <= abs(konsol['pendapatan']) * 0.02
                               or abs(s + elim_pend - konsol['pendapatan']) <= abs(konsol['pendapatan']) * 0.005)
    return {'mata_uang': _mu_pelapor(teks), 'periode': _periode_header(baris), 'produk': produk, 'geografi': geografi,
            'konsolidasi': konsol, 'cocok': cocok, 'peringatan': []}


SATUAN_PDF = (1, 1000, 1000000, 1000000000)


def cari_satuan(konsolidasi, nilai_laporan, skala):
    """Tentukan satuan angka yang tercetak di PDF (1 = penuh, 1000 = ribuan, 1e6 = jutaan, 1e9 = miliaran).

    konsolidasi: {'pendapatan','aset'} dari PDF (apa adanya); nilai_laporan: angka yang sama di database (dalam skala
    laporan); skala: LaporanKeuangan.skala. Satuan dipilih bila angka PDF x satuan sebanding (0,9-1,1x) dengan
    angka database x skala; satuan terkecil yang cocok dipakai.
    Hasil: (satuan atau None, [(kunci, rasio_pada_satuan_terpilih)]). Bila tak ada yang cocok, rasio dihitung pada satuan penuh."""
    dasar = []
    for kunci, nilai in nilai_laporan.items():
        if konsolidasi.get(kunci) and nilai:
            dasar.append((kunci, abs(float(konsolidasi[kunci])) / (abs(float(nilai)) * float(skala))))
    for u in SATUAN_PDF:
        if any(0.9 <= r * u <= 1.1 for _, r in dasar):
            return u, [(k, r * u) for k, r in dasar]
    return None, dasar


def ke_breakdown(h, skala=1):
    """Hasil parse_segmen -> baris Breakdown [{item, kategori, nama, nominal, negara}] dalam skala laporan induk.
    COGS disimpan positif (selaras Breakdown lain)."""
    if not h:
        return []
    out = []
    for p in h['produk']:
        for item, kunci in (('PENJUALAN', 'pendapatan'), ('COGS', 'beban_pokok'), ('ASET', 'aset'), ('LIABILITAS', 'liabilitas')):
            v = p.get(kunci)
            if v:
                out.append({'item': item, 'kategori': 'PRODUK', 'nama': p['nama'][:200], 'nominal': abs(v) / skala, 'negara': None})
    for g in h['geografi']:
        if g.get('pendapatan'):
            out.append({'item': 'PENJUALAN', 'kategori': 'GEOGRAFI', 'nama': g['nama'][:200],
                        'nominal': abs(g['pendapatan']) / skala, 'negara': None})
    return out
