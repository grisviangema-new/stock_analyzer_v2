"""Endpoint untuk menjalankan proses impor/sinkron dari layar 'Impor Data'."""
from rest_framework import status as http
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .management import tugas_impor as ti
from .management import unduh_idx as ud
from .management import unggah_impor as ui


class TugasImporView(APIView):
    """GET = katalog tugas + status proses terakhir. POST {tugas:[kunci...|'semua'], kering, minggu, riwayat_tahun} = mulai."""

    def get(self, request):
        return Response({'katalog': ti.katalog(), 'urutan_semua': ti.URUTAN_SEMUA, 'job': ti.status()})

    def post(self, request):
        d = request.data
        tugas = d.get('tugas') or []
        if isinstance(tugas, str):
            tugas = [tugas]
        try:
            ti.mulai(tugas, kering=str(d.get('kering', '')).lower() in ('1', 'true', 'on'),
                     minggu=d.get('minggu') or 8, riwayat_tahun=d.get('riwayat_tahun') or 5)
        except ti.Sibuk as e:
            return Response({'detail': str(e)}, status=http.HTTP_409_CONFLICT)
        except (ValueError, TypeError) as e:
            return Response({'detail': str(e)}, status=http.HTTP_400_BAD_REQUEST)
        return Response({'katalog': ti.katalog(), 'urutan_semua': ti.URUTAN_SEMUA, 'job': ti.status()}, status=http.HTTP_202_ACCEPTED)


def _ya(v):
    return str(v or '').lower() in ('1', 'true', 'ya', 'on')


def _respons_job(extra=None, kode=http.HTTP_202_ACCEPTED):
    d = {'katalog': ti.katalog(), 'urutan_semua': ti.URUTAN_SEMUA, 'job': ti.status()}
    d.update(extra or {})
    return Response(d, status=kode)


class BerkasImporView(APIView):
    """GET = jenis berkas yang bisa diunggah + berkas yang sudah ada di tiap folder.
    POST json {jenis, nama, kode, periode, ulang, kering} = impor ulang satu berkas yang sudah ada di folder."""
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def get(self, request):
        jenis = []
        for c in ui.katalog():
            try:
                c['berkas'] = ui.daftar_berkas(c['kunci'])
            except OSError:
                c['berkas'] = []
            jenis.append(c)
        return Response({'jenis': jenis, 'sibuk': ti.sibuk()})

    def post(self, request):
        d = request.data
        try:
            if ti.sibuk():
                raise ti.Sibuk("Masih ada proses yang berjalan.")
            jenis = d.get('jenis') or ''
            path = ui.path_berkas(jenis, d.get('nama') or '')
            kode = d.get('kode') or ui.kode_dari_path(jenis, path)
            lk = ui.langkah(jenis, path, kode, d.get('periode') or '', _ya(d.get('ulang')), _ya(d.get('kering')))
            ti.mulai_perintah([lk], kering=_ya(d.get('kering')))
        except ti.Sibuk as e:
            return Response({'detail': str(e)}, status=http.HTTP_409_CONFLICT)
        except ui.Galat as e:
            return Response({'detail': str(e)}, status=http.HTTP_400_BAD_REQUEST)
        return _respons_job()


class UnggahImporView(APIView):
    """POST multipart: jenis, file (boleh banyak), kode, periode, ulang, kering. Simpan ke folder impor lalu impor tiap berkas berurutan."""
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        d = request.data
        jenis = d.get('jenis') or ''
        berkas = request.FILES.getlist('file')
        try:
            if not berkas:
                raise ui.Galat("Pilih minimal satu berkas.")
            if len(berkas) > 30:
                raise ui.Galat("Maksimal 30 berkas sekali unggah.")
            if ti.sibuk():
                raise ti.Sibuk("Masih ada proses yang berjalan; tunggu selesai lalu unggah lagi.")
            kode, periode = ui.periksa_kode(d.get('kode')), d.get('periode') or ''
            ulang, kering = _ya(d.get('ulang')), _ya(d.get('kering'))
            langkah, tersimpan = [], []
            for b in berkas:                       # semua divalidasi (nama, tipe, ukuran) sebelum ada yang disimpan
                ui.periksa_isi(ui.nama_aman(b.name), next(b.chunks(), b'')[:8], b.size, jenis)
            ui.langkah(jenis, 'x', kode, periode, ulang, kering)      # periksa opsi (mis. periode Cheat Sheet) sebelum menyimpan
            for b in berkas:
                p = ui.simpan(jenis, b, kode)
                tersimpan.append(p.replace('\\', '/').split('/')[-1])
                langkah.append(ui.langkah(jenis, p, kode, periode, ulang, kering))
            ti.mulai_perintah(langkah, kering=kering)
        except ti.Sibuk as e:
            return Response({'detail': str(e)}, status=http.HTTP_409_CONFLICT)
        except ui.Galat as e:
            return Response({'detail': str(e)}, status=http.HTTP_400_BAD_REQUEST)
        except OSError as e:
            return Response({'detail': f"Gagal menyimpan berkas di server: {e}"}, status=http.HTTP_500_INTERNAL_SERVER_ERROR)
        return _respons_job({'tersimpan': tersimpan})


class UnduhIdxView(APIView):
    """POST json {kode: 'SWAT,CASS' | '' (semua emiten aktif), tahun, periode ('' | tw1 | tw2 | tw3 | audit), kering, ulang, tanpa_impor} = unduh laporan Excel terbaru dari IDX
    ke '../file import/file lk excel' lalu impor ke database (perintah unduh_laporan_idx)."""
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def post(self, request):
        d = request.data
        try:
            if ti.sibuk():
                raise ti.Sibuk("Masih ada proses yang berjalan; tunggu selesai lalu coba lagi.")
            kode, args = ud.argumen_perintah(d.get('kode'), _ya(d.get('kering')), _ya(d.get('ulang')), _ya(d.get('tanpa_impor')), d.get('tahun'), d.get('periode'))
            judul = f"Unduh laporan IDX terbaru: {', '.join(kode) if kode else 'semua emiten aktif'}"
            ti.mulai_perintah([{'kunci': 'unduh_idx', 'judul': judul, 'perintah': 'unduh_laporan_idx', 'args': args}], kering=_ya(d.get('kering')))
        except ti.Sibuk as e:
            return Response({'detail': str(e)}, status=http.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({'detail': str(e)}, status=http.HTTP_400_BAD_REQUEST)
        return _respons_job()
