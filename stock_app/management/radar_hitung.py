"""Hitungan murni untuk Radar Pasar (tanpa Django, mudah diuji).

Input: dict kode -> list[(tanggal, close, volume)] terurut naik.
"""
from datetime import date, timedelta
from statistics import median

MIN_HARGA = 50
MIN_SEKTOR = 5


def _close_sampai(seri, batas):
    """Close terakhir dengan tanggal <= batas, atau None."""
    hasil = None
    for t, c, _v in seri:
        if t <= batas:
            hasil = c
        else:
            break
    return hasil


def perubahan_emiten(seri, tgl_akhir):
    """Persen perubahan 1 minggu, 1 bulan, YTD untuk satu emiten; None bila tak aktif."""
    if not seri:
        return None
    t, c, v = seri[-1]
    if t < tgl_akhir - timedelta(days=10) or c is None or c < MIN_HARGA or not v:
        return None
    dasar = {
        '1w': _close_sampai(seri, tgl_akhir - timedelta(days=7)),
        '1m': _close_sampai(seri, tgl_akhir - timedelta(days=30)),
        'ytd': _close_sampai(seri, date(tgl_akhir.year - 1, 12, 31)),
    }
    out = {'close': float(c)}
    for k, b in dasar.items():
        out[k] = None if not b else round((float(c) / float(b) - 1) * 100, 2)
    return out


def hitung_radar(harga, tgl_akhir, top=8):
    """Kembalikan gainers/losers per jendela, naik-turun, dan semua perubahan per emiten."""
    per = {}
    for kode, seri in harga.items():
        p = perubahan_emiten(seri, tgl_akhir)
        if p:
            per[kode] = p
    hasil = {'jumlah_emiten': len(per), 'per_emiten': per, 'naik_turun': {}, 'gainers': {}, 'losers': {}}
    for w in ('1w', '1m', 'ytd'):
        ada = [(k, p[w]) for k, p in per.items() if p[w] is not None]
        hasil['naik_turun'][w] = {
            'naik': sum(1 for _, x in ada if x > 0),
            'turun': sum(1 for _, x in ada if x < 0),
            'tetap': sum(1 for _, x in ada if x == 0),
        }
        urut = sorted(ada, key=lambda a: a[1])
        mk = lambda a: {'kode': a[0], 'persen': a[1], 'close': per[a[0]]['close']}
        hasil['losers'][w] = [mk(a) for a in urut[:top] if a[1] < 0]
        hasil['gainers'][w] = [mk(a) for a in reversed(urut[-top:]) if a[1] > 0]
    return hasil


def panas_sektor(per_emiten, sektor_per_kode, minimal=MIN_SEKTOR):
    """Median perubahan per sektor; sektor dengan emiten < minimal dilewati."""
    kelompok = {}
    for kode, p in per_emiten.items():
        s = sektor_per_kode.get(kode)
        if s:
            kelompok.setdefault(s, []).append(p)
    hasil = []
    for s, daftar in kelompok.items():
        if len(daftar) < minimal:
            continue
        row = {'sektor': s, 'jumlah': len(daftar)}
        for w in ('1w', '1m', 'ytd'):
            vals = [p[w] for p in daftar if p[w] is not None]
            row[w] = round(median(vals), 2) if vals else None
        hasil.append(row)
    hasil.sort(key=lambda r: (r['1m'] is None, -(r['1m'] or 0)))
    return hasil


def pertumbuhan_yoy(sekarang, lalu):
    if sekarang is None or lalu in (None, 0):
        return None
    return round((float(sekarang) - float(lalu)) / abs(float(lalu)) * 100, 1)


URUT_PERIODE = {'Q1': 1, 'Q2': 2, 'Q3': 3, 'Q4': 4}


def cakupan_laporan(baris, kode_aktif, maks_daftar=400):
    """Seberapa banyak emiten aktif yang sudah punya laporan keuangan periode terbaru.

    baris: iterable (kode, tahun, periode) semua laporan; kode_aktif: kumpulan kode emiten aktif.
    Periode acuan = periode terbaru yang sudah dimiliki minimal 0,5% emiten aktif (min. 3), supaya satu-dua
    laporan yang salah tanggal/terbit sangat awal tidak dijadikan acuan."""
    terakhir = {}
    for kode, tahun, periode in baris:
        if kode not in kode_aktif:
            continue
        k = (tahun, URUT_PERIODE.get(periode, 0))
        if kode not in terakhir or k > terakhir[kode]:
            terakhir[kode] = k
    n_aktif = len(kode_aktif)
    per_periode = {}
    for k in terakhir.values():
        per_periode[k] = per_periode.get(k, 0) + 1
    urut = sorted(per_periode, reverse=True)
    acuan = None
    for k in urut:
        # emiten yang laporan terakhirnya periode k ATAU lebih baru
        if sum(per_periode[x] for x in urut if x >= k) >= max(3, n_aktif * 0.005):
            acuan = k
            break
    label = lambda k: f"Q{k[1]} {k[0]}" if k[1] else str(k[0])   # noqa: E731
    sudah = sorted(kode for kode, k in terakhir.items() if acuan and k >= acuan)
    belum = sorted(kode for kode in kode_aktif if not (acuan and terakhir.get(kode, (0, 0)) >= acuan))
    sebaran = [{'label': label(k), 'jumlah': per_periode[k]} for k in urut[:4]]
    lain = sum(per_periode[k] for k in urut[4:])
    if lain:
        sebaran.append({'label': 'lebih lama', 'jumlah': lain})
    tanpa = n_aktif - len(terakhir)
    if tanpa:
        sebaran.append({'label': 'belum ada laporan', 'jumlah': tanpa})
    return {
        'periode': label(acuan) if acuan else None,
        'emiten_aktif': n_aktif, 'sudah': len(sudah), 'belum': len(belum),
        'persen': round(len(sudah) / n_aktif * 100, 1) if n_aktif else None,
        'sebaran': sebaran, 'kode_belum': belum[:maks_daftar],
    }
