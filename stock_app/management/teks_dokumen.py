"""Ambil teks dari dokumen riset yang diunggah manual, agar bisa dicari. Modul murni (tanpa Django).

    from stock_app.management.teks_dokumen import ekstrak_teks, EKSTENSI
    teks, catatan = ekstrak_teks('riset.pdf')        # catatan: keterangan singkat, mis. 'OCR 3 halaman'

Format yang dibaca:
  * PDF                 : teks bawaan (pdfplumber); halaman tanpa teks (hasil pindai) dibaca OCR bila mesin OCR ada.
  * Word / PowerPoint   : .docx / .pptx (isi XML di dalam berkas zip; tanpa paket tambahan).
  * Excel / CSV         : .xlsx / .xlsm (openpyxl, nilai sel per sheet), .csv.
  * Teks                : .txt / .md.
  * Gambar              : .png / .jpg / .jpeg / .webp lewat OCR.
Format lain (mis. .doc/.xls/.ppt lama) tetap bisa disimpan & diunduh, hanya teksnya tidak dibaca.
"""
import html
import os
import re
import zipfile

EKSTENSI = (
    '.pdf', '.xlsx', '.xlsm', '.xls', '.csv', '.docx', '.doc', '.pptx', '.ppt',
    '.txt', '.md', '.png', '.jpg', '.jpeg', '.webp',
)
GAMBAR = ('.png', '.jpg', '.jpeg', '.webp')
BATAS_TEKS = 2_000_000          # karakter; cukup untuk laporan ratusan halaman
BATAS_SEL_EXCEL = 200_000


def ekstensi(nama):
    return os.path.splitext(nama or '')[1].lower()


def boleh(nama):
    return ekstensi(nama) in EKSTENSI


def _xml_ke_teks(xml, tag_paragraf, tag_teks):
    """Ambil isi <tag_teks> di XML Office; tiap <tag_paragraf> menjadi satu baris."""
    baris = []
    for p in re.findall(rf'<{tag_paragraf}[ >].*?</{tag_paragraf}>', xml, flags=re.S):
        isi = ''.join(re.findall(rf'<{tag_teks}(?: [^>]*)?>([^<]*)</{tag_teks}>', p))
        if isi.strip():
            baris.append(html.unescape(isi))
    return '\n'.join(baris)


def teks_docx(path):
    with zipfile.ZipFile(path) as z:
        bagian = ['word/document.xml'] + sorted(n for n in z.namelist() if re.match(r'word/(header|footer|footnotes)\d*\.xml$', n))
        return '\n'.join(_xml_ke_teks(z.read(n).decode('utf-8', 'replace'), 'w:p', 'w:t') for n in bagian if n in z.namelist())


def teks_pptx(path):
    with zipfile.ZipFile(path) as z:
        slide = sorted((n for n in z.namelist() if re.match(r'ppt/slides/slide\d+\.xml$', n)),
                       key=lambda n: int(re.search(r'(\d+)\.xml$', n).group(1)))
        out = []
        for i, n in enumerate(slide, 1):
            isi = _xml_ke_teks(z.read(n).decode('utf-8', 'replace'), 'a:p', 'a:t')
            out.append(f'--- Slide {i} ---\n{isi}')
        return '\n'.join(out)


def teks_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out, n = [], 0
    try:
        for ws in wb.worksheets:
            out.append(f'--- Sheet {ws.title} ---')
            for row in ws.iter_rows(values_only=True):
                sel = ['' if v is None else str(v) for v in row]
                while sel and not sel[-1]:
                    sel.pop()
                if sel:
                    out.append('\t'.join(sel))
                    n += len(sel)
                if n > BATAS_SEL_EXCEL:
                    out.append('[... dipotong: terlalu banyak sel]')
                    return '\n'.join(out)
    finally:
        wb.close()
    return '\n'.join(out)


def teks_polos(path):
    with open(path, 'rb') as f:
        data = f.read(BATAS_TEKS * 2)
    for kode in ('utf-8-sig', 'cp1252'):
        try:
            return data.decode(kode)
        except UnicodeDecodeError:
            continue
    return data.decode('utf-8', 'replace')


def teks_pdf(path, ocr=True):
    """(teks, catatan). Halaman dipisah penanda '--- Halaman n ---' agar mudah dirujuk."""
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        halaman = [(p.extract_text() or '') for p in pdf.pages]
    catatan = f'{len(halaman)} halaman'
    if ocr:
        from .ocr_pdf import halaman_tanpa_teks, mesin_ocr, ocr_halaman
        kosong = halaman_tanpa_teks(halaman)
        if kosong:
            mesin = mesin_ocr()
            if mesin:
                hasil = ocr_halaman(path, kosong, mesin)
                for n, t in hasil.items():
                    halaman[n - 1] = t
                catatan += f', OCR {len(hasil)} halaman'
            else:
                catatan += f', {len(kosong)} halaman hasil pindai tidak terbaca (mesin OCR belum terpasang)'
    teks = '\n'.join(f'--- Halaman {i} ---\n{t}' for i, t in enumerate(halaman, 1))
    return teks, catatan


def teks_gambar(path):
    from .ocr_pdf import _ocr_gambar, mesin_ocr
    mesin = mesin_ocr()
    if not mesin:
        return '', 'gambar tidak dibaca (mesin OCR belum terpasang)'
    from PIL import Image
    with Image.open(path) as img:
        return _ocr_gambar(img, mesin), 'OCR gambar'


def ekstrak_teks(path, ocr=True):
    """(teks, catatan). Tidak melempar galat: bila gagal, teks kosong dan catatan berisi sebabnya."""
    ext = ekstensi(path)
    try:
        if ext == '.pdf':
            teks, cat = teks_pdf(path, ocr)
        elif ext == '.docx':
            teks, cat = teks_docx(path), 'Word'
        elif ext == '.pptx':
            teks, cat = teks_pptx(path), 'PowerPoint'
        elif ext in ('.xlsx', '.xlsm'):
            teks, cat = teks_xlsx(path), 'Excel'
        elif ext in ('.csv', '.txt', '.md'):
            teks, cat = teks_polos(path), 'teks'
        elif ext in GAMBAR:
            teks, cat = teks_gambar(path) if ocr else ('', 'gambar (OCR dilewati)')
        else:
            return '', f'teks berkas {ext or "ini"} tidak dibaca (format lama); berkas tetap bisa diunduh'
    except Exception as e:  # berkas rusak/bersandi: simpan saja tanpa teks
        return '', f'teks gagal dibaca: {type(e).__name__}: {e}'[:300]
    teks = (teks or '').replace('\x00', '')
    if len(teks) > BATAS_TEKS:
        teks = teks[:BATAS_TEKS] + '\n[... dipotong]'
    return teks, cat
