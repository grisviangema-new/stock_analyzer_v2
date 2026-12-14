"""Uji cepat sync_profiles untuk 5 emiten pilihan (memakai logika yang sama persis dengan sync_profiles).
Pemakaian: python manage.py test_sync_profiles"""
from .sync_profiles import Command as SyncProfilesCommand

SAHAM_UJI = 'BBCA,BBRI,ASII,TLKM,UNVR'


class Command(SyncProfilesCommand):
    help = f"Uji scraping profil untuk {SAHAM_UJI}"

    def handle(self, *args, **o):
        o.update(emiten=SAHAM_UJI, batas=0, rapikan_data=False, hanya_baru=False, lanjutkan=False)
        super().handle(*args, **o)
