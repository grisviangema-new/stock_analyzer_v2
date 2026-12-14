"""Penyimpanan hasil baca PDF (laporan keuangan, surat penjelasan, laporan tahunan) ke database.

Dipakai oleh perintah import_laporan_pdf dan import_annual_report. Parsing murni ada di idx_pdf.py.
"""
import os

from django.db import transaction

try:
    from . import idx_pdf
    from ..models import CatatanLaporan, DokumenPdf, HalamanDokumen, LaporanKeuangan, ProfilPerusahaan
except ImportError:  # pragma: no cover
    import idx_pdf  # noqa


class Galat(Exception):
    pass


def _bersih(s):
    return (s or '').replace('\x00', '')


def daftar_emiten():
    return list(ProfilPerusahaan.objects.values_list('emiten', 'nama'))


def impor_pdf(path, jenis_folder='laporan_keuangan', kode=None, ulang=False, kering=False, ocr_semua=False):
    """Baca & simpan satu PDF. Mengembalikan dict ringkasan; Galat bila emiten tidak dapat dikenali / PDF tak terbaca."""
    if not ulang and not kering and not ocr_semua:
        # cepat: berkas yang sama persis (hash) sudah diimpor -> tidak perlu dibaca ulang
        ada = DokumenPdf.objects.filter(hash_berkas=idx_pdf.hash_berkas(path)).select_related('emiten').first()
        if ada:
            return {'kode': ada.emiten.emiten, 'jenis': ada.jenis, 'tahun': ada.tahun, 'periode': ada.periode,
                    'halaman': ada.jumlah_halaman, 'catatan': ada.catatan.count(), 'status': 'dilewati (file yang sama sudah diimpor)'}
    try:
        h = idx_pdf.urai_dokumen(path, daftar_emiten(), jenis_folder, kode_paksa=kode.upper() if kode else None,
                                   ocr_semua=ocr_semua)
    except idx_pdf.GagalBacaPdf as e:
        raise Galat(str(e)) from e
    if not h['kode']:
        raise Galat("emiten tidak dikenali dari isi PDF. Letakkan file di subfolder berkode emiten (mis. .../BULL/file.pdf) "
                    "atau pakai --kode.")
    emiten = ProfilPerusahaan.objects.filter(emiten=h['kode']).first()
    if not emiten:
        raise Galat(f"emiten {h['kode']} belum ada di database.")
    ringkas = {'kode': h['kode'], 'jenis': h['jenis'], 'tahun': h['tahun'], 'periode': h['periode'],
               'halaman': h['jumlah_halaman'], 'catatan': len(h['catatan']), 'status': '',
               'halaman_ocr': h.get('halaman_ocr', []), 'halaman_kosong': h.get('halaman_kosong', [])}
    if kering:
        ringkas['status'] = 'simulasi'
        return ringkas

    sama = DokumenPdf.objects.filter(emiten=emiten, hash_berkas=h['hash']).first()
    if sama and not ulang and not ocr_semua:
        ringkas['status'] = 'dilewati (file yang sama sudah diimpor)'
        return ringkas
    kunci = dict(emiten=emiten, jenis=h['jenis'], tahun=h['tahun'], periode=h['periode'] or '')
    if h['jenis'] == 'surat':
        kunci['judul'] = h['judul'][:300]
    lama = DokumenPdf.objects.filter(**kunci)
    if sama:
        lama = lama | DokumenPdf.objects.filter(pk=sama.pk)
    lk = None
    if h['tahun'] and h['periode']:
        lk = LaporanKeuangan.objects.filter(emiten=emiten, tahun=h['tahun'], periode=h['periode']).order_by('-is_konsolidasi').first()

    with transaction.atomic():
        diganti = lama.count()
        lama.delete()
        dok = DokumenPdf.objects.create(
            emiten=emiten, jenis=h['jenis'], tahun=h['tahun'], periode=h['periode'] or '', tanggal_periode=h['tanggal_periode'],
            judul=h['judul'][:300], nama_berkas=os.path.basename(path)[:255], hash_berkas=h['hash'],
            jumlah_halaman=h['jumlah_halaman'], laporan_keuangan=lk)
        bab = h.get('bab') or []
        halaman = []
        for i, teks in enumerate(h['halaman'], 1):
            kiri_kanan = idx_pdf.pisah_dua_kolom(teks) if h['jenis'] != 'laporan_keuangan' else None
            halaman.append(HalamanDokumen(
                dokumen=dok, nomor=i, bab=(bab[i - 1] if i - 1 < len(bab) else '')[:40], teks=_bersih(teks),
                teks_id=_bersih(kiri_kanan[0]) if kiri_kanan else '', teks_en=_bersih(kiri_kanan[1]) if kiri_kanan else ''))
        HalamanDokumen.objects.bulk_create(halaman, batch_size=100)
        CatatanLaporan.objects.bulk_create([
            CatatanLaporan(
                dokumen=dok, emiten=emiten, nomor=c['nomor'], judul_id=c['judul_id'][:300], judul_en=c['judul_en'][:300],
                kategori=c['kategori'], penting=c['penting'], halaman_awal=c['halaman_awal'], halaman_akhir=c['halaman_akhir'],
                teks=_bersih(c['teks']), teks_id=_bersih(c['teks_id']), teks_en=_bersih(c['teks_en']), baris_angka=c['baris_angka'])
            for c in h['catatan']], batch_size=50)
    ringkas['status'] = 'diperbarui' + (f" (menggantikan {diganti} versi lama)" if diganti else '') if diganti else 'dibuat'
    ringkas['terhubung_lk'] = bool(lk)
    if dok.jenis == 'laporan_keuangan':
        try:       # segmen -> Breakdown bila laporan periodenya ada; kegagalannya tidak membatalkan impor
            from .simpan_segmen_pdf import simpan_segmen_pdf
            ringkas['segmen_pdf'] = simpan_segmen_pdf(dok)[1]
        except Exception as ex:
            ringkas['segmen_pdf'] = f'dilewati ({type(ex).__name__}: {ex})'
    return ringkas
