"""Baca file 'Kepemilikan Efek di atas 5% berdasarkan SID' (IDX/KSEI) dan hitung perubahannya terhadap data tersimpan.
Tanpa Django: mudah diuji.

Struktur file: satu investor = satu BLOK. Baris pertama blok bernomor (nama pemegang saham, jumlah & persentase GABUNGAN
per investor); baris berikutnya tanpa nomor adalah rincian per rekening efek (kustodian) milik investor yang sama.
"""
import os
import re
from datetime import date
from decimal import Decimal

try:
    from .idx_ringkasan import BULAN, angka, bulat, tanggal_dari_nama
except ImportError:      # dijalankan sebagai skrip uji tanpa paket
    from idx_ringkasan import BULAN, angka, bulat, tanggal_dari_nama

C = dict(no=0, kode=1, emiten=2, kustodian=3, nama=4, rekening=5, kebangsaan=8, domisili=9, status=10,
         jml_lalu=11, gab_lalu=12, pct_lalu=13, jml=14, gab=15, pct=16)


def kunci_nama(nama):
    """Normalisasi nama untuk mencocokkan investor antar hari: huruf besar, tanpa tanda baca, tanpa kata 'PT'/'TBK',
    spasi tunggal. ('PT. BINTANG BAJA HITAM' = 'BINTANG BAJA HITAM, PT')"""
    kata = [k for k in re.sub(r'[^A-Z0-9]+', ' ', str(nama or '').upper()).split() if k not in ('PT', 'TBK')]
    return ' '.join(kata)[:300]


def _tanggal_judul(rows):
    """Tanggal posisi = tanggal paling baru di judul kolom ('Kepemilikan Per 12-NOV-2026') atau di baris judul."""
    ada = []
    for r in rows[:6]:
        for c in r:
            if not isinstance(c, str):
                continue
            for d, b, y in re.findall(r'(\d{1,2})[- ]([A-Za-z]{3})[A-Za-z]*[- ](\d{4})', c):
                if b.lower() in BULAN:
                    ada.append(date(int(y), BULAN[b.lower()], int(d)))
    return max(ada) if ada else None


def _rapikan_kembar(investor):
    """Satu investor sering muncul beberapa kali dengan variasi penulisan nama dan angka identik -> digabung.
    Nama sama tetapi jumlah berbeda = investor berbeda -> kunci diberi akhiran #2, #3 (urut jumlah terbesar, stabil antar hari)."""
    kelompok, urutan = {}, []
    for i in investor:
        k = (i['kode'], i['kunci'])
        if k not in kelompok:
            kelompok[k] = []
            urutan.append(k)
        kelompok[k].append(i)
    hasil, kembar, beda = [], 0, 0
    for k in urutan:
        unik = []
        for i in kelompok[k]:
            if any(u['jumlah'] == i['jumlah'] and u['persen'] == i['persen'] for u in unik):
                kembar += 1
            else:
                unik.append(i)
        unik.sort(key=lambda u: -u['jumlah'])
        for n, u in enumerate(unik, 1):
            if n > 1:
                u['kunci'] = f"{u['kunci']} #{n}"
                beda += 1
            hasil.append(u)
    return hasil, kembar, beda


def baca_kepemilikan(path, tanggal=None):
    """Mengembalikan {'tanggal': date|None, 'investor': [...], 'peringatan': [...]}.
    Investor: kode, nama, kunci, jumlah (gabungan, int), persen (Decimal|None), status, kebangsaan, domisili, rincian[]."""
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        rows = list(wb.worksheets[0].iter_rows(values_only=True))
    finally:
        wb.close()          # lepas kunci berkas (Windows menolak mengganti berkas yang masih terbuka)
    peringatan = []
    awal = next((i for i, r in enumerate(rows[:15]) if r and any(isinstance(c, str) and c.strip().lower() == 'kode efek' for c in r)), None)
    if awal is None:
        raise ValueError("Baris judul ('Kode Efek') tidak ditemukan; apakah ini file kepemilikan >5% IDX/KSEI?")
    tgl = tanggal or _tanggal_judul(rows) or tanggal_dari_nama(path)
    if tgl is None:
        peringatan.append("Tanggal posisi tidak terbaca; pakai --tanggal YYYY-MM-DD.")

    investor, kini = [], None
    for r in rows[awal + 2:]:
        r = list(r) + [None] * (18 - len(r))
        kode = str(r[C['kode']]).strip().upper() if r[C['kode']] else ''
        if not kode:
            if isinstance(r[C['no']], str) and not str(r[C['no']]).strip().isdigit() and r[C['no']].strip():
                break       # mulai catatan kaki ('Keterangan', 'Hitam = ...')
            continue
        rincian = {'kustodian': (r[C['kustodian']] or '').strip() if isinstance(r[C['kustodian']], str) else '',
                   'rekening': (r[C['rekening']] or '').strip() if isinstance(r[C['rekening']], str) else '',
                   'jumlah': None}
        jml = angka(r[C['jml']])
        rincian['jumlah'] = float(jml) if jml is not None else None
        nama = (r[C['nama']] or '').strip() if isinstance(r[C['nama']], str) else ''
        if r[C['no']] is not None and nama:        # baris kepala blok
            gab = bulat(r[C['gab']])
            kini = {
                'kode': kode, 'nama': nama, 'kunci': kunci_nama(nama),
                'jumlah': gab, 'persen': angka(r[C['pct']]),
                'status': (str(r[C['status']]).strip().upper()[:1] if r[C['status']] else ''),
                'kebangsaan': str(r[C['kebangsaan']]).strip() if r[C['kebangsaan']] else '',
                'domisili': str(r[C['domisili']]).strip() if r[C['domisili']] else '',
                'rincian': [rincian],
            }
            investor.append(kini)
        elif kini is not None and kini['kode'] == kode:
            kini['rincian'].append(rincian)
    # investor yang kolom gabungan terkini kosong ('-') tidak ada di daftar posisi terkini
    aktif = [i for i in investor if i['jumlah'] is not None]
    if len(aktif) != len(investor):
        peringatan.append(f"{len(investor) - len(aktif)} investor tanpa jumlah terkini dilewati (dianggap tidak ada di daftar).")
    aktif, kembar, beda = _rapikan_kembar(aktif)
    if kembar:
        peringatan.append(f"{kembar} baris investor yang sama dengan variasi penulisan nama digabung (jumlah & persentase identik).")
    if beda:
        peringatan.append(f"{beda} investor bernama sama tetapi jumlah berbeda diberi akhiran #2, #3 (urut jumlah terbesar).")
    return {'tanggal': tgl, 'investor': aktif, 'peringatan': peringatan}


def hitung_perubahan(terakhir, baru, kode_berdata, kode_dalam_file=None, toleransi_persen=Decimal('0.005')):
    """Bandingkan daftar investor dari file dengan posisi terakhir yang tersimpan.

    terakhir: {(kode, kunci): {'jumlah': int, 'persen': Decimal|None}} -> baris tersimpan TERBARU per investor.
    baru: investor dari baca_kepemilikan()['investor'].
    kode_berdata: set kode emiten yang sudah punya catatan (selain itu investor dicatat 'AWAL', bukan 'BARU').
    Mengembalikan (perubahan[], jumlah_tanpa_perubahan). Tiap perubahan: dict(kode, kunci, jenis, jumlah, persen,
    jumlah_sebelumnya, persen_sebelumnya, investor) — investor None untuk jenis KELUAR."""
    perubahan, sama = [], 0
    sekarang = set()
    for inv in baru:
        k = (inv['kode'], inv['kunci'])
        sekarang.add(k)
        lama = terakhir.get(k)
        aktif_lama = lama is not None and lama['jumlah'] > 0
        if not aktif_lama:
            jenis = 'BARU' if inv['kode'] in kode_berdata else 'AWAL'
            perubahan.append(dict(kode=inv['kode'], kunci=inv['kunci'], jenis=jenis, jumlah=inv['jumlah'], persen=inv['persen'],
                                  jumlah_sebelumnya=lama['jumlah'] if lama else None,
                                  persen_sebelumnya=lama['persen'] if lama else None, investor=inv))
            continue
        selisih_pct = (inv['persen'] - lama['persen']) if inv['persen'] is not None and lama['persen'] is not None else None
        if inv['jumlah'] == lama['jumlah'] and (selisih_pct is None or abs(selisih_pct) < toleransi_persen):
            sama += 1
            continue
        jenis = 'NAIK' if inv['jumlah'] > lama['jumlah'] else 'TURUN' if inv['jumlah'] < lama['jumlah'] else 'PERSEN'
        perubahan.append(dict(kode=inv['kode'], kunci=inv['kunci'], jenis=jenis, jumlah=inv['jumlah'], persen=inv['persen'],
                              jumlah_sebelumnya=lama['jumlah'], persen_sebelumnya=lama['persen'], investor=inv))
    kode_file = kode_dalam_file if kode_dalam_file is not None else {i['kode'] for i in baru}
    for (kode, kunci), lama in terakhir.items():
        if kode in kode_file and (kode, kunci) not in sekarang and lama['jumlah'] > 0:
            perubahan.append(dict(kode=kode, kunci=kunci, jenis='KELUAR', jumlah=0, persen=Decimal('0'),
                                  jumlah_sebelumnya=lama['jumlah'], persen_sebelumnya=lama['persen'], investor=None, nama=lama.get('nama', kunci)))
    return perubahan, sama
