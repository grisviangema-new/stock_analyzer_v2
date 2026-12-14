"""Logika murni (tanpa Django/Selenium) untuk membaca profil emiten dari API IDX dan daftar saham Excel.
Letakkan di: stock_app/management/profil_idx.py. Dipakai oleh `sync_profiles`; diuji di stock_app/management/alat_cek/uji_profil.py."""
import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

DUA = Decimal('0.01')
BULAN = {
    'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'mei': 5, 'may': 5, 'jun': 6, 'jul': 7, 'agu': 8, 'agt': 8, 'aug': 8,
    'sep': 9, 'okt': 10, 'oct': 10, 'nov': 11, 'des': 12, 'dec': 12,
}
POLA_KODE = re.compile(r'^[A-Z0-9]{4}$')  # field ProfilPerusahaan.emiten: max 4 karakter


class DataTidakValid(Exception):
    """Jawaban API bukan profil emiten (mis. galat/kosong). Database tidak boleh disentuh."""


# ------------------------------------------------------------------ pembantu kecil
def teks(v, batas=None, default=''):
    """Nilai apa pun -> string rapi. None/NaN -> default (bukan 'None'); dipotong ke `batas` karakter."""
    if v is None:
        return default
    s = str(v).strip()
    if s.lower() in ('nan', 'none', 'null'):
        return default
    s = re.sub(r'\s+', ' ', s)
    return s[:batas] if batas else s


def ke_bool(v):
    if isinstance(v, str):
        return v.strip().lower() in ('true', 'ya', 'y', '1', 'yes')
    return bool(v)


def kode_valid(kode):
    return bool(POLA_KODE.match(kode or ''))


def parse_tanggal(v):
    """'2021-06-08T00:00:00', '08 Jun 2021', '8 Juni 2021', date/datetime/Timestamp -> date | None."""
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if hasattr(v, 'to_pydatetime'):
        try:
            return v.to_pydatetime().date()
        except (ValueError, AttributeError):
            return None
    s = teks(v)
    if not s:
        return None
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})', s)
    if m:
        try:
            return date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None
    m = re.match(r'^(\d{1,2})[ /-]([A-Za-z]+)[ /-](\d{4})$', s)
    if m:
        bulan = BULAN.get(m[2][:3].lower())
        if bulan:
            try:
                return date(int(m[3]), bulan, int(m[1]))
            except ValueError:
                return None
    return None


def normalisasi_situs(v, batas=200):
    """'www.bbca.co.id' -> 'https://www.bbca.co.id' (URLField Django menolak alamat tanpa skema saat disimpan lewat form/API)."""
    s = teks(v)
    if not s or s in ('-', '--'):
        return ''
    if not re.match(r'^https?://', s, re.I):
        s = 'https://' + s.lstrip('/')
    return s[:batas]


def ke_persen(v):
    """Angka persen aman untuk DecimalField(5,2): dibulatkan 2 desimal, 0..100. Nilai >100 (salah skala) diperkecil per 10x
    (5124 -> 51.24); tidak bisa dibaca / negatif -> None."""
    if v is None or isinstance(v, bool):
        return None
    try:
        d = Decimal(str(v).replace(',', '.').strip())
    except (InvalidOperation, ValueError):
        return None
    if not d.is_finite() or d < 0:
        return None
    n = 0
    while d > 100 and n < 12:
        d /= 10
        n += 1
    return d.quantize(DUA, rounding=ROUND_HALF_UP)


def ke_uang(v, maks_digit=16):
    """Jumlah aset -> Decimal(2 desimal); tidak terbaca atau terlalu besar untuk DecimalField(18,2) -> 0."""
    if v is None or isinstance(v, bool):
        return Decimal('0.00')
    try:
        d = Decimal(str(v).strip())
    except (InvalidOperation, ValueError):
        return Decimal('0.00')
    if not d.is_finite() or abs(d) >= Decimal(10) ** maks_digit:
        return Decimal('0.00')
    return d.quantize(DUA, rounding=ROUND_HALF_UP)


def ke_tahun(v):
    try:
        t = int(float(str(v).strip()))
    except (ValueError, TypeError):
        return None
    return t if 1800 <= t <= 2100 else None


# ------------------------------------------------------------------ pemetaan kategori
def petakan_papan(v):
    """Teks papan IDX -> kode ProfilPerusahaan.papan_pencatatan; None bila tak dikenali (jangan menimpa nilai lama)."""
    s = teks(v).upper()
    if not s:
        return None
    if 'PENGEMBANGAN' in s:
        return 'PENGEMBANGAN'
    if 'AKSELERASI' in s:
        return 'AKSELERASI'          # sebelumnya salah ketik 'AKselERASI' sehingga tidak cocok dengan pilihan model
    if 'EKONOMI BARU' in s or 'NEW ECONOMY' in s:
        return 'NEW_ECONOMY'
    if 'UTAMA' in s:
        return 'UTAMA'
    return None


def posisi_direksi(jabatan):
    s = teks(jabatan).upper()
    if 'WAKIL' in s:                  # "Wakil Direktur Utama" bukan CEO
        return 'DIR'
    if 'DIREKTUR UTAMA' in s or s == 'UTAMA' or 'PRESIDEN DIREKTUR' in s:
        return 'CEO'
    if 'KEUANGAN' in s:
        return 'CFO'
    if 'OPERASIONAL' in s:
        return 'COO'
    return 'DIR'


def posisi_komisaris(jabatan, independen=False):
    s = teks(jabatan).upper()
    if 'WAKIL' not in s and ('PRESIDEN' in s or 'KOMISARIS UTAMA' in s):
        return 'PRESCOM'
    return 'INDCOM' if independen else 'COM'


def tipe_pemegang(kategori, nama):
    k, n = teks(kategori).upper(), teks(nama).upper()
    if 'TREASURY' in k or 'TREASURI' in k or 'TREASURY' in n or 'TREASURI' in n:
        return 'TREASURY'
    if 'MASYARAKAT' in k or 'LEBIH DARI 5%' in k or n.startswith('MASYARAKAT'):
        return 'PUBLIC'
    if 'DIREKSI' in k or 'KOMISARIS' in k:
        return 'BOARDMEMBER'
    if 'REPUBLIK INDONESIA' in n or 'NEGARA' in n or 'PEMERINTAH' in n:
        return 'GOVERNMENT'
    if any(x in n for x in ('REKSA DANA', 'REKSADANA', 'ASURANSI', 'DANA PENSIUN', 'DANA PENSION', 'FUND', 'INSURANCE')):
        return 'INSTITUTION'
    if re.match(r'^(PT|CV|PERUM|YAYASAN)\b', n) or re.search(r'\b(PTE|LTD|LIMITED|CORP|INC|HOLDING|TBK)\b', n):
        return 'CORPORATE'
    return 'INDIVIDU'


# ------------------------------------------------------------------ ekstraksi profil
def daftar_dari(data, *kunci):
    """Ambil list dari salah satu kunci kandidat; bukan list -> []."""
    for k in kunci:
        v = data.get(k)
        if isinstance(v, list):
            return v
    return []


def ekstrak_profil(data):
    """JSON GetCompanyProfilesDetail -> dict rapi siap disimpan.
    Menolak (DataTidakValid) jawaban tanpa 'Profiles': mencegah penghapusan data lama saat API membalas galat."""
    if not isinstance(data, dict):
        raise DataTidakValid("Jawaban bukan objek JSON")
    profiles = data.get('Profiles')
    if not isinstance(profiles, list) or not profiles or not isinstance(profiles[0], dict):
        raise DataTidakValid("Tidak ada 'Profiles' pada jawaban (kunci tersedia: %s)" % ', '.join(sorted(map(str, data))[:8]))
    p = profiles[0]

    profil = {
        'nama': teks(p.get('NamaEmiten'), 200),
        'alamat': teks(p.get('Alamat')),
        'situs': normalisasi_situs(p.get('Website')),
        'tanggal_pencatatan': parse_tanggal(p.get('TanggalPencatatan')),
        'bidang_usaha': teks(p.get('KegiatanUsahaUtama')),
        'papan': petakan_papan(p.get('PapanPencatatan')),
        'klasifikasi': tuple(teks(p.get(k), 200) for k in ('Sektor', 'SubSektor', 'Industri', 'SubIndustri')),
    }

    board = {}
    for d in daftar_dari(data, 'Direktur', 'Direksi'):
        nama = teks(d.get('Nama'), 200)
        if nama:
            board[(nama, posisi_direksi(d.get('Jabatan')))] = {'nama': nama, 'posisi': posisi_direksi(d.get('Jabatan'))}
    for k in daftar_dari(data, 'Komisaris'):
        nama = teks(k.get('Nama'), 200)
        if nama:
            pos = posisi_komisaris(k.get('Jabatan'), ke_bool(k.get('Independen')))
            board[(nama, pos)] = {'nama': nama, 'posisi': pos}

    pemegang = {}
    for s in daftar_dari(data, 'PemegangSaham'):
        nama = teks(s.get('Nama'), 200)
        if not nama:
            continue
        persen = ke_persen(s.get('Persentase'))
        if persen is None:
            continue
        kategori = teks(s.get('Kategori'))
        item = {'nama': nama, 'tipe': tipe_pemegang(kategori, nama), 'persen': persen,
                'pengendali': ke_bool(s.get('Pengendali')), 'catatan': f"Kategori dari API: {kategori or '-'}"}
        lama = pemegang.get(nama)
        if lama is None or persen > lama['persen']:   # nama kembar: pakai yang terbesar
            pemegang[nama] = item

    anak = {}
    for a in daftar_dari(data, 'AnakPerusahaan', 'AnakUsaha'):
        nama = teks(a.get('Nama'), 200)
        if not nama or nama in anak:   # nama kembar: entri pertama dipakai
            continue
        anak[nama] = {
            'nama': nama, 'bidang_usaha': teks(a.get('BidangUsaha'), 200), 'lokasi': teks(a.get('Lokasi'), 200, '-'),
            'mata_uang': teks(a.get('MataUang'), 10, 'IDR'), 'jumlah_aset': ke_uang(a.get('JumlahAset')),
            'satuan': teks(a.get('Satuan'), 20, 'Miliaran'), 'status_operasi': teks(a.get('StatusOperasi'), 50, '-'),
            'tahun_komersil': ke_tahun(a.get('TahunKomersil')), 'persen': ke_persen(a.get('Persentase')) or Decimal('0.00'),
        }
    return {'profil': profil, 'board': list(board.values()), 'pemegang': list(pemegang.values()), 'anak': list(anak.values())}


# ------------------------------------------------------------------ daftar saham dari Excel
def _cari_kolom(header, *kata):
    for i, h in enumerate(header):
        s = teks(h).lower()
        if any(k in s for k in kata):
            return i
    return None


def baca_daftar_excel(header, baris):
    """header: list nama kolom; baris: iterable list nilai. Mengembalikan (daftar, ditolak):
    daftar = [{'kode','nama','tanggal','papan'}] unik berurutan; ditolak = kode yang tidak 4 karakter."""
    ik = _cari_kolom(header, 'kode', 'ticker')
    if ik is None:
        raise DataTidakValid("Kolom 'Kode' atau 'Ticker' tidak ditemukan di Excel")
    inama = _cari_kolom(header, 'nama')
    itgl = _cari_kolom(header, 'tanggal')
    ipapan = _cari_kolom(header, 'papan')
    hasil, lihat, ditolak = [], set(), []
    for r in baris:
        kode = teks(r[ik] if ik < len(r) else None).upper()
        if not kode:
            continue
        if not kode_valid(kode):
            ditolak.append(kode)
            continue
        if kode in lihat:
            continue
        lihat.add(kode)
        hasil.append({
            'kode': kode,
            'nama': teks(r[inama], 200) if inama is not None and inama < len(r) else '',
            'tanggal': parse_tanggal(r[itgl]) if itgl is not None and itgl < len(r) else None,
            'papan': petakan_papan(r[ipapan]) if ipapan is not None and ipapan < len(r) else None,
        })
    return hasil, ditolak


# ------------------------------------------------------------------ daftar emiten dari API IDX
KUNCI_KODE = ('KodeEmiten', 'Code', 'Kode', 'kode')
KUNCI_NAMA = ('NamaEmiten', 'Name', 'Nama')
KUNCI_TANGGAL = ('TanggalPencatatan', 'ListingDate')
KUNCI_PAPAN = ('PapanPencatatan', 'ListingBoard', 'Papan')


def _ambil(d, kunci):
    for k in kunci:
        if k in d and d[k] not in (None, ''):
            return d[k]
    return None


def baca_daftar_idx(data):
    """Jawaban API daftar emiten IDX (GetCompanyProfiles / GetSecuritiesStock) -> (daftar, ditolak).
    Toleran terhadap variasi nama kunci. daftar = [{'kode','nama','tanggal','papan'}] unik; ditolak = kode bukan 4 karakter."""
    if isinstance(data, list):
        baris = data
    elif isinstance(data, dict):
        baris = next((data[k] for k in ('data', 'Data', 'Results', 'results', 'Profiles') if isinstance(data.get(k), list)), None)
    else:
        baris = None
    if not baris:
        raise DataTidakValid("Daftar emiten kosong atau bentuk jawaban tidak dikenali")
    hasil, lihat, ditolak = [], set(), []
    for r in baris:
        if not isinstance(r, dict):
            continue
        kode = teks(_ambil(r, KUNCI_KODE)).upper()
        if not kode:
            continue
        if not kode_valid(kode):
            ditolak.append(kode)
            continue
        if kode in lihat:
            continue
        lihat.add(kode)
        hasil.append({
            'kode': kode, 'nama': teks(_ambil(r, KUNCI_NAMA), 200),
            'tanggal': parse_tanggal(_ambil(r, KUNCI_TANGGAL)), 'papan': petakan_papan(_ambil(r, KUNCI_PAPAN)),
        })
    if not hasil:
        raise DataTidakValid("Tidak ada kode emiten yang terbaca dari daftar IDX")
    return hasil, ditolak
