"""Pembaca PDF laporan keuangan (catatan atas laporan keuangan), surat penjelasan, dan laporan tahunan.

Modul murni (tanpa Django) agar mudah diuji. Teks diambil dengan `pdftotext -layout` (poppler) per halaman; bila tidak ada,
dipakai pdfplumber. Dokumen IDX bersifat dwibahasa (kolom kiri Indonesia, kanan Inggris); bila sebuah halaman jelas dua kolom,
teks dipecah menjadi `teks_id` dan `teks_en`, selain itu hanya `teks` (hasil layout apa adanya, paling setia untuk tabel).
"""
import hashlib
import re
import shutil
import subprocess
from collections import Counter
from datetime import date

class GagalBacaPdf(Exception):
    pass


# ---------------------------------------------------------------- pengambilan teks
def hash_berkas(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for blok in iter(lambda: f.read(1 << 20), b''):
            h.update(blok)
    return h.hexdigest()


def baca_halaman(path):
    """Daftar teks per halaman (layout dipertahankan)."""
    if shutil.which('pdftotext'):
        r = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode == 0 and r.stdout.strip():
            h = r.stdout.split('\f')
            if h and not h[-1].strip():
                h = h[:-1]
            return h
    try:
        import pdfplumber
    except ImportError as e:
        raise GagalBacaPdf("Pembaca PDF belum tersedia. Pasang poppler (pdftotext) atau: pip install pdfplumber") from e
    with pdfplumber.open(path) as pdf:
        return [_layout_kata(p) for p in pdf.pages]


def _layout_kata(page, lebar_char=4.3):
    """Teks satu halaman dengan posisi kolom dipertahankan (mirip `pdftotext -layout`). Dibangun dari karakter (bukan kata)
    karena sebagian tabel PDF membuat extract_words memecah kata per huruf: spasi eksplisit dipakai apa adanya, celah besar
    (antar-kolom/tabel) diisi spasi sampai kolomnya (min. 3 spasi), celah kecil tanpa spasi eksplisit = satu spasi."""
    cs = [c for c in page.chars if c.get('text') is not None]
    baris = []
    for c in sorted(cs, key=lambda c: (c['top'], c['x0'])):
        if baris and abs(baris[-1][0] - c['top']) <= 2.5:
            baris[-1][1].append(c)
        else:
            baris.append([c['top'], [c]])
    keluar, atas_lalu = [], None
    for atas, kar in baris:
        if atas_lalu is not None and atas - atas_lalu > 16:
            keluar.append('')                          # celah vertikal = baris kosong
        atas_lalu = atas
        s, x_lalu, ada_spasi = '', None, False
        for c in sorted(kar, key=lambda c: c['x0']):
            ukuran = c.get('size') or 8
            if c['text'].strip() == '':
                ada_spasi = True
                continue
            if x_lalu is None:
                s += ' ' * int(c['x0'] / lebar_char)
            else:
                celah = c['x0'] - x_lalu                      # jarak antar-huruf TERLIHAT (spasi eksplisit diabaikan)
                if celah > 1.5 * ukuran:
                    s = s.rstrip() + ' ' * max(3, int(c['x0'] / lebar_char) - len(s.rstrip()))
                elif (ada_spasi or celah > 0.35 * ukuran) and s and not s.endswith(' '):
                    s += ' '
            ada_spasi = False
            s += c['text']
            x_lalu = c['x1']
        keluar.append(s.rstrip())
    return '\n'.join(keluar)


# ---------------------------------------------------------------- pengenalan emiten & periode
_BULAN = {'januari': 1, 'februari': 2, 'maret': 3, 'april': 4, 'mei': 5, 'juni': 6, 'juli': 7, 'agustus': 8,
          'september': 9, 'oktober': 10, 'november': 11, 'desember': 12,
          'january': 1, 'february': 2, 'march': 3, 'may': 5, 'june': 6, 'july': 7, 'august': 8,
          'october': 10, 'december': 12}
_NAMA_BLN = '|'.join(sorted(_BULAN, key=len, reverse=True))
_TGL_ID = re.compile(rf'\b(\d{{1,2}})\s+({_NAMA_BLN})\s+(\d{{4}})', re.I)
_TGL_EN = re.compile(rf'\b({_NAMA_BLN})\s+(\d{{1,2}}),?\s+(\d{{4}})', re.I)
_PERIODE_BLN = {3: 'Q1', 6: 'Q2', 9: 'Q3', 12: 'Q4'}


def _tgl(d, b, y):
    try:
        return date(int(y), _BULAN[b.lower()], int(d))
    except (KeyError, ValueError):
        return None


def kenali_periode(teks):
    """(tanggal_akhir_periode, 'Q1'..'Q4') dari awal dokumen; (None, None) bila tidak terbaca.
    Mengutamakan tanggal setelah kata 'berakhir/ending/ended/pada tanggal/as of'."""
    awal = teks[:6000]
    kandidat = []
    for m in re.finditer(r'(berakhir|ending|ended|pada tanggal|as of|per)\D{0,40}', awal, re.I):
        potong = awal[m.start():m.end() + 40]
        a = _TGL_ID.search(potong)
        if a:
            kandidat.append(_tgl(a.group(1), a.group(2), a.group(3)))
        b = _TGL_EN.search(potong)
        if b:
            kandidat.append(_tgl(b.group(2), b.group(1), b.group(3)))
    kandidat += [_tgl(m.group(1), m.group(2), m.group(3)) for m in _TGL_ID.finditer(awal)]
    for d in kandidat:
        if d and d.month in _PERIODE_BLN:
            return d, _PERIODE_BLN[d.month]
    return None, None


def norm_nama(s):
    s = re.sub(r'\b(pt|tbk|persero|dan entitas anak|and its subsidiaries|entitas anak)\b', ' ', s.lower())
    return re.sub(r'[^a-z0-9]', '', s)


def kenali_emiten(teks, daftar):
    """daftar = [(kode, nama)]; kode emiten yang namanya muncul di awal dokumen (kecocokan terpanjang). None bila tidak ada."""
    awal = norm_nama(teks[:5000])
    terbaik, panjang = None, 0
    for kode, nama in daftar:
        n = norm_nama(nama or '')
        if len(n) >= 4 and n in awal and len(n) > panjang:
            terbaik, panjang = kode, len(n)
    return terbaik


# ---------------------------------------------------------------- pembersihan & pemecahan kolom
def _bentuk_baris(l):
    return re.sub(r'\d', '#', l.strip())


def baris_berulang(halaman):
    """Header/footer yang berulang di banyak halaman (angka dinormalisasi) -> himpunan bentuk baris."""
    n = len(halaman)
    if n < 6:
        return set()
    c = Counter()
    for p in halaman:
        c.update({_bentuk_baris(l) for l in p.split('\n') if l.strip() and len(l.strip()) < 140})
    batas = max(5, int(0.3 * n))
    return {b for b, k in c.items() if k >= batas and len(b) > 3}


def bersihkan(halaman_teks, berulang):
    out = [l.rstrip() for l in halaman_teks.split('\n') if _bentuk_baris(l) not in berulang]
    return '\n'.join(out).strip('\n')


def pisah_dua_kolom(teks):
    """(kiri, kanan) bila halaman jelas dua kolom; selain itu None. Kolom kanan dimulai di posisi yang sama pada banyak baris."""
    baris = [l for l in teks.split('\n') if l.strip()]
    if len(baris) < 8:
        return None
    posisi = []
    for l in baris:
        m = None
        for m in re.finditer(r'\S\s{3,}(?=\S)', l):
            pass
        # kandidat: setiap celah >= 3 spasi
        posisi.append([x.end() for x in re.finditer(r'\S\s{3,}(?=\S)', l)])
    hitung = Counter(p for ps in posisi for p in ps)
    if not hitung:
        return None
    kol, _ = hitung.most_common(1)[0]
    dekat = sum(1 for ps in posisi if any(abs(p - kol) <= 2 for p in ps))
    if kol < 25 or dekat < 0.45 * len(baris):
        return None
    # talang (3 spasi tepat sebelum kolom kanan) harus bersih di hampir semua baris yang melewatinya
    panjang = [l for l in baris if len(l.rstrip()) > kol]
    if len(panjang) < 0.3 * len(baris):
        return None
    bersih = sum(1 for l in panjang if l[kol - 3:kol].strip() == '')
    if bersih < 0.95 * len(panjang):
        return None
    # tabel angka: banyak baris berakhir dengan angka bukan dua kolom naratif
    angka = sum(1 for l in baris if re.search(r'\d[\d.,)]*\s*$', l) and len(re.findall(r'\d[\d.,]{2,}', l)) >= 2)
    if angka > 0.35 * len(baris):
        return None
    kiri, kanan = [], []
    for l in teks.split('\n'):
        kiri.append(l[:kol].rstrip())
        kanan.append(l[kol:].strip())
    return '\n'.join(kiri).strip(), '\n'.join(kanan).strip()


# ---------------------------------------------------------------- catatan atas laporan keuangan
_RE_JUDUL = re.compile(r'^\s{0,40}(\d{1,2})\s?\.\s{1,}(\S.{2,70}?)\s{3,}(\d(?:\s?\d)?)\s?\.\s{1,}(\S.{2,90})\s*$')
_RE_JUDUL_LONGGAR = r'^\s{0,40}%d\.\s{1,}\S'
_SAMBUNG = re.compile(r'(dan|dengan|untuk|yang|pada|atas|dari|dalam|and|of|for|with|in|on|to|the|-|,|&)$', re.I)
_RE_PECAH2 = re.compile(r'^\s{0,12}(\S.{1,70}?)\s{3,}(\S.{1,90})\s*$')


def _rapat(s):
    return re.sub(r'\s+', ' ', s).strip()


_RE_KALIMAT = re.compile(r'^(meng|meny|men|mem|menge)\w{3,}$', re.I)


_RE_KATA_KALIMAT = re.compile(r'\b(telah|adalah|akan|harus|dapat|merupakan|apabila|jika|has|have|is|are|will|must|shall|should)\b', re.I)


def judul_wajar(id_):
    """Judul catatan berupa frasa benda ('Kas dan Setara Kas'), bukan kalimat/langkah kebijakan ('Menentukan harga transaksi, setelah ...',
    'Pelanggan telah menerima barang.'). Judul tidak berakhir titik dan tidak memuat kata kerja bantu kalimat."""
    t = id_.strip()
    kata = t.split()
    if len(kata) >= 3 and _RE_KALIMAT.match(kata[0]) and kata[1][:1].islower():
        return False
    if t.endswith('.') and len(kata) >= 3:
        return False
    if len(kata) >= 3 and _RE_KATA_KALIMAT.search(' '.join(kata[1:3])) and _rasio_besar(t) < 0.7:
        return False       # 'Pelanggan telah menerima ...' (subjek + kata kerja bantu), bukan '... yang Telah Ditentukan Penggunaannya'
    return True


def _rasio_besar(t):
    """Bagian huruf yang kapital (judul catatan IDX umumnya KAPITAL SEMUA)."""
    h = [c for c in t if c.isalpha()]
    return sum(1 for c in h if c.isupper()) / len(h) if h else 0.0


def temukan_catatan(halaman):
    """Daftar judul catatan: [{nomor, judul_id, judul_en, idx_halaman (0-based), idx_baris}] berurutan naik.
    Judul dikenali dari baris 'N.  Judul Indonesia   N.  English title' (kolom ganda); nomor harus berurutan (loncat <= 3);
    judul yang tidak terbaca pola ketatnya dicari lagi dengan pola longgar di antara dua judul yang ditemukan."""
    ketat = []
    for ip, p in enumerate(halaman):
        baris = p.split('\n')
        for il, l in enumerate(baris):
            m = _RE_JUDUL.match(l)
            if not m:
                continue
            id_, en = m.group(2), m.group(4)
            if not judul_wajar(id_):
                continue
            kol = m.start(3)
            j = il + 1
            while j < len(baris) and j <= il + 2 and (_SAMBUNG.search(id_.strip()) or _SAMBUNG.search(en.strip())):
                if not baris[j].strip() or re.match(r'^\s{0,40}\d{1,2}\.\s', baris[j]):
                    break
                kiri, kanan = baris[j][:kol].strip(), baris[j][kol:].strip()
                if not kiri and not kanan:
                    break
                id_ += ' ' + kiri
                en += ' ' + kanan
                j += 1
            ketat.append((int(m.group(1)), _rapat(id_), _rapat(en), ip, il))
    # Bila hampir semua judul dokumen KAPITAL, judul huruf kecil/campuran (butir daftar bernomor di dalam kebijakan akuntansi,
    # mis. '3. Pelanggan telah menerima barang') ditolak agar tidak menggeser nomor catatan yang sebenarnya.
    besar = [k for k in ketat if sum(c.isalpha() for c in k[1]) >= 6]
    if besar and sum(1 for k in besar if _rasio_besar(k[1]) >= 0.7) / len(besar) >= 0.6:
        ketat = [k for k in ketat if _rasio_besar(k[1]) >= 0.7]
    hasil, terakhir = [], 0
    for nomor, id_, en, ip, il in ketat:
        if terakhir < nomor <= terakhir + 3 and (not hasil or (ip, il) > (hasil[-1]['idx_halaman'], hasil[-1]['idx_baris'])):
            hasil.append({'nomor': nomor, 'judul_id': id_, 'judul_en': en, 'idx_halaman': ip, 'idx_baris': il})
            terakhir = nomor
    # isi nomor yang terlewat (judul tidak terbaca pola ketat)
    penuh = []
    for i, h in enumerate(hasil):
        if i:
            sebelum = hasil[i - 1]
            for n in range(sebelum['nomor'] + 1, h['nomor']):
                g = _cari_longgar(halaman, n, (sebelum['idx_halaman'], sebelum['idx_baris']), (h['idx_halaman'], h['idx_baris']))
                if g:
                    penuh.append(g)
        penuh.append(h)
    penuh.sort(key=lambda x: (x['idx_halaman'], x['idx_baris']))
    return penuh


def _cari_longgar(halaman, n, awal, akhir):
    pola = re.compile(_RE_JUDUL_LONGGAR % n)
    for ip in range(awal[0], akhir[0] + 1):
        baris = halaman[ip].split('\n')
        for il, l in enumerate(baris):
            if (ip, il) <= awal or (ip, il) >= akhir:
                continue
            if pola.match(l):
                sisa = re.sub(r'^\d{1,2}\s?\.\s*', '', l.strip())       # buang nomor dulu: 'N.   Judul' memakai spasi lebar setelah nomor
                bagian = re.split(r'\s{3,}', sisa, maxsplit=1)
                id_ = bagian[0]
                en = re.sub(r'^\d{1,2}\s?\.\s*', '', bagian[1]) if len(bagian) > 1 else ''
                if not _rapat(id_) or not judul_wajar(_rapat(id_)):
                    continue
                return {'nomor': n, 'judul_id': _rapat(id_), 'judul_en': _rapat(en), 'idx_halaman': ip, 'idx_baris': il}
    return None


# kata kunci kategori (judul Indonesia + Inggris, huruf kecil); urutan = prioritas
KATEGORI = [
    ('kebijakan_akuntansi', ('kebijakan akuntansi', 'accounting polic', 'ikhtisar kebijakan'), False),
    ('estimasi', ('estimasi', 'estimates', 'pertimbangan', 'judgement', 'judgment'), False),
    ('kas', ('kas dan setara', 'cash and cash'), True),
    ('piutang', ('piutang', 'receivable', 'tagihan bruto', 'retensi', 'retention'), True),
    ('persediaan', ('persediaan', 'inventor'), True),
    ('pajak', ('pajak', 'tax', 'perpajakan'), True),
    ('aset_tetap', ('aset tetap', 'fixed assets', 'property, plant', 'properti pertambangan', 'mining propert', 'properti investasi', 'investment propert', 'hak guna', 'right of use', 'aset eksplorasi', 'exploration'), True),
    ('investasi', ('investasi', 'investment', 'asosiasi', 'associate', 'ventura', 'joint venture'), True),
    ('utang_usaha', ('utang usaha', 'trade payable', 'trade accounts payable'), True),
    ('utang_bank', ('pinjaman', 'loans', 'utang bank', 'bank loan', 'obligasi', 'bonds', 'sukuk', 'lembaga keuangan', 'financial institution', 'utang jangka', 'borrowings'), True),
    ('sewa', ('sewa', 'lease'), True),
    ('imbalan_kerja', ('imbalan kerja', 'employee benefit'), True),
    ('modal_ekuitas', ('modal saham', 'capital stock', 'capital shares', 'tambahan modal', 'paid-in', 'paid in', 'saldo laba', 'retained earnings', 'kepentingan non', 'non-controlling', 'noncontrolling', 'selisih transaksi'), True),
    ('dividen', ('dividen', 'dividend'), True),
    ('pendapatan_beban', ('penjualan', 'sales', 'pendapatan usaha', 'revenues', 'beban pokok', 'cost of', 'beban usaha', 'operating expenses', 'beban umum', 'general and admin', 'beban keuangan', 'financial charges', 'beban bunga', 'interest and other', 'penghasilan (beban) lain', 'other income', 'amortisasi', 'laba per saham', 'earnings per share', 'profit per share'), True),
    ('segmen', ('segmen', 'segment'), True),
    ('pihak_berelasi', ('pihak berelasi', 'related part'), True),
    ('risiko', ('risiko', 'risk', 'instrumen keuangan', 'financial instrument', 'nilai wajar', 'fair value'), True),
    ('kontinjensi', ('kontinjensi', 'contingenc', 'perkara hukum', 'legal', 'perjanjian penting', 'perikatan', 'commitment', 'significant agreement', 'significant contract'), True),
    ('peristiwa_setelah', ('setelah periode', 'setelah tanggal', 'after reporting', 'subsequent', 'after the reporting'), True),
    ('aset_dijual', ('dimiliki untuk dijual', 'held for sale'), True),
    ('mata_uang_asing', ('moneter', 'monetary'), True),
    ('umum', ('umum', 'general', 'informasi tambahan', 'supplement', 'tanggung jawab', 'responsib', 'standar akuntansi', 'accounting standard'), False),
]


def kategori_catatan(judul_id, judul_en=''):
    """(kategori, penting) dari kata kunci judul; ('lainnya', False) bila tak ada yang cocok."""
    t = f"{judul_id} {judul_en}".lower()
    for kat, kunci, penting in KATEGORI:
        if any(k in t for k in kunci):
            return kat, penting
    return 'lainnya', False


# ---------------------------------------------------------------- angka dalam tabel
_RE_ANGKA = re.compile(r'\(?-?\d[\d.,]*\)?%?')


def parse_angka(s):
    """'1.234.567' / '1,234,567' / '(1,234.5)' / '12,5%' -> float; None bila bukan angka. Tanda kurung = negatif."""
    t = s.strip()
    neg = t.startswith('(') and t.endswith(')') or t.startswith('-')
    t = t.strip('()-%').strip()
    if not t or not re.fullmatch(r'\d[\d.,]*', t):
        return None
    if '.' in t and ',' in t:
        desimal = ',' if t.rfind(',') > t.rfind('.') else '.'
        ribu = '.' if desimal == ',' else ','
        t = t.replace(ribu, '').replace(desimal, '.')
    elif t.count(',') + t.count('.') >= 1:
        pemisah = ',' if ',' in t else '.'
        bagian = t.split(pemisah)
        if len(bagian) > 2 or (len(bagian) == 2 and len(bagian[1]) == 3 and bagian[0] != '0' and len(bagian[0]) <= 3):
            t = ''.join(bagian)            # pemisah ribuan
        else:
            t = '.'.join(bagian)           # desimal
    try:
        v = float(t)
    except ValueError:
        return None
    return -v if neg else v


def baris_angka(teks, maks=400):
    """Baris tabel: label Indonesia, >= 1 angka, (opsional) label Inggris di kanan.
    -> [{'label', 'label_en', 'grup', 'nilai': [float...]}]; 'grup' = baris judul-kelompok terdekat di atasnya (tanpa angka)."""
    hasil, grup = [], ''
    pola = re.compile(r'^(?P<label>\S.*?[A-Za-z\)])\s{2,}(?P<angka>(?:\(?-?\d[\d.,]*\)?%?)(?:\s+\(?-?\d[\d.,]*\)?%?)*)(?:\s{2,}(?P<en>\S.*))?$')
    for l in teks.split('\n'):
        if not l.strip():
            continue
        if len(hasil) >= maks:
            break
        m = pola.match(l.strip())
        if not m:
            kiri = re.split(r'\s{3,}', l.strip())[0]
            if re.search(r'[A-Za-z]{3}', kiri) and len(kiri) < 90 and not re.search(r'\d{2,}', kiri):
                grup = _rapat(kiri)
            continue
        label = _rapat(m.group('label'))
        if re.match(r'^\d{1,2}\.\s', label):      # baris judul catatan, bukan data
            continue
        nilai = [parse_angka(x) for x in m.group('angka').split()]
        nilai = [v for v in nilai if v is not None]
        if nilai and 2 < len(label) <= 160 and re.search(r'[A-Za-z]{3}', label):
            hasil.append({'label': label, 'label_en': _rapat(m.group('en') or '')[:160], 'grup': grup[:90], 'nilai': nilai})
    return hasil


def bangun_catatan(halaman, judul):
    """Gabungkan judul-judul menjadi catatan lengkap dengan teks, rentang halaman, kolom ID/EN dan baris angka."""
    berulang = baris_berulang(halaman)
    bersih = [bersihkan(p, berulang) for p in halaman]
    # indeks baris pada teks bersih: hitung ulang lewat pencarian baris judul asli
    hasil = []
    for i, j in enumerate(judul):
        sampai = judul[i + 1] if i + 1 < len(judul) else None
        potongan, hal_akhir = [], j['idx_halaman']
        for ip in range(j['idx_halaman'], (sampai['idx_halaman'] if sampai else len(halaman) - 1) + 1):
            baris = halaman[ip].split('\n')
            a = j['idx_baris'] if ip == j['idx_halaman'] else 0
            b = sampai['idx_baris'] if sampai and ip == sampai['idx_halaman'] else len(baris)
            seg = [l.rstrip() for l in baris[a:b] if _bentuk_baris(l) not in berulang]
            if seg and any(s.strip() for s in seg):
                potongan.append((ip, '\n'.join(seg)))
                hal_akhir = ip
        teks = '\n'.join(s for _, s in potongan).strip()
        kiri, kanan, dua = [], [], 0
        for _, s in potongan:
            pk = pisah_dua_kolom(s)
            if pk:
                kiri.append(pk[0])
                kanan.append(pk[1])
                dua += 1
        kat, penting = kategori_catatan(j['judul_id'], j['judul_en'])
        hasil.append({
            'nomor': j['nomor'], 'judul_id': j['judul_id'][:300], 'judul_en': j['judul_en'][:300],
            'kategori': kat, 'penting': penting,
            'halaman_awal': j['idx_halaman'] + 1, 'halaman_akhir': hal_akhir + 1,
            'teks': teks, 'teks_id': '\n'.join(kiri).strip() if dua else '', 'teks_en': '\n'.join(kanan).strip() if dua else '',
            'baris_angka': baris_angka(teks),
        })
    return hasil, bersih


# ---------------------------------------------------------------- surat penjelasan
def apakah_surat(halaman):
    """Surat/pengumuman pendek (<= 5 halaman) yang memuat 'Perihal' atau 'Subject'."""
    if len(halaman) > 5:
        return False
    t = '\n'.join(halaman[:2])
    return bool(re.search(r'\b(Perihal|Subject)\b\s*:', t))


def perihal_surat(teks):
    """Perihal (kolom Indonesia) surat dwibahasa: baris 'Perihal : ...   Subject : ...' dan lanjutannya sampai baris kosong,
    dipotong di kolom tempat 'Subject' dimulai; bila tidak dwikolom, teks setelah 'Perihal :' apa adanya."""
    baris = teks.split('\n')
    for i, l in enumerate(baris):
        m = re.search(r'Perihal\s*:', l)
        if not m:
            continue
        kol = l.find('Subject')
        bagian, j = [], i
        while j < len(baris) and baris[j].strip() and j < i + 8:
            potong = baris[j][:kol] if kol > 0 else baris[j]
            bagian.append(potong.split(':', 1)[1] if j == i and ':' in potong else potong)
            j += 1
        return _rapat(' '.join(bagian))[:300]
    return ''


# ---------------------------------------------------------------- laporan tahunan
BAB_UMUM = [
    ('ikhtisar_kinerja', r'ikhtisar kinerja|performance highlights?'),
    ('laporan_manajemen', r'laporan manajemen|management report'),
    ('profil_perusahaan', r'profil perusahaan|company profile'),
    ('analisis_manajemen', r'analisis dan pembahasan manajemen|management discussion and analysis'),
    ('tata_kelola', r'tata kelola perusahaan|corporate governance'),
    ('keberlanjutan', r'tanggung jawab sosial|keberlanjutan|sustainability|corporate social responsibility'),
    ('laporan_keuangan', r'laporan keuangan|financial statements'),
]


def bab_halaman(halaman):
    """Label bab per halaman laporan tahunan. Halaman pembatas bab = halaman hampir kosong yang diawali '01'..'09';
    judul bab dicocokkan dengan BAB_UMUM; halaman sebelum bab pertama berlabel 'pembukaan'."""
    label, saat_ini = [], 'pembukaan'
    for p in halaman:
        baris = [l.strip() for l in p.split('\n') if l.strip()]
        if 1 <= len(baris) <= 7 and re.fullmatch(r'0\d', baris[0]):
            judul = ' '.join(baris[1:]).lower()
            saat_ini = next((k for k, pola in BAB_UMUM if re.search(pola, judul)), f'bab_{baris[0]}')
        label.append(saat_ini)
    return label


# ---------------------------------------------------------------- OCR halaman hasil pindai (opsional)
def halaman_tanpa_teks(halaman, min_huruf=40):
    """Nomor halaman (1-based) yang hampir tanpa teks: umumnya gambar/hasil pindai (mis. surat pernyataan direksi bertanda tangan)."""
    return [i + 1 for i, p in enumerate(halaman) if len(re.sub(r'\s', '', p)) < min_huruf]


def mesin_ocr():
    """Nama mesin OCR yang tersedia ('rapidocr' | 'tesseract') atau None. Keduanya opsional:
       pip install rapidocr-onnxruntime   (tanpa program tambahan)   atau pasang Tesseract-OCR."""
    try:
        import rapidocr_onnxruntime  # noqa: F401
        return 'rapidocr'
    except ImportError:
        pass
    if shutil.which('tesseract'):
        return 'tesseract'
    return None


def ocr_halaman(path, nomor, mesin=None, resolusi=200):
    """OCR halaman PDF tertentu (daftar nomor 1-based) -> {nomor: teks}. Tidak melempar bila mesin tidak ada (kembali {})."""
    mesin = mesin or mesin_ocr()
    if not mesin or not nomor:
        return {}
    import tempfile
    import os
    try:
        import pdfplumber
    except ImportError:
        return {}
    hasil = {}
    with pdfplumber.open(path) as pdf:
        for n in nomor:
            if not 1 <= n <= len(pdf.pages):
                continue
            img = pdf.pages[n - 1].to_image(resolution=resolusi).original
            if mesin == 'rapidocr':
                import numpy as np
                from rapidocr_onnxruntime import RapidOCR
                if '_rapid' not in globals():
                    globals()['_rapid'] = RapidOCR()
                res, _ = globals()['_rapid'](np.array(img.convert('RGB')))
                baris = {}
                for kotak, teks, _skor in (res or []):
                    baris.setdefault(round(min(p[1] for p in kotak) / 12), []).append((min(p[0] for p in kotak), teks))
                hasil[n] = '\n'.join(' '.join(t for _, t in sorted(v)) for _, v in sorted(baris.items()))
            else:
                with tempfile.TemporaryDirectory() as d:
                    f = os.path.join(d, 'h.png')
                    img.save(f)
                    bahasa = 'ind+eng' if 'ind' in subprocess.run(['tesseract', '--list-langs'], capture_output=True, text=True).stdout.split() else 'eng'
                    r = subprocess.run(['tesseract', f, '-', '-l', bahasa, '--psm', '6'], capture_output=True, text=True, encoding='utf-8', errors='replace')
                    hasil[n] = r.stdout.strip()
    return hasil


# ---------------------------------------------------------------- satu pintu
def urai_dokumen(path, daftar_emiten, jenis_folder='laporan_keuangan', kode_paksa=None, ocr=True):
    """Baca satu PDF -> dict siap simpan:
      jenis ('laporan_keuangan' | 'surat' | 'annual_report'), kode, tanggal_periode, periode, tahun, judul,
      halaman (teks per halaman bersih), bab (hanya annual report), catatan (hanya laporan_keuangan), hash, jumlah_halaman."""
    halaman = baca_halaman(path)
    if not halaman:
        raise GagalBacaPdf("PDF kosong / tidak ada teks (mungkin hasil pindai; belum didukung).")
    kosong = halaman_tanpa_teks(halaman)
    ocr_ok = []
    if kosong and ocr:
        for n, t in ocr_halaman(path, kosong).items():
            if len(t.strip()) >= 20:
                halaman[n - 1] = '[Halaman hasil pindai - teks dari OCR, mungkin ada salah baca]\n' + t
                ocr_ok.append(n)
    teks_awal = '\n'.join(halaman[:3])
    if sum(len(p.strip()) for p in halaman[:10]) < 200:
        raise GagalBacaPdf("PDF tampaknya hasil pindai (tanpa lapisan teks); belum didukung.")
    kode = kode_paksa or kenali_emiten(teks_awal, daftar_emiten)
    tgl, periode = kenali_periode(teks_awal)
    out = {'hash': hash_berkas(path), 'jumlah_halaman': len(halaman), 'halaman_ocr': ocr_ok,
           'halaman_kosong': [n for n in kosong if n not in ocr_ok], 'kode': kode, 'tanggal_periode': tgl, 'periode': periode,
           'tahun': tgl.year if tgl else None, 'catatan': [], 'bab': [], 'judul': ''}
    if apakah_surat(halaman):
        out['jenis'] = 'surat'
        out['judul'] = perihal_surat(teks_awal) or 'Surat'
        out['halaman'] = [p.strip('\n') for p in halaman]
    elif jenis_folder == 'annual_report':
        out['jenis'] = 'annual_report'
        out['judul'] = 'Laporan Tahunan'
        out['halaman'] = [bersihkan(p, baris_berulang(halaman)) for p in halaman]
        out['bab'] = bab_halaman(halaman)
        m = re.search(r'(?:annual report|laporan tahunan)\s*(20\d\d)', teks_awal, re.I)
        out['tahun'] = int(m.group(1)) if m else (out['tahun'] or None)
        out['periode'] = 'Q4'
    else:
        out['jenis'] = 'laporan_keuangan'
        judul = temukan_catatan(halaman)
        out['catatan'], out['halaman'] = bangun_catatan(halaman, judul)
        out['judul'] = 'Laporan Keuangan'
    return out
