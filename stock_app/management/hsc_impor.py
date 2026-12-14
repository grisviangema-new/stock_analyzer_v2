"""Simpan hasil baca pengumuman HSC ke database (dipakai perintah import_hsc dan endpoint upload)."""
import os
import tempfile
from decimal import Decimal

from django.db import transaction

from . import idx_hsc
from ..models import KonsentrasiKepemilikan, ProfilPerusahaan


def impor_hsc_dari_path(path, kering=False):
    return simpan_hsc(idx_hsc.urai(idx_hsc.baca_teks(path)), kering)


def impor_hsc_dari_upload(berkas, kering=False):
    """`berkas` = UploadedFile Django."""
    fd, tmp = tempfile.mkstemp(suffix='.pdf')
    try:
        with os.fdopen(fd, 'wb') as f:
            for chunk in berkas.chunks():
                f.write(chunk)
        return impor_hsc_dari_path(tmp, kering)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def simpan_hsc(h, kering=False):
    """Mengembalikan ringkasan {tersimpan, diperbarui, tidak_dikenal[], ...}. Aman diulang (kunci: emiten + tanggal data)."""
    ringkasan = {
        'nomor': h['nomor'], 'tanggal_data': h['tanggal_data'], 'tanggal_pengumuman': h['tanggal_pengumuman'],
        'jumlah_baris': len(h['baris']), 'tersimpan': 0, 'diperbarui': 0, 'tidak_dikenal': [], 'peringatan': list(h['peringatan']),
        'kering': kering,
    }
    if not h['baris'] or h['tanggal_data'] is None:
        ringkasan['peringatan'].append("Tidak ada yang disimpan.")
        return ringkasan
    peta = {e.emiten: e for e in ProfilPerusahaan.objects.filter(emiten__in=[b['kode'] for b in h['baris']])}
    with transaction.atomic():
        for b in h['baris']:
            e = peta.get(b['kode'])
            if e is None:
                ringkasan['tidak_dikenal'].append(b['kode'])
                continue
            if kering:
                ringkasan['tersimpan'] += 1
                continue
            _, dibuat = KonsentrasiKepemilikan.objects.update_or_create(
                emiten=e, tanggal_data=h['tanggal_data'],
                defaults=dict(tanggal_pengumuman=h['tanggal_pengumuman'], nomor_pengumuman=h['nomor'] or '',
                              konsentrasi_top10=Decimal(str(b['persen'])), baru=b['baru'], tanda=b['tanda']))
            ringkasan['tersimpan' if dibuat else 'diperbarui'] += 1
    return ringkasan
