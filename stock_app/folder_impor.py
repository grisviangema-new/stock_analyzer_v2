"""Lokasi folder file yang diimpor.

Semua file sumber diletakkan di folder "file import" (di folder proyek), satu subfolder per jenis:
  file import/file lk excel           file xlsx laporan keuangan resmi IDX (XBRL)
  file import/file lk pdf             pdf laporan keuangan lengkap dengan catatan + surat penjelasan BEI
  file import/file cheat sheet        workbook Cheat Sheet
  file import/file hsc                pengumuman High Shareholding Concentration (pdf)
  file import/file annual report/KODE laporan tahunan (pdf) per emiten + surat penjelasan
Bila subfolder baru belum ada, dipakai folder lama di akar proyek dengan nama yang sama (kompatibilitas).
"""
import os

NAMA_INDUK = 'file import'


def folder_impor(nama, base=None, alias=()):
    """Folder 'file import/<nama>'. `alias` = nama lama yang dipakai bila folder baru belum ada (kompatibilitas)."""
    if base is None:
        from django.conf import settings
        base = str(settings.BASE_DIR)
    baru = os.path.join(base, NAMA_INDUK, nama)
    if os.path.isdir(baru):
        return baru
    for lama in (nama,) + tuple(alias):
        for kandidat in (os.path.join(base, NAMA_INDUK, lama), os.path.join(base, lama)):
            if os.path.isdir(kandidat):
                return kandidat
    return baru
