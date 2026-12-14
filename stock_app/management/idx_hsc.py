"""Pembaca pengumuman High Shareholding Concentration (HSC) BEI/KSEI (pdf). Modul murni (tanpa Django).

Isi yang diambil: nomor pengumuman, tanggal data ("per 30 Oktober 2026"), tanggal pengumuman, dan tiap baris tabel
lampiran: kode emiten, nama, konsentrasi kepemilikan top-10 (%), keterangan Baru/lanjutan, tanda * / ** / ***.

Teks pdf dibaca dengan `pdftotext -layout` (poppler) bila ada, selain itu `pdfplumber` (pip install pdfplumber).
"""
import datetime as dt
import re
import shutil
import subprocess

BULAN = {'januari': 1, 'februari': 2, 'maret': 3, 'april': 4, 'mei': 5, 'juni': 6, 'juli': 7, 'agustus': 8,
         'september': 9, 'oktober': 10, 'november': 11, 'desember': 12}
ARTI_TANDA = {
    '*': 'Belum menyampaikan informasi penurunan konsentrasi kepemilikan ke Bursa',
    '**': 'Penurunan kepemilikan melalui transaksi repo saham (belum tentu mengubah konsentrasi)',
    '***': 'Dalam proses voluntary delisting',
}
POLA_BARIS = re.compile(r'^[ \t]*(\d{1,3})[ \t]+([A-Z0-9]{4})(\*{0,3})[ \t]+(.*?)[ \t]*(\d{2,3},\d{1,3})[ \t]*(\S.*)?$', re.M)


class GagalBacaPdf(Exception):
    pass


def baca_teks(path):
    if shutil.which('pdftotext'):
        r = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True, encoding='utf-8')
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout
    try:
        import pdfplumber
    except ImportError as e:
        raise GagalBacaPdf("Pembaca PDF belum tersedia. Jalankan: pip install pdfplumber") from e
    with pdfplumber.open(path) as pdf:
        teks = "\n".join((p.extract_text() or '') for p in pdf.pages)
    if len(re.sub(r'\s', '', teks)) >= 40:
        return teks
    # PDF hasil pindai (gambar): baca dengan OCR
    try:
        from .ocr_pdf import ocr_dokumen, GagalOCR
    except ImportError:  # pragma: no cover
        from ocr_pdf import ocr_dokumen, GagalOCR
    try:
        return "\n".join(ocr_dokumen(path))
    except GagalOCR as e:
        raise GagalBacaPdf(str(e)) from e


def _tanggal(d, bulan, th):
    m = BULAN.get(bulan.lower())
    return dt.date(int(th), m, int(d)) if m else None


def urai(teks):
    """Teks pdf -> {'nomor','tanggal_data','tanggal_pengumuman','baris':[{kode,nama,persen,baru,tanda,no}], 'peringatan':[]}"""
    hasil = {'nomor': None, 'tanggal_data': None, 'tanggal_pengumuman': None, 'baris': [], 'peringatan': []}
    m = re.search(r'Peng-HSC-\d+/BEI\.WAS/\d+-\d{4}', teks)
    if m:
        hasil['nomor'] = m.group(0)
    m = re.search(r'\bper\s+(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})', teks)
    if m:
        hasil['tanggal_data'] = _tanggal(*m.groups())
    m = re.search(r'(\d{1,2})\s+(November|Desember|Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober)\s+(\d{4}),\s*$',
                  teks, re.M | re.I)
    if m:
        hasil['tanggal_pengumuman'] = _tanggal(*m.groups())
    lihat = set()
    for no, kode, tanda, nama, persen, ket in POLA_BARIS.findall(teks):
        if kode in lihat:
            continue
        lihat.add(kode)
        try:
            p = float(persen.replace(',', '.'))
        except ValueError:
            continue
        hasil['baris'].append({'no': int(no), 'kode': kode, 'nama': nama.strip(), 'persen': p,
                               'baru': 'baru' in (ket or '').lower(), 'tanda': tanda})
    nomor = sorted(b['no'] for b in hasil['baris'])
    if not hasil['baris']:
        hasil['peringatan'].append("Tidak ada baris tabel yang dikenali. Pastikan ini pengumuman HSC (lampiran daftar emiten).")
    elif nomor != list(range(1, nomor[-1] + 1)):
        hilang = sorted(set(range(1, nomor[-1] + 1)) - set(nomor))
        hasil['peringatan'].append(f"Nomor urut tidak lengkap; baris yang tidak terbaca: {hilang[:15]}")
    if hasil['tanggal_data'] is None:
        hasil['peringatan'].append("Tanggal data (per ...) tidak ditemukan di pengumuman.")
    return hasil
