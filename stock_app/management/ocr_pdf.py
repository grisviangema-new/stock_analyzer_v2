"""OCR untuk dokumen PDF: membaca halaman hasil pindai (gambar) menjadi teks. Modul murni (tanpa Django).

Menggantikan AI lokal (Ollama). Dua mesin, dipilih otomatis:
  * RapidOCR  (pip install rapidocr-onnxruntime)  - utama; terpasang otomatis lewat requirements.txt, tanpa program tambahan.
  * Tesseract (program Tesseract-OCR, bahasa 'ind'+'eng') - dipakai bila RapidOCR tidak ada, atau OCR_MESIN=tesseract.
Halaman PDF digambar dengan pdfplumber (pypdfium2), jadi tidak butuh poppler.

    from stock_app.management.ocr_pdf import ocr_halaman, ocr_dokumen
    ocr_halaman('lk.pdf', [3, 4])      # {3: 'teks...', 4: 'teks...'}
    ocr_dokumen('scan.pdf')            # ['teks hlm 1', 'teks hlm 2', ...]
"""
import os
import re
import shutil
import subprocess
import tempfile

PENANDA = '[Halaman hasil pindai - teks dari OCR, mungkin ada salah baca]'
RESOLUSI = 200
_rapid = None


class GagalOCR(Exception):
    pass


def mesin_ocr():
    """'rapidocr' | 'tesseract' | None. OCR_MESIN di lingkungan dapat memaksa salah satu."""
    paksa = (os.environ.get('OCR_MESIN') or '').strip().lower()
    rapid_ada = tess_ada = False
    try:
        import rapidocr_onnxruntime  # noqa: F401 - cek terpasang
        rapid_ada = True
    except ImportError:
        pass
    tess_ada = bool(_tesseract())
    if paksa == 'tesseract' and tess_ada:
        return 'tesseract'
    if paksa == 'rapidocr' and rapid_ada:
        return 'rapidocr'
    return 'rapidocr' if rapid_ada else ('tesseract' if tess_ada else None)


def _tesseract():
    """Path tesseract: PATH, atau lokasi pemasangan bawaan di Windows."""
    p = shutil.which('tesseract')
    if p:
        return p
    for k in (r'C:\Program Files\Tesseract-OCR\tesseract.exe', r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe'):
        if os.path.isfile(k):
            return k
    return None


def halaman_tanpa_teks(halaman, min_huruf=40):
    """Nomor halaman (1-based) yang hampir tanpa teks: umumnya gambar/hasil pindai."""
    return [i + 1 for i, p in enumerate(halaman) if len(re.sub(r'\s', '', p or '')) < min_huruf]


def susun_baris(hasil):
    """Hasil RapidOCR [(kotak, teks, skor)] -> teks berbaris, urut atas-bawah lalu kiri-kanan.
    Kotak yang titik tengah vertikalnya berdekatan (< setengah tinggi kotak) dianggap satu baris."""
    kotak = []
    for k, teks, _skor in (hasil or []):
        ys = [p[1] for p in k]
        kotak.append(((min(ys) + max(ys)) / 2, max(max(ys) - min(ys), 1), min(p[0] for p in k), teks))
    kotak.sort()
    baris = []
    for tengah, tinggi, x, teks in kotak:
        if baris and abs(tengah - baris[-1]['tengah']) < max(tinggi, baris[-1]['tinggi']) / 2:
            baris[-1]['isi'].append((x, teks))
        else:
            baris.append({'tengah': tengah, 'tinggi': tinggi, 'isi': [(x, teks)]})
    return '\n'.join('   '.join(t for _, t in sorted(b['isi'])) for b in baris)


def _ocr_gambar(img, mesin):
    global _rapid
    if mesin == 'rapidocr':
        import numpy as np
        from rapidocr_onnxruntime import RapidOCR
        if _rapid is None:
            _rapid = RapidOCR()
        res, _ = _rapid(np.array(img.convert('RGB')))
        return susun_baris(res)
    exe = _tesseract()
    langs = subprocess.run([exe, '--list-langs'], capture_output=True, text=True).stdout.split()
    bahasa = 'ind+eng' if 'ind' in langs else 'eng'
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'h.png')
        img.save(f)
        r = subprocess.run([exe, f, '-', '-l', bahasa, '--psm', '6'], capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        return r.stdout.strip()


def ocr_halaman(path, nomor=None, mesin=None, resolusi=RESOLUSI, kemajuan=None):
    """OCR halaman tertentu (daftar nomor 1-based; None = semua) -> {nomor: teks}.
    Mengembalikan {} bila tidak ada mesin OCR. `kemajuan(n, total)` dipanggil tiap halaman (opsional)."""
    mesin = mesin or mesin_ocr()
    if not mesin:
        return {}
    import pdfplumber
    hasil = {}
    with pdfplumber.open(path) as pdf:
        daftar = list(range(1, len(pdf.pages) + 1)) if nomor is None else [n for n in nomor if 1 <= n <= len(pdf.pages)]
        for i, n in enumerate(daftar, 1):
            img = pdf.pages[n - 1].to_image(resolution=resolusi).original
            hasil[n] = _ocr_gambar(img, mesin)
            if kemajuan:
                kemajuan(i, len(daftar))
    return hasil


def ocr_dokumen(path, mesin=None, resolusi=RESOLUSI, kemajuan=None):
    """OCR seluruh halaman -> daftar teks per halaman. GagalOCR bila mesin OCR belum terpasang."""
    mesin = mesin or mesin_ocr()
    if not mesin:
        raise GagalOCR("Mesin OCR belum terpasang. Jalankan: pip install rapidocr-onnxruntime  (atau pasang Tesseract-OCR).")
    h = ocr_halaman(path, None, mesin, resolusi, kemajuan)
    return [h.get(n, '') for n in range(1, max(h, default=0) + 1)]


def lengkapi_halaman(path, halaman, semua=False, min_huruf=40):
    """Isi halaman tanpa teks (atau semua halaman bila `semua`) dengan hasil OCR.
    Mengembalikan (halaman_baru, nomor_ocr_berhasil, nomor_tetap_kosong)."""
    halaman = list(halaman)
    target = list(range(1, len(halaman) + 1)) if semua else halaman_tanpa_teks(halaman, min_huruf)
    ok = []
    if target:
        for n, t in ocr_halaman(path, target).items():
            if len(t.strip()) >= 20:
                halaman[n - 1] = PENANDA + '\n' + t
                ok.append(n)
    kosong = [n for n in halaman_tanpa_teks(halaman, min_huruf) if n not in ok]
    return halaman, ok, kosong
