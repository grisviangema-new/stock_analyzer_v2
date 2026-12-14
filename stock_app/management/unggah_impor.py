"""Unggah & impor satu berkas dari antarmuka web (menu 'Impor Data'), tanpa menjalankan skrip di terminal.

Berkas disimpan di folder '../file import/<jenis>' yang sama dengan yang dibaca skrip (jadi tetap tampil di terminal dan tidak hilang),
lalu perintah impor yang sesuai dijalankan HANYA untuk berkas itu (--file). Modul ini tidak memakai Django selain lewat folder_impor.
"""
import hashlib
import os
import re
import time

try:
    from .folder_impor import folder_impor
except ImportError:  # pragma: no cover - dipakai uji tanpa paket
    from folder_impor import folder_impor

MAKS_BYTE = 600 * 1024 * 1024
_TANDA = {'.xlsx': b'PK\x03\x04', '.xlsm': b'PK\x03\x04', '.pdf': b'%PDF'}
PERIODE = ('Q1', 'Q2', 'Q3', 'Q4')


class Galat(Exception):
    """Galat masukan pengguna (pesan boleh ditampilkan apa adanya)."""


# kunci -> konfigurasi. kode: None | 'opsional' | 'subfolder' (disimpan di subfolder berkode emiten). ulang: ada opsi --ulang.
JENIS = {
    'laporan_idx': dict(judul='Laporan keuangan Excel (IDX)', ext=('.xlsx', '.xlsm'), folder='file lk excel', alias=('file laporan keuangan',),
                        perintah='import_laporan_idx', kode=None, ulang=False, periode=False,
                        petunjuk='File FinancialStatement-<tahun>-<periode>-<KODE>.xlsx dari IDX (laba rugi, neraca, arus kas, segmen).'),
    'laporan_pdf': dict(judul='Laporan keuangan PDF (dengan catatan)', ext=('.pdf',), folder='file lk pdf', alias=(),
                        perintah='import_laporan_pdf', kode='opsional', ulang=True, periode=False,
                        petunjuk='PDF laporan keuangan lengkap atau surat penjelasan BEI. Kode emiten dibaca dari isi file; isi kode bila gagal dikenali.'),
    'annual_report': dict(judul='Laporan tahunan (annual report) PDF', ext=('.pdf',), folder='file annual report', alias=(),
                          perintah='import_annual_report', kode='subfolder', ulang=True, periode=False,
                          petunjuk='PDF laporan tahunan. Isi kode emiten supaya tersimpan di subfolder emitennya.'),
    'ringkasan': dict(judul='Ringkasan saham harian', ext=('.xlsx',), folder='file ringkasan saham', alias=(),
                      perintah='import_ringkasan_saham', kode=None, ulang=False, periode=False,
                      petunjuk="File 'Ringkasan Saham-YYYYMMDD.xlsx' dari IDX."),
    'kepemilikan': dict(judul='Kepemilikan efek >5%', ext=('.xlsx',), folder='file data kepemilikan saham', alias=(),
                        perintah='import_kepemilikan', kode=None, ulang=False, periode=False,
                        petunjuk='File xlsx kepemilikan efek >5% (SID); hanya perubahan yang dicatat.'),
    'hsc': dict(judul='Pengumuman HSC (PDF)', ext=('.pdf',), folder='file hsc', alias=(),
                perintah='import_hsc', kode=None, ulang=False, periode=False,
                petunjuk='PDF pengumuman High Shareholding Concentration dari BEI.'),
    'cheatsheet': dict(judul='Cheat Sheet (Excel)', ext=('.xlsx',), folder='file cheat sheet', alias=(),
                       perintah='import_cheatsheet', kode=None, ulang=False, periode=True,
                       petunjuk="Workbook 'Q? Cheat Sheet'. Bila bersandi, atur CHEATSHEET_PASSWORD di .env. Pilih periode laporan terbaru di dalamnya."),
}


def nama_aman(nama):
    """Nama berkas tanpa path/karakter berbahaya; tetap mempertahankan ekstensi."""
    n = os.path.basename((nama or '').replace('\\', '/'))
    n = re.sub(r'[^\w.\- ()\[\]+,&]', '_', n, flags=re.U).strip(' .')
    if len(n) > 150:
        akar, ext = os.path.splitext(n)
        n = akar[:150 - len(ext)] + ext
    return n


def periksa_kode(kode):
    kode = (kode or '').strip().upper()
    if kode and not re.fullmatch(r'[A-Z0-9]{2,6}', kode):
        raise Galat("Kode emiten harus 2-6 huruf/angka, contoh BBCA.")
    return kode


def _cfg(jenis):
    if jenis not in JENIS:
        raise Galat(f"Jenis berkas tidak dikenal: {jenis}")
    return JENIS[jenis]


def folder_jenis(jenis, base=None):
    c = _cfg(jenis)
    return folder_impor(c['folder'], base=base, alias=c['alias'])


def periksa_isi(nama, kepala, ukuran, jenis):
    """Validasi nama, ekstensi, ukuran, dan tanda awal berkas (xlsx = zip 'PK', pdf = '%PDF')."""
    c = _cfg(jenis)
    ext = os.path.splitext(nama)[1].lower()
    if ext not in c['ext']:
        raise Galat(f"'{nama}': untuk {c['judul']} berkas harus {' / '.join(c['ext'])}.")
    if ukuran <= 0:
        raise Galat(f"'{nama}' kosong.")
    if ukuran > MAKS_BYTE:
        raise Galat(f"'{nama}' terlalu besar (maksimal {MAKS_BYTE // 1024 // 1024} MB).")
    if not kepala.startswith(_TANDA[ext]):
        raise Galat(f"'{nama}' bukan berkas {ext[1:].upper()} yang valid.")
    return ext


def tujuan(jenis, nama, kode='', base=None):
    """Path tujuan berkas; subfolder berkode untuk laporan tahunan. Dijamin berada di dalam folder jenis."""
    c = _cfg(jenis)
    folder = folder_jenis(jenis, base)
    kode = periksa_kode(kode)
    if kode and c['kode'] == 'subfolder':
        folder = os.path.join(folder, kode)
    os.makedirs(folder, exist_ok=True)
    path = os.path.abspath(os.path.join(folder, nama_aman(nama)))
    if not path.startswith(os.path.abspath(folder_jenis(jenis, base)) + os.sep):
        raise Galat("Nama berkas tidak valid.")
    return path


def _ganti_berkas(sementara, path):
    """os.replace dengan pengulangan singkat: di Windows berkas tujuan bisa terkunci sesaat (antivirus, sinkronisasi, program lain)."""
    for percobaan in range(6):
        try:
            os.replace(sementara, path)
            return
        except PermissionError:
            if percobaan == 5:
                raise Galat(f"Berkas '{os.path.basename(path)}' sedang dipakai program lain (mis. Excel atau proses impor yang belum selesai). "
                            "Tutup berkas itu lalu unggah lagi.")
            time.sleep(0.5)


def _hash_berkas(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for blok in iter(lambda: f.read(1 << 20), b''):
            h.update(blok)
    return h.hexdigest()


def _nama_cadangan(path):
    """'x.pdf' -> 'x (2).pdf', 'x (3).pdf', ... (yang belum ada)."""
    akar, ext = os.path.splitext(path)
    for i in range(2, 100):
        calon = f'{akar} ({i}){ext}'
        if not os.path.exists(calon):
            return calon
    return f'{akar} ({int(time.time())}){ext}'


def simpan(jenis, berkas, kode='', base=None):
    """berkas = objek bergaya UploadedFile (name, size, chunks()). -> path tersimpan.

    Bila berkas tujuan terkunci (Windows: dibuka di Excel/penampil PDF/antivirus/proses impor lain):
    isi yang sama persis -> pakai berkas yang ada tanpa menimpa; isi berbeda -> disimpan dengan nama '(2)' dst."""
    nama = nama_aman(berkas.name)
    awal = b''
    for potong in berkas.chunks():
        awal = potong[:8]
        break
    periksa_isi(nama, awal, berkas.size, jenis)
    path = tujuan(jenis, nama, kode, base)
    sementara = path + '.unggah'
    try:
        with open(sementara, 'wb') as f:
            for potong in berkas.chunks():
                f.write(potong)
        try:
            _ganti_berkas(sementara, path)
        except Galat:
            if os.path.isfile(path) and os.path.getsize(path) == os.path.getsize(sementara):
                try:
                    sama = _hash_berkas(path) == _hash_berkas(sementara)
                except OSError:
                    sama = False
                if sama:
                    return path                       # isi identik: tak perlu menimpa berkas yang terkunci
            cadangan = _nama_cadangan(path)
            try:
                os.replace(sementara, cadangan)
            except OSError:
                raise Galat(f"Berkas '{os.path.basename(path)}' sedang dipakai program lain (mis. penampil PDF, Excel, atau proses impor "
                            "yang belum selesai) dan isinya berbeda dari yang diunggah. Tutup berkas itu lalu unggah lagi.")
            return cadangan
    finally:
        if os.path.exists(sementara):
            os.remove(sementara)
    return path


def langkah(jenis, path, kode='', periode='', ulang=False, kering=False):
    """Langkah job untuk tugas_impor.mulai_perintah."""
    c = _cfg(jenis)
    kode = periksa_kode(kode)
    args = ['--file', path]
    if c['kode'] and kode:
        args += ['--kode', kode]
    if c['periode'] and periode:             # kosong = perintah membacanya dari nama berkas ('Q3 2026_Cheat Sheet...')
        if periode not in PERIODE:
            raise Galat("Periode harus Q1, Q2, Q3, atau Q4.")
        args += ['--periode', periode]
    if c['ulang'] and ulang:
        args.append('--ulang')
    if kering:
        args.append('--kering')
    return {'kunci': f'unggah:{jenis}', 'judul': f"{c['judul']}: {os.path.basename(path)}", 'perintah': c['perintah'], 'args': args}


def daftar_berkas(jenis, base=None):
    """Berkas yang sudah ada di folder jenis (akar dan satu tingkat subfolder). [{nama (relatif, '/'), ukuran, diubah}] terbaru dulu."""
    c = _cfg(jenis)
    folder = folder_jenis(jenis, base)
    hasil = []
    if not os.path.isdir(folder):
        return hasil
    for dasar, dirs, files in os.walk(folder):
        rel = os.path.relpath(dasar, folder)
        if rel != '.' and rel.count(os.sep) >= 1:
            dirs[:] = []
            continue
        for f in files:
            if f.startswith(('~$', '.')) or os.path.splitext(f)[1].lower() not in c['ext']:
                continue
            p = os.path.join(dasar, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            hasil.append({'nama': (f if rel == '.' else f"{rel}/{f}").replace(os.sep, '/'), 'ukuran': st.st_size, 'diubah': st.st_mtime})
    hasil.sort(key=lambda x: -x['diubah'])
    return hasil


def path_berkas(jenis, nama, base=None):
    """Path absolut berkas yang sudah ada (nama relatif dari daftar_berkas); menolak path di luar folder."""
    folder = os.path.abspath(folder_jenis(jenis, base))
    p = os.path.abspath(os.path.join(folder, *nama.replace('\\', '/').split('/')))
    if not p.startswith(folder + os.sep) or not os.path.isfile(p):
        raise Galat("Berkas tidak ditemukan.")
    return p


def kode_dari_path(jenis, path, base=None):
    """Untuk laporan tahunan: kode = nama subfolder."""
    if _cfg(jenis)['kode'] != 'subfolder':
        return ''
    rel = os.path.relpath(path, folder_jenis(jenis, base))
    return rel.split(os.sep)[0].upper() if os.sep in rel else ''


def katalog():
    return [{'kunci': k, 'judul': c['judul'], 'ekstensi': list(c['ext']), 'kode': c['kode'], 'ulang': c['ulang'], 'periode': c['periode'],
             'petunjuk': c['petunjuk']} for k, c in JENIS.items()]
