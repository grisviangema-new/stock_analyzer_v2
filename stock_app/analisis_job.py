"""Menjalankan `analisis_ai` untuk satu dokumen di thread latar (tombol 'Jalankan analisis AI' di aplikasi).
Satu analisis dalam satu waktu (Ollama hanya melayani satu model berat sekaligus). Log dibaca lewat API status."""
import threading
import time
from datetime import datetime

from django.core.management import call_command
from django.db import connections

_kunci = threading.Lock()
_job = None
BATAS_LOG = 30_000


class Sibuk(Exception):
    pass


class _Log:
    def __init__(self, job):
        self.job = job

    def write(self, s):
        if s:
            self.job['log'] = (self.job['log'] + s)[-BATAS_LOG:]
        return len(s or '')

    def flush(self):
        pass

    def isatty(self):
        return False


def _jalankan(job, args):
    log = _Log(job)
    try:
        # stdout/stderr khusus perintah (bukan redirect global, yang akan menelan log server Django di thread lain)
        call_command('analisis_ai', *args, stdout=log, stderr=log)
        job['status'] = 'selesai'
    except SystemExit as e:
        job['status'] = 'selesai' if not e.code else 'gagal'
    except Exception as e:  # CommandError (Ollama mati, model belum ada) dsb.
        job['status'] = 'gagal'
        job['galat'] = str(e)
        log.write(f"\n[GAGAL] {e}\n")
    finally:
        job['selesai'] = datetime.now().isoformat(timespec='seconds')
        connections.close_all()


def mulai(dokumen_id, ulang=False):
    global _job
    with _kunci:
        if _job and _job['status'] == 'berjalan':
            raise Sibuk("Masih ada analisis AI yang berjalan.")
        args = ['--dokumen', str(int(dokumen_id)), '--tampilkan-ditolak'] + (['--ulang'] if ulang else [])
        _job = {'id': int(time.time() * 1000), 'dokumen': int(dokumen_id), 'status': 'berjalan', 'log': '', 'galat': '',
                'mulai': datetime.now().isoformat(timespec='seconds'), 'selesai': None}
        threading.Thread(target=_jalankan, args=(_job, args), daemon=True).start()
        return _job


def status():
    return _job
