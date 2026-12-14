"""Uji logika murni profil IDX (tanpa Django/Selenium/internet).
Pemakaian: python3 -I uji_profil.py <folder_stock_app>"""
import sys
import pathlib
from datetime import date
from decimal import Decimal

sys.path.insert(0, str(pathlib.Path(sys.argv[1])))
sys.path.insert(0, str(pathlib.Path(sys.argv[1]) / 'management'))
import profil_idx as P  # noqa: E402

gagal = total = 0


def cek(nama, benar):
    global gagal, total
    total += 1
    if not benar:
        gagal += 1
        print('GAGAL:', nama)


# --- teks & angka
cek('teks None', P.teks(None) == '' and P.teks(float('nan')) == '' and P.teks('  a   b ') == 'a b')
cek('teks batas', P.teks('abcdef', 3) == 'abc')
cek('persen normal', P.ke_persen('51.2345') == Decimal('51.23') and P.ke_persen(100) == Decimal('100.00'))
cek('persen salah skala (bukan potong digit)', P.ke_persen(5124) == Decimal('51.24'))
cek('persen invalid/negatif/None', P.ke_persen('abc') is None and P.ke_persen(-1) is None and P.ke_persen(None) is None)
cek('persen koma', P.ke_persen('12,5') == Decimal('12.50'))
cek('uang normal', P.ke_uang('1234.567') == Decimal('1234.57'))
cek('uang terlalu besar -> 0', P.ke_uang(10 ** 20) == Decimal('0.00') and P.ke_uang('x') == Decimal('0.00') and P.ke_uang(None) == Decimal('0.00'))
cek('tahun', P.ke_tahun('2015') == 2015 and P.ke_tahun('') is None and P.ke_tahun(99) is None)

# --- tanggal
cek('tanggal iso', P.parse_tanggal('2021-06-08T00:00:00') == date(2021, 6, 8))
cek('tanggal id', P.parse_tanggal('08 Jun 2021') == date(2021, 6, 8) and P.parse_tanggal('3 Agu 2020') == date(2020, 8, 3) and P.parse_tanggal('1 Mei 2019') == date(2019, 5, 1))
cek('tanggal invalid', P.parse_tanggal('31 Feb 2021') is None and P.parse_tanggal('') is None and P.parse_tanggal(None) is None and P.parse_tanggal('abc') is None)

# --- situs
cek('situs tanpa skema', P.normalisasi_situs('www.bbca.co.id') == 'https://www.bbca.co.id')
cek('situs sudah ada skema', P.normalisasi_situs('http://a.com') == 'http://a.com')
cek('situs kosong', P.normalisasi_situs(None) == '' and P.normalisasi_situs('-') == '')

# --- papan
cek('papan akselerasi benar ejaan', P.petakan_papan('Akselerasi') == 'AKSELERASI')
cek('papan lain', P.petakan_papan('Pengembangan') == 'PENGEMBANGAN' and P.petakan_papan('Ekonomi Baru') == 'NEW_ECONOMY' and P.petakan_papan('Utama') == 'UTAMA')
cek('papan tak dikenal -> None', P.petakan_papan('Pemantauan Khusus') is None and P.petakan_papan(None) is None)

# --- jabatan
cek('wakil dirut bukan CEO', P.posisi_direksi('Wakil Direktur Utama') == 'DIR')
cek('dirut CEO', P.posisi_direksi('Direktur Utama') == 'CEO')
cek('direktur keuangan CFO', P.posisi_direksi('Direktur Keuangan') == 'CFO' and P.posisi_direksi('Direktur Operasional') == 'COO' and P.posisi_direksi(None) == 'DIR')
cek('wakil komut bukan PRESCOM', P.posisi_komisaris('Wakil Komisaris Utama') == 'COM')
cek('komut', P.posisi_komisaris('Komisaris Utama') == 'PRESCOM' and P.posisi_komisaris('Presiden Komisaris') == 'PRESCOM')
cek('independen', P.posisi_komisaris('Komisaris', True) == 'INDCOM' and P.posisi_komisaris('Komisaris', False) == 'COM')
cek('komut independen tetap PRESCOM', P.posisi_komisaris('Komisaris Utama', True) == 'PRESCOM')

# --- tipe pemegang
cek('tipe publik', P.tipe_pemegang('Masyarakat Lebih dari 5%', 'X') == 'PUBLIC')
cek('tipe treasury', P.tipe_pemegang('Saham Treasury', 'X') == 'TREASURY')
cek('tipe pemerintah', P.tipe_pemegang('', 'Negara Republik Indonesia') == 'GOVERNMENT')
cek('tipe korporasi', P.tipe_pemegang('', 'PT Dwimuria Investama Andalan') == 'CORPORATE')
cek('tipe individu', P.tipe_pemegang('', 'Budi Santoso') == 'INDIVIDU')
cek('tipe institusi', P.tipe_pemegang('', 'Reksa Dana Mandiri') == 'INSTITUTION')

# --- ekstrak_profil (bentuk JSON mengikuti skrip lama)
data = {
    'Profiles': [{'NamaEmiten': 'PT Contoh Tbk', 'Alamat': ' Jl. A  No 1 ', 'Website': 'www.contoh.co.id', 'TanggalPencatatan': '2001-05-02T00:00:00',
                  'KegiatanUsahaUtama': None, 'PapanPencatatan': 'Akselerasi', 'Sektor': 'Keuangan', 'SubSektor': None, 'Industri': 'Bank', 'SubIndustri': 'Bank'}],
    'Direktur': [{'Nama': 'Andi', 'Jabatan': 'Direktur Utama', 'Afiliasi': False}, {'Nama': 'Budi', 'Jabatan': 'Wakil Direktur Utama'},
                 {'Nama': None, 'Jabatan': 'Direktur'}, {'Nama': 'Andi', 'Jabatan': 'Direktur Utama'}],
    'Komisaris': [{'Nama': 'Cici', 'Jabatan': 'Komisaris Utama', 'Independen': False}, {'Nama': 'Dedi', 'Jabatan': 'Komisaris', 'Independen': True}],
    'PemegangSaham': [{'Nama': 'PT Induk', 'Kategori': 'Pengendali', 'Persentase': 60.1234, 'Pengendali': True},
                      {'Nama': 'Masyarakat', 'Kategori': 'Masyarakat', 'Persentase': 39.8766},
                      {'Nama': 'Rusak', 'Persentase': 'abc'}, {'Nama': 'PT Induk', 'Persentase': 1}],
    'AnakPerusahaan': [{'Nama': 'PT Anak 1', 'BidangUsaha': None, 'Lokasi': None, 'JumlahAset': '123.456', 'Persentase': '99.9', 'TahunKomersil': '2010', 'StatusOperasi': None},
                       {'Nama': 'PT Anak 1', 'Persentase': 50}, {'Nama': 'PT Anak 2', 'Persentase': 'x'}],
}
h = P.ekstrak_profil(data)
pr = h['profil']
cek('profil: nama/alamat dirapikan', pr['nama'] == 'PT Contoh Tbk' and pr['alamat'] == 'Jl. A No 1')
cek('profil: situs/tanggal/papan', pr['situs'] == 'https://www.contoh.co.id' and pr['tanggal_pencatatan'] == date(2001, 5, 2) and pr['papan'] == 'AKSELERASI')
cek('profil: None tidak jadi "None"', pr['bidang_usaha'] == '' and pr['klasifikasi'] == ('Keuangan', '', 'Bank', 'Bank'))
cek('board: tanpa nama & duplikat dibuang -> 4 orang', len(h['board']) == 4 and {(b['nama'], b['posisi']) for b in h['board']} == {('Andi', 'CEO'), ('Budi', 'DIR'), ('Cici', 'PRESCOM'), ('Dedi', 'INDCOM')})
cek('pemegang: invalid dibuang, kembar -> terbesar, desimal 2', len(h['pemegang']) == 2 and h['pemegang'][0]['persen'] == Decimal('60.12'))
cek('pemegang: tipe', {s['nama']: s['tipe'] for s in h['pemegang']} == {'PT Induk': 'CORPORATE', 'Masyarakat': 'PUBLIC'})
cek('anak: kembar digabung (nama sama) & default aman', len(h['anak']) == 2)
a1 = next(a for a in h['anak'] if a['nama'] == 'PT Anak 1')
cek('anak: nilai dibersihkan', a1['lokasi'] == '-' and a1['bidang_usaha'] == '' and a1['jumlah_aset'] == Decimal('123.46') and a1['tahun_komersil'] == 2010)
a2 = next(a for a in h['anak'] if a['nama'] == 'PT Anak 2')
cek('anak: persen tak terbaca -> 0, aset 0', a2['persen'] == Decimal('0.00') and a2['jumlah_aset'] == Decimal('0.00') and a2['status_operasi'] == '-')

for buruk in ({}, {'Profiles': []}, {'error': 'x'}, [], None, {'Profiles': [None]}):
    try:
        P.ekstrak_profil(buruk)
        cek(f'jawaban galat ditolak: {buruk!r}', False)
    except P.DataTidakValid:
        cek(f'jawaban galat ditolak: {buruk!r}', True)

# --- Excel
header = ['No', 'Kode', 'Nama Perusahaan', 'Tanggal Pencatatan', 'Saham', 'Papan Pencatatan']
baris = [[1, 'MGLV', 'NexAI', '08 Jun 2021', '1.904', 'Akselerasi'], [2, 'true ', 'T', '10 Jun 2021', '', 'Pengembangan'],
         [3, 'MGLV', 'dobel', None, None, None], [4, None, 'x', None, None, None], [5, 'ABCDE', 'x', None, None, None], [6, 'nan', 'x', None, None, None]]
d, tolak = P.baca_daftar_excel(header, baris)
cek('excel: unik, huruf besar, kode salah ditolak', [x['kode'] for x in d] == ['MGLV', 'TRUE'] and tolak == ['ABCDE'])
cek('excel: tanggal & papan', d[0]['tanggal'] == date(2021, 6, 8) and d[0]['papan'] == 'AKSELERASI' and d[1]['papan'] == 'PENGEMBANGAN')
try:
    P.baca_daftar_excel(['A', 'B'], [])
    cek('excel: tanpa kolom kode ditolak', False)
except P.DataTidakValid:
    cek('excel: tanpa kolom kode ditolak', True)

# --- daftar emiten dari API IDX (dua bentuk kunci yang mungkin)
a = {'draw': 0, 'recordsTotal': 3, 'data': [
    {'KodeEmiten': 'AALI', 'NamaEmiten': 'Astra Agro Lestari Tbk.', 'TanggalPencatatan': '1997-12-09T00:00:00', 'PapanPencatatan': 'Utama'},
    {'KodeEmiten': 'aali', 'NamaEmiten': 'dobel'}, {'KodeEmiten': 'TOOLONG', 'NamaEmiten': 'x'}, {'NamaEmiten': 'tanpa kode'},
    {'KodeEmiten': 'MGLV', 'NamaEmiten': None, 'TanggalPencatatan': None, 'PapanPencatatan': 'Akselerasi'}]}
d, tolak = P.baca_daftar_idx(a)
cek('daftar idx A: unik, huruf besar, kode salah ditolak', [x['kode'] for x in d] == ['AALI', 'MGLV'] and tolak == ['TOOLONG'])
cek('daftar idx A: nilai', d[0]['tanggal'] == date(1997, 12, 9) and d[0]['papan'] == 'UTAMA' and d[1]['papan'] == 'AKSELERASI' and d[1]['nama'] == '')
b = [{'Code': 'BBCA', 'Name': 'Bank Central Asia Tbk.', 'ListingDate': '2000-05-31T00:00:00', 'ListingBoard': 'Utama', 'Shares': 123}]
d, _ = P.baca_daftar_idx(b)
cek('daftar idx B (kunci Inggris, list di puncak)', d[0]['kode'] == 'BBCA' and d[0]['tanggal'] == date(2000, 5, 31) and d[0]['papan'] == 'UTAMA')
for buruk in ({}, {'data': []}, {'data': [{'x': 1}]}, None, 'abc'):
    try:
        P.baca_daftar_idx(buruk)
        cek(f'daftar idx galat ditolak: {buruk!r}', False)
    except P.DataTidakValid:
        cek(f'daftar idx galat ditolak: {buruk!r}', True)

print(f"{total - gagal}/{total} uji lulus" + (" - ADA YANG GAGAL" if gagal else ""))
sys.exit(1 if gagal else 0)
