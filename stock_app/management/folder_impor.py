"""Lokasi folder file yang diimpor.

Semua file sumber diletakkan di folder "file import" SATU TINGKAT DI ATAS folder proyek (sejajar dengan folder proyek),
satu subfolder per jenis:
  ../file import/file lk excel           file xlsx laporan keuangan resmi IDX (XBRL)
  ../file import/file lk pdf             pdf laporan keuangan lengkap dengan catatan + surat penjelasan BEI
  ../file import/file cheat sheet        workbook Cheat Sheet
  ../file import/file hsc                pengumuman High Shareholding Concentration (pdf)
  ../file import/file annual report/KODE laporan tahunan (pdf) per emiten + surat penjelasan
Lokasinya bisa diganti lewat IMPORT_DIR di .env (settings.IMPORT_DIR).

Kompatibilitas: bila folder di lokasi baru belum ada, dipakai folder lama di dalam proyek
('<proyek>/file import/<nama>' atau '<proyek>/<nama>'). `mulai.ps1` / `kelola.ps1` memindahkan folder lama secara otomatis.
"""
import os

NAMA_INDUK = 'file import'


def folder_induk(base=None):
    """Folder induk 'file import'. Tanpa `base`: settings.IMPORT_DIR. Dengan `base` (folder proyek): <induk proyek>/file import."""
    if base is None:
        from django.conf import settings
        return str(getattr(settings, 'IMPORT_DIR', os.path.join(os.path.dirname(str(settings.BASE_DIR)), NAMA_INDUK)))
    return os.path.join(os.path.dirname(os.path.abspath(base)), NAMA_INDUK)


def folder_impor(nama, base=None, alias=()):
    """Folder '<file import>/<nama>'. `base` = folder proyek (default settings.BASE_DIR).
    `alias` = nama lama yang dipakai bila folder dengan nama baru belum ada (kompatibilitas)."""
    if base is None:
        from django.conf import settings
        proyek = str(settings.BASE_DIR)
        induk = folder_induk()
    else:
        proyek = str(base)
        induk = folder_induk(base)
    nama_semua = (nama,) + tuple(alias)
    kandidat = [os.path.join(induk, n) for n in nama_semua]
    kandidat += [os.path.join(proyek, NAMA_INDUK, n) for n in nama_semua]   # lokasi lama: di dalam proyek
    kandidat += [os.path.join(proyek, n) for n in nama_semua]               # lokasi paling lama: akar proyek
    for k in kandidat:
        if os.path.isdir(k):
            return k
    return kandidat[0]
