"""AI lokal (Ollama) untuk membaca dokumen secara TELITI, bukan kreatif. Modul murni (tanpa Django).

Prinsip anti-halusinasi:
  1. Suhu 0, top_k 1, seed tetap -> keluaran deterministik.
  2. Keluaran dipaksa berbentuk JSON sesuai skema (parameter `format` Ollama).
  3. Setiap temuan WAJIB berisi kutipan harfiah dari teks sumber + nomor halaman + angka yang disebut.
  4. Sesudah model menjawab, kutipan dan angka DIPERIKSA ulang terhadap teks sumber oleh kode (bukan oleh model).
     Temuan yang kutipannya tidak ada di halaman yang disebut, atau yang angkanya tidak ada di sumber, DIBUANG.
  5. Bila tidak ada informasi, model diminta mengembalikan daftar kosong (bukan menebak).

Konfigurasi lewat variabel lingkungan atau berkas .env di folder proyek:
  OLLAMA_URL (default http://localhost:11434), OLLAMA_MODEL (default qwen2.5:7b), OLLAMA_NUM_CTX (default 8192),
  OLLAMA_TIMEOUT detik (default 900). Model dipasang sekali dengan:  ollama pull qwen2.5:7b
"""
import difflib
import json
import os
import re
import urllib.error
import urllib.request

URL_DEFAULT = 'http://localhost:11434'
MODEL_DEFAULT = 'qwen2.5:7b'
SEED = 7


class GagalAI(Exception):
    pass


def _baca_env_berkas():
    d = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    isi = {}
    try:
        with open(os.path.join(d, '.env'), encoding='utf-8') as f:
            for l in f:
                l = l.strip()
                if l and not l.startswith('#') and '=' in l:
                    k, v = l.split('=', 1)
                    isi[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return isi


def konfigurasi():
    berkas = _baca_env_berkas()

    def ambil(k, default):
        return os.environ.get(k) or berkas.get(k) or default
    return {
        'url': ambil('OLLAMA_URL', URL_DEFAULT).rstrip('/'),
        'model': ambil('OLLAMA_MODEL', MODEL_DEFAULT),
        'num_ctx': int(ambil('OLLAMA_NUM_CTX', '8192')),
        'timeout': int(ambil('OLLAMA_TIMEOUT', '900')),
    }


# ------------------------------------------------------------------ topik analisis
# kunci -> (judul, instruksi, kategori catatan laporan keuangan, kata kunci halaman laporan tahunan)
KODE_SAJA = ('perubahan_angka', 'pelanggan_utama')     # dihitung program dari tabel, tanpa model
KUNCI_KEBIJAKAN = [
    'penyajian kembali', 'disajikan kembali', 'direklasifikasi', 'reklasifikasi', 'perubahan kebijakan akuntansi', 'perubahan estimasi',
    'perubahan metode', 'perubahan masa manfaat', 'mulai berlaku efektif', 'efektif berlaku', 'berlaku efektif', 'amendemen', 'amandemen',
    'penerapan awal', 'diterapkan lebih awal', 'dampak penerapan', 'pencabutan', 'restated', 'reclassif', 'change in accounting',
    'changes in accounting', 'effective for periods', 'early adopt', 'revised useful', 'standar baru',
]

TOPIK = {
    'perubahan_angka': ('Perubahan angka signifikan', '', [], []),
    'pelanggan_utama': ('Pelanggan utama (>=10% pendapatan)', '', [], []),
    'kebijakan': ('Perubahan kebijakan & metode pencatatan',
                  'Sebutkan PERUBAHAN kebijakan/metode akuntansi, standar baru yang mulai berlaku atau diterapkan, perubahan estimasi (mis. masa manfaat, '
                  'tarif), reklasifikasi dan penyajian kembali angka pembanding, beserta dampak/nilainya BILA tertulis. Abaikan penjelasan kebijakan '
                  'yang bersifat umum dan tidak menyebut perubahan.', [], KUNCI_KEBIJAKAN),
    'ringkasan': ('Rangkuman per catatan',
                  'Rangkum catatan ini menjadi 1 sampai 3 fakta kunci: isi/komposisi utama dan saldo terbesar, perubahan dibanding pembanding yang tertulis, '
                  'serta kondisi khusus (jaminan, pihak berelasi, sengketa, pembatasan). Satu fakta = satu kalimat setia pada teks.', [], []),
    'risiko': ('Risiko', 'Sebutkan risiko usaha atau keuangan yang DINYATAKAN SECARA EKSPLISIT di teks, beserta mitigasi/penjelasan yang tertulis.',
               ['risiko'], ['faktor risiko', 'manajemen risiko', 'profil risiko', 'risiko usaha', 'mitigasi']),
    'strategi': ('Strategi & rencana', 'Sebutkan strategi, rencana, atau target yang dinyatakan perusahaan untuk periode mendatang.',
                 [], ['strategi', 'rencana kerja', 'target', 'prospek usaha', 'proyeksi']),
    'dividen': ('Dividen', 'Sebutkan kebijakan dividen dan dividen yang diumumkan/dibayarkan (jumlah, tanggal, per saham, rasio) sesuai teks.',
                ['dividen', 'modal_ekuitas'], ['dividen', 'kebijakan dividen']),
    'utang': ('Utang & pinjaman', 'Sebutkan pinjaman/obligasi utama: kreditur, jumlah, bunga, jatuh tempo, jaminan, kewajiban keuangan (covenant) dan pelanggarannya bila ada.',
              ['utang_bank'], ['pinjaman bank', 'utang bank', 'obligasi', 'sukuk', 'covenant', 'pembiayaan']),
    'kontinjensi': ('Perkara & kontinjensi', 'Sebutkan perkara hukum, liabilitas kontinjensi, dan komitmen penting beserta nilai dan statusnya.',
                    ['kontinjensi'], ['perkara hukum', 'sengketa', 'kontinjensi', 'gugatan']),
    'pihak_berelasi': ('Pihak berelasi', 'Sebutkan transaksi dan saldo dengan pihak berelasi yang material (pihak, sifat hubungan, jumlah).',
                       ['pihak_berelasi'], ['pihak berelasi', 'transaksi afiliasi', 'benturan kepentingan']),
    'peristiwa_setelah': ('Peristiwa setelah periode', 'Sebutkan peristiwa penting setelah tanggal pelaporan beserta tanggal dan nilainya.',
                          ['peristiwa_setelah'], ['setelah periode pelaporan', 'peristiwa penting setelah']),
    'opini_audit': ('Opini auditor', 'Sebutkan opini auditor, dasar opini/pengecualian, dan hal audit utama yang tertulis.',
                    [], ['opini', 'hal audit utama', 'laporan auditor independen', 'dasar opini']),
    'capex': ('Belanja modal & ekspansi', 'Sebutkan belanja modal, investasi, akuisisi, atau divestasi beserta nilai dan periodenya.',
              ['aset_tetap', 'investasi', 'aset_dijual'], ['belanja modal', 'investasi barang modal', 'ekspansi', 'akuisisi', 'divestasi']),
    'konsentrasi': ('Konsentrasi pelanggan/pemasok', 'Sebutkan pembeli/pelanggan atau pemasok utama yang disebut dalam teks (nama, jumlah, persentase terhadap pendapatan/pembelian, ketergantungan).',
                    ['piutang', 'segmen', 'pendapatan_beban'], ['pelanggan utama', 'pemasok utama', 'ketergantungan', 'konsentrasi']),
    'surat': ('Surat penjelasan', 'Sebutkan alasan/penjelasan utama dalam surat beserta semua angka dan tanggal yang disebut.', [], []),
}

SISTEM = (
    "Anda adalah asisten pembaca dokumen keuangan yang SANGAT TELITI. Jawab hanya berdasarkan teks yang diberikan. "
    "Dilarang menebak, menyimpulkan di luar teks, menghitung sendiri, atau menambah fakta. "
    "Untuk setiap temuan wajib sertakan: 'pernyataan' (ringkas, setia pada teks), 'kutipan' (salinan HARFIAH dari teks, 40-300 karakter, "
    "tanpa mengubah satu kata pun), 'halaman' (nomor dari penanda [HALAMAN n] tempat kutipan berada), dan 'angka' "
    "(angka persis seperti tertulis di kutipan; kosongkan bila tidak ada). "
    "Aturan kutipan: salin (copy-paste) SATU kalimat utuh persis dari teks sumber; jangan merangkum, menerjemahkan, menggabung dua tempat, "
    "atau memakai '...'. Setiap temuan harus FAKTA SPESIFIK (nama pihak, jumlah, tanggal, persentase, status) - jangan membuat temuan dari "
    "judul, kalimat umum/definisi, atau kerangka tabel kosong, dan jangan mengulang fakta yang sama. 'angka' hanya berisi angka yang "
    "tertulis di kutipan (bukan kata, bukan hasil hitungan, jangan ubah mata uang). "
    "Jika teks tidak memuat informasi yang diminta, kembalikan daftar 'temuan' kosong."
)

SKEMA = {
    'type': 'object',
    'properties': {'temuan': {'type': 'array', 'items': {
        'type': 'object',
        'properties': {'pernyataan': {'type': 'string'}, 'kutipan': {'type': 'string'},
                       'halaman': {'type': 'integer'}, 'angka': {'type': 'array', 'items': {'type': 'string'}}},
        'required': ['pernyataan', 'kutipan', 'halaman', 'angka']}}},
    'required': ['temuan'],
}


# ------------------------------------------------------------------ pemeriksaan (tanpa model)
def alnum(s):
    """Bentuk perbandingan: huruf kecil, tanpa spasi/tanda baca/tanda hubung akhir baris. Tahan terhadap pemenggalan baris dan kolom."""
    s = (s or '').replace('­', '').lower()
    return re.sub(r'[^0-9a-z]', '', s)


def token_angka(teks):
    """Himpunan angka dalam teks, hanya digit (pemisah ribuan/desimal dibuang) agar '1.234,5' dan '1,234.5' sama."""
    return {re.sub(r'\D', '', m) for m in re.findall(r'\d[\d.,]*', teks or '') if re.search(r'\d', m)}


def kutipan_valid(kutipan, sumber, min_huruf=20):
    k = alnum(kutipan)
    return len(k) >= min_huruf and k in alnum(sumber)


def _digit_tokens(teks):
    """Angka dalam teks; juga versi dengan spasi di antara digit dirapatkan ('3 8.165.988' hasil ekstraksi PDF -> 38165988)."""
    return token_angka(teks) | token_angka(re.sub(r'(?<=\d) (?=\d)', '', teks or ''))


def angka_valid(daftar, sumber):
    """(ok, angka_tak_ada). Tiap isian 'angka' dipecah per bilangan (tanggal '30 Juni 2026' -> 30 & 2026; nomor '36/2023' -> 36 & 2023);
    bilangan >= 2 digit harus ada di sumber, atau seluruh digit isian itu muncul sebagai satu bilangan."""
    ada = _digit_tokens(sumber)
    hilang = []
    for a in daftar or []:
        bil = [re.sub(r'\D', '', m) for m in re.findall(r'\d[\d.,]*', str(a))]
        bil = [b for b in bil if b]
        if not any(len(b) >= 2 for b in bil):
            continue
        if ''.join(bil) in ada or all(len(b) < 2 or b in ada for b in bil):
            continue
        hilang.append(str(a))
    return (not hilang), hilang


def cari_kutipan(kutipan, sumber, ambang=0.85, min_huruf=20):
    """Cari kutipan di teks sumber. -> (kutipan_yang_dipakai, jenis) atau (None, None).
    jenis 'tepat' = harfiah (abaikan spasi/tanda baca); 'sebagian' = tiap potongan di antara '...' harfiah;
    'mirip' = bagian harfiah terpanjang menutup >= ambang kutipan -> yang disimpan adalah teks ASLI dari sumber, bukan tulisan model."""
    k = alnum(kutipan)
    if len(k) < min_huruf:
        return None, None
    peta, huruf = [], []
    for i, c in enumerate(sumber or ''):
        c2 = alnum(c)
        if c2:
            peta.append(i)
            huruf.append(c2)
    s = ''.join(huruf)
    if k in s:
        return kutipan, 'tepat'
    bagian = [alnum(x) for x in re.split(r'\.{3,}|…', kutipan)]
    bagian = [x for x in bagian if x]
    if len(bagian) > 1 and all(len(x) >= min_huruf and x in s for x in bagian):
        return kutipan, 'sebagian'
    if not s:
        return None, None
    blok = [m for m in difflib.SequenceMatcher(None, s, k, autojunk=False).get_matching_blocks() if m.size >= 8]
    if blok:
        tutup = sum(m.size for m in blok)
        awal, akhir = blok[0].a, blok[-1].a + blok[-1].size
        if tutup >= ambang * len(k) and tutup >= 30 and akhir - awal <= 1.3 * len(k) and akhir <= len(peta):
            asli = sumber[peta[awal]:peta[akhir - 1] + 1]
            return re.sub(r'\s+', ' ', asli).strip(), 'mirip'
    return None, None


_META = re.compile(r'dapat ditemukan (dalam|di) teks|tidak (ada|terdapat) (informasi|temuan)|tidak disebutkan', re.I)


def saring_temuan(mentah, potongan):
    """mentah = daftar temuan dari model; potongan = {halaman:int -> teks}. -> (diterima, ditolak[(alasan, temuan)]).
    Kutipan harus ada di teks halaman yang disebut (bila tidak, dicari di halaman lain pada potongan yang sama dan halaman dikoreksi).
    Kutipan yang hanya MIRIP diganti dengan teks asli dari sumber. Temuan tak informatif / duplikat dibuang."""
    diterima, ditolak, lihat = [], [], []
    for t in mentah or []:
        if not isinstance(t, dict):
            continue
        kutip, pern = str(t.get('kutipan', '')).strip(), str(t.get('pernyataan', '')).strip()
        if not pern or not kutip:
            ditolak.append(('pernyataan/kutipan kosong', t))
            continue
        if _META.search(pern):
            ditolak.append(('pernyataan tidak informatif', t))
            continue
        try:
            hal = int(t.get('halaman'))
        except (TypeError, ValueError):
            hal = None
        urut = ([hal] if hal in potongan else []) + [h for h in potongan if h != hal]
        letak = final = None
        for jenis_ok in (('tepat', 'sebagian'), ('mirip',)):           # utamakan yang harfiah di semua halaman, baru yang mirip
            for h in urut:
                kt, jenis = cari_kutipan(kutip, potongan[h])
                if kt and jenis in jenis_ok:
                    letak, final = h, kt
                    break
            if letak is not None:
                break
        if letak is None:
            ditolak.append(('kutipan tidak ditemukan di sumber', t))
            continue
        ok, hilang = angka_valid(t.get('angka'), potongan[letak])
        if not ok:
            ditolak.append((f"angka tidak ada di sumber: {', '.join(hilang)}", t))
            continue
        kunci = alnum(final)
        if any(kunci in x or x in kunci for x in lihat):
            continue
        lihat.append(kunci)
        diterima.append({'pernyataan': pern[:600], 'kutipan': final[:600], 'halaman': letak,
                         'angka': [str(a)[:60] for a in (t.get('angka') or [])][:20]})
    return diterima, ditolak


# ------------------------------------------------------------------ analisis tabel oleh program (tanpa model)
def fmt_angka(v):
    """1234567.0 -> '1.234.567'; 1.82 -> '1,82' (format Indonesia)."""
    if abs(v - round(v)) < 1e-9:
        return ('-' if v < 0 else '') + f"{abs(int(round(v))):,}".replace(',', '.')
    return f"{v:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')


_RE_TOTAL = re.compile(r'^(jumlah|total|sub\s*jumlah|sub\s*total|neto|net)\b', re.I)


def punya_kolom_periode(teks):
    """Catatan punya baris judul kolom 'periode berjalan | pembanding' (>= 2 tahun berbeda di satu baris pendek)? Mencegah salah baca kolom umur piutang dsb."""
    for l in (teks or '').split('\n'):
        tahun = set(re.findall(r'\b(?:19|20)\d\d\b', l))
        if len(tahun) >= 2 and len(re.findall(r'\d[\d.,]{4,}', l)) <= 1:
            return True
    return False


_RE_BUKAN_SALDO = re.compile(r'awal|akhir|beginning|ending|penambahan|pengurangan|mutasi|kepemilikan|ownership|persentase|percent|tarif|rate|lembar|shares|per saham|bunga|interest rate|dolar|dollar|peso|yen|euro|ringgit|mata uang|currenc|usd|%', re.I)


def _baris_saldo(b):
    """Baris saldo/jumlah (bukan mutasi, persentase, atau nilai negatif): dua nilai positif >= 1000."""
    cur, prev = b['nilai']
    if cur < 1000 or prev < 1000:
        return False
    return not _RE_BUKAN_SALDO.search(f"{b.get('label', '')} {b.get('grup', '')}")


def perubahan_baris(baris, min_persen=20.0, min_porsi=0.05, maks=4):
    """baris_angka -> baris bernilai TEPAT dua (berjalan, pembanding) yang berubah >= min_persen DAN selisihnya >= min_porsi x nilai terbesar di catatan.
    -> [{label, grup, cur, prev, persen (None bila pembanding 0), selisih, skor}] urut skor turun."""
    dua = [b for b in baris or [] if len(b.get('nilai') or []) == 2 and _baris_saldo(b)]
    if not dua:
        return []
    besar = max(max(abs(x) for x in b['nilai']) for b in dua) or 1
    hasil, lihat = [], set()
    for b in dua:
        cur, prev = b['nilai']
        kunci = (b['label'], b.get('grup'), cur, prev)
        if kunci in lihat or cur == prev:
            continue
        lihat.add(kunci)
        selisih = cur - prev
        persen = None if prev == 0 else selisih / abs(prev) * 100
        if abs(selisih) < min_porsi * besar or (persen is not None and abs(persen) < min_persen):
            continue
        hasil.append({'label': b['label'], 'grup': b.get('grup') or '', 'cur': cur, 'prev': prev,
                      'persen': persen, 'selisih': selisih, 'skor': abs(selisih) / besar})
    hasil.sort(key=lambda x: -x['skor'])
    return hasil[:maks]


def pelanggan_utama(judul, baris, ambang=10.0):
    """Catatan pendapatan/penjualan: baris pelanggan (grup memuat pihak/pelanggan/customer) yang >= ambang% dari baris Jumlah pertama.
    -> [{label, grup, cur, total, persen, nilai}]"""
    if not re.search(r'pendapatan|penjualan|revenue|sales', judul or '', re.I):
        return []
    total = next((b['nilai'][0] for b in baris or [] if _RE_TOTAL.match(b['label']) and b.get('nilai') and b['nilai'][0] > 0), None)
    if not total:
        return []
    hasil, lihat = [], set()
    for b in baris:
        if not b.get('nilai') or _RE_TOTAL.match(b['label']) or not re.search(r'pihak|pelanggan|customer|related|ketiga|third', b.get('grup') or '', re.I):
            continue
        cur = b['nilai'][0]
        persen = cur / total * 100
        if persen >= ambang and (alnum(b['label']), cur) not in lihat:
            lihat.add((alnum(b['label']), cur))
            hasil.append({'label': b['label'], 'grup': b.get('grup') or '', 'cur': cur, 'total': total, 'persen': persen, 'nilai': b['nilai']})
    hasil.sort(key=lambda x: -x['persen'])
    return hasil


def cari_baris(teks, nilai):
    """Baris asli di teks yang memuat semua bilangan bulat dari nilai (abaikan pemisah). None bila tidak ada."""
    want = [str(int(round(abs(v)))) for v in nilai if abs(v - round(v)) < 1e-9 and abs(v) >= 100]
    if not want:
        return None
    for l in (teks or '').split('\n'):
        tk = _digit_tokens(l)
        if all(w in tk for w in want):
            return re.sub(r'\s+', ' ', l).strip()[:300]
    return None


def petikan_kata_kunci(teks, kunci, konteks=2, maks=3000):
    """(skor, cuplikan): baris yang memuat kata kunci + konteks baris sekitarnya, digabung; skor = jumlah kemunculan."""
    baris = (teks or '').split('\n')
    kena = [i for i, l in enumerate(baris) if any(k in l.lower() for k in kunci)]
    if not kena:
        return 0, ''
    ambil, hasil = set(), []
    for i in kena:
        for j in range(max(0, i - konteks), min(len(baris), i + konteks + 1)):
            ambil.add(j)
    for j in sorted(ambil):
        if baris[j].strip():
            hasil.append(baris[j].rstrip())
    return len(kena), '\n'.join(hasil)[:maks]


# ------------------------------------------------------------------ penyusunan masukan
def kelompokkan(potongan, maks_karakter=6000):
    """potongan = [(halaman, teks)] urut -> daftar kelompok [(halaman, teks)...] yang masing-masing <= maks_karakter."""
    hasil, now, ukuran = [], [], 0
    bagian = []
    for h, t in potongan:
        t = t.strip()
        while len(t) > maks_karakter:                      # teks panjang dipecah di batas baris, tidak dipotong/dibuang
            titik = t.rfind('\n', 0, maks_karakter)
            titik = titik if titik > maks_karakter // 2 else maks_karakter
            bagian.append((h, t[:titik].strip()))
            t = t[titik:].strip()
        if t:
            bagian.append((h, t))
    for h, t in bagian:
        if now and ukuran + len(t) > maks_karakter:
            hasil.append(now)
            now, ukuran = [], 0
        now.append((h, t))
        ukuran += len(t)
    if now:
        hasil.append(now)
    return hasil


def susun_pesan(topik, kelompok):
    judul, instruksi = TOPIK[topik][0], TOPIK[topik][1]
    isi = '\n\n'.join(f"[HALAMAN {h}]\n{t}" for h, t in kelompok)
    return f"TOPIK: {judul}\nTUGAS: {instruksi}\n\nTEKS SUMBER:\n{isi}\n\nKeluarkan JSON sesuai skema."


def skor_halaman(teks, kata_kunci):
    t = (teks or '').lower()
    return sum(t.count(k) for k in kata_kunci)


def pilih_halaman(halaman, kata_kunci, maks=8, tetangga=1):
    """halaman = [(nomor, teks)] -> nomor halaman terpilih (skor tertinggi + tetangga), urut naik."""
    bernilai = sorted(((skor_halaman(t, kata_kunci), n) for n, t in halaman), reverse=True)
    pilih = {n for s, n in bernilai[:maks] if s > 0}
    ada = {n for n, _ in halaman}
    for n in list(pilih):
        for d in range(1, tetangga + 1):
            for m in (n - d, n + d):
                if m in ada and len(pilih) < maks * 2:
                    pilih.add(m)
    return sorted(pilih)


# ------------------------------------------------------------------ Ollama
def _minta(url, path, muatan=None, timeout=30):
    data = json.dumps(muatan).encode('utf-8') if muatan is not None else None
    req = urllib.request.Request(url + path, data=data, headers={'Content-Type': 'application/json'},
                                 method='POST' if data is not None else 'GET')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode('utf-8'))
    except urllib.error.URLError as e:
        raise GagalAI(f"Ollama tidak dapat dihubungi di {url} ({e.reason}). Jalankan Ollama lebih dulu.") from e
    except (TimeoutError, OSError) as e:
        raise GagalAI(f"Ollama tidak merespons: {e}") from e


def ollama_siap(cfg=None):
    """(ok, pesan). Memeriksa server hidup dan model sudah terpasang."""
    cfg = cfg or konfigurasi()
    try:
        d = _minta(cfg['url'], '/api/tags')
    except GagalAI as e:
        return False, str(e)
    nama = [m.get('name', '') for m in d.get('models', [])]
    m = cfg['model']
    if not any(n == m or (':' not in m and n.split(':')[0] == m) for n in nama):
        return False, f"Model '{cfg['model']}' belum terpasang. Jalankan: ollama pull {cfg['model']}  (terpasang: {', '.join(nama) or 'tidak ada'})"
    return True, 'siap'


def tanya(pesan, cfg=None):
    """Satu panggilan deterministik; mengembalikan list temuan mentah."""
    cfg = cfg or konfigurasi()
    muatan = {
        'model': cfg['model'], 'stream': False, 'format': SKEMA,
        'messages': [{'role': 'system', 'content': SISTEM}, {'role': 'user', 'content': pesan}],
        'options': {'temperature': 0, 'top_k': 1, 'top_p': 1, 'seed': SEED, 'num_ctx': cfg['num_ctx']},
    }
    d = _minta(cfg['url'], '/api/chat', muatan, timeout=cfg['timeout'])
    isi = (d.get('message') or {}).get('content', '')
    try:
        return json.loads(isi).get('temuan', [])
    except (json.JSONDecodeError, AttributeError) as e:
        raise GagalAI(f"Jawaban model bukan JSON yang valid: {isi[:120]!r}") from e
