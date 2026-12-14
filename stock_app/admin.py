"""Django Admin untuk stock_app: mendaftarkan SEMUA model otomatis, jadi data bisa diisi lewat
http://127.0.0.1:8000/admin/ selagi frontend dibangun. Model baru yang ditambahkan nanti ikut terdaftar.

Letakkan di: stock_app/admin.py
"""
from django.apps import apps
from django.contrib import admin

from .models import ProfilPerusahaan

# 1) Pendaftaran khusus (harus SEBELUM pendaftaran otomatis, supaya tidak bentrok).


@admin.register(ProfilPerusahaan)
class ProfilPerusahaanAdmin(admin.ModelAdmin):
    list_display = ['emiten', 'nama', 'kelompok_usaha', 'klasifikasi', 'is_syariah', 'is_aktif']
    list_filter = ['kelompok_usaha', 'is_syariah', 'is_aktif', 'papan_pencatatan']
    search_fields = ['emiten', 'nama']
    list_select_related = True
    list_per_page = 50


# 2) Pendaftaran otomatis untuk semua model lain.

# Tipe field yang terlalu panjang untuk kolom tabel daftar.
_TIPE_DILEWATI = {'TextField', 'JSONField', 'ImageField', 'FileField'}


def _kolom_daftar(model, maks=5):
    kolom = ['__str__']
    for f in model._meta.concrete_fields:
        if f.primary_key or f.get_internal_type() in _TIPE_DILEWATI:
            continue
        kolom.append(f.name)
        if len(kolom) > maks:
            break
    return kolom


def _daftarkan_semua():
    app = apps.get_containing_app_config(__name__)
    for model in app.get_models():
        if model in admin.site._registry:   # sudah didaftarkan secara khusus di atas
            continue
        atribut = {
            'list_display': _kolom_daftar(model),
            'list_per_page': 50,
            'list_select_related': True,    # hindari 1 query per baris untuk kolom relasi (FK)
        }
        admin.site.register(model, type(f'{model.__name__}Admin', (admin.ModelAdmin,), atribut))


_daftarkan_semua()