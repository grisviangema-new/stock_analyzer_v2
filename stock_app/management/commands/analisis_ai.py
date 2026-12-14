"""Analisis dokumen PDF yang sudah diimpor - teliti, bukan kreatif.

  python manage.py analisis_ai --cek                        # periksa Ollama & model
  python manage.py analisis_ai --kode BULL                  # semua dokumen BULL, semua topik
  python manage.py analisis_ai --kode BULL --topik perubahan_angka pelanggan_utama   # hanya yang dihitung program (tanpa AI, cepat)
  python manage.py analisis_ai --kode BULL --topik kebijakan ringkasan
  python manage.py analisis_ai --dokumen 3 --ulang          # satu dokumen; ganti hasil lama
  python manage.py analisis_ai --kode BULL --kering         # tampilkan bahan yang akan dibaca, tanpa memanggil model

Dua jenis topik:
  * Dihitung PROGRAM dari tabel catatan (tanpa model): perubahan_angka (baris yang berubah besar vs pembanding) dan
    pelanggan_utama (pelanggan >= 10% pendapatan). Angka & baris sumbernya dicocokkan ke teks dokumen.
  * Dibaca MODEL lokal (Ollama): risiko, dividen, utang, kebijakan (perubahan metode pencatatan), ringkasan (per catatan), dst.
    Hanya temuan yang LOLOS PEMERIKSAAN yang disimpan: kutipan harus ada harfiah di dokumen dan setiap angka harus ada di teks sumber
    (diperiksa kode, bukan model). Suhu 0, seed tetap. Model: OLLAMA_MODEL (default qwen2.5:7b).
"""
from django.core.management.base import BaseCommand, CommandError

from stock_app import ai_lokal as ai
from stock_app import idx_pdf
from stock_app.models import CatatanLaporan, DokumenPdf, HalamanDokumen, TemuanAI

TIDAK_DIRANGKUM = ('kebijakan_akuntansi', 'estimasi', 'umum')
MAKS_RINGKAS = 5500        # karakter awal tiap catatan yang dirangkum
MAKS_KEBIJAKAN = 18000     # karakter cuplikan kata-kunci kebijakan yang dibaca model
MAKS_PERUBAHAN = 30        # jumlah sorotan perubahan angka per dokumen


def _label(c):
    return f"Catatan {c.nomor} · {c.judul_id}"[:60]


def tugas_topik(dok, topik):
    """Topik berbasis model -> [(sumber, [(halaman, teks)])]; tiap tugas dibaca model terpisah."""
    judul, _, kategori, kunci = ai.TOPIK[topik]
    if dok.jenis == 'surat':
        if topik != 'surat':
            return []
        return [('Surat', [(h.nomor, h.teks) for h in dok.halaman.order_by('nomor')])]
    if topik == 'surat':
        return []
    if topik == 'ringkasan':
        if dok.jenis != 'laporan_keuangan':
            return []
        hasil = []
        for c in CatatanLaporan.objects.filter(dokumen=dok).order_by('nomor'):
            if c.kategori in TIDAK_DIRANGKUM or len(c.teks or '') < 150:
                continue
            teks = (c.teks_id or c.teks)[:MAKS_RINGKAS]
            hasil.append((_label(c), [(c.halaman_awal, f"CATATAN {c.nomor}. {c.judul_id}\n{teks}")]))
        return hasil
    if topik == 'kebijakan':
        cuplik = []
        for h in dok.halaman.order_by('nomor'):
            kk = idx_pdf.pisah_dua_kolom(h.teks) if dok.jenis == 'laporan_keuangan' else None
            skor, cp = ai.petikan_kata_kunci(kk[0] if kk else (h.teks_id or h.teks), kunci)
            if skor:
                cuplik.append((skor, h.nomor, cp))
        cuplik.sort(key=lambda x: -x[0])
        pilih, total = [], 0
        for skor, n, cp in cuplik:
            if total + len(cp) > MAKS_KEBIJAKAN:
                continue
            pilih.append((n, cp))
            total += len(cp)
        pilih.sort()
        return [(f"Halaman {pilih[0][0]}-{pilih[-1][0]}", pilih)] if pilih else []
    if dok.jenis == 'laporan_keuangan':
        if not kategori:
            return []
        hasil, nomor = [], []
        for c in CatatanLaporan.objects.filter(dokumen=dok, kategori__in=kategori).order_by('nomor'):
            nomor.append(c.nomor)
            hasil.append((c.halaman_awal, f"CATATAN {c.nomor}. {c.judul_id}\n{c.teks_id or c.teks}"))
        return [(('Catatan ' + ', '.join(map(str, nomor)))[:60], hasil)] if hasil else []
    if not kunci:
        return []
    hal = [(h.nomor, h.teks_id or h.teks) for h in dok.halaman.order_by('nomor')]
    pilih = ai.pilih_halaman(hal, kunci)
    ambil = dict(hal)
    return [(f"Halaman {pilih[0]}-{pilih[-1]}", [(n, ambil[n]) for n in pilih])] if pilih else []


# bahan_topik dipertahankan untuk pemanggil lama: gabungan semua tugas
def bahan_topik(dok, topik):
    tugas = tugas_topik(dok, topik)
    return [b for _, bahan in tugas for b in bahan], (tugas[0][0] if tugas else '')


def temuan_kode(dok, topik):
    """Topik yang dihitung program -> [{pernyataan, kutipan, halaman, angka, sumber}] (kutipan = baris asli di dokumen)."""
    if dok.jenis != 'laporan_keuangan':
        return []
    catatan = list(CatatanLaporan.objects.filter(dokumen=dok).order_by('nomor'))
    halaman = {h.nomor: ai.alnum(h.teks) for h in HalamanDokumen.objects.filter(dokumen=dok)}

    def letak(c, kutip):
        k = ai.alnum(kutip)
        return next((n for n in range(c.halaman_awal, c.halaman_akhir + 1) if k in halaman.get(n, '')), None)

    hasil = []
    if topik == 'perubahan_angka':
        kandidat = []
        for c in catatan:
            if c.kategori in TIDAK_DIRANGKUM or not ai.punya_kolom_periode(c.teks):
                continue
            kandidat += [(r['skor'], c, r) for r in ai.perubahan_baris(c.baris_angka)]
        kandidat.sort(key=lambda x: -x[0])
        for _, c, r in kandidat:
            if len(hasil) >= MAKS_PERUBAHAN:
                break
            kutip = ai.cari_baris(c.teks, [r['cur'], r['prev']])
            hal = letak(c, kutip) if kutip else None
            angka = [ai.fmt_angka(r['cur']), ai.fmt_angka(r['prev'])]
            if hal is None or not ai.angka_valid(angka, kutip)[0]:
                continue
            nama = r['label'] + (f" ({r['grup']})" if r['grup'] and not r['grup'].rstrip().endswith(':') else '')
            pers = f" ({r['persen']:+.1f}%)".replace('.', ',') if r['persen'] is not None else ' (pembanding nol)'
            hasil.append({
                'pernyataan': f"{c.judul_id} - {nama}: {'naik' if r['selisih'] > 0 else 'turun'} dari {angka[1]} menjadi {angka[0]}{pers}. "
                              f"(kolom pertama dibanding kolom kedua pada tabel)",
                'kutipan': kutip, 'halaman': hal, 'angka': angka, 'sumber': _label(c)})
    elif topik == 'pelanggan_utama':
        lihat = set()
        for c in catatan:
            for r in ai.pelanggan_utama(c.judul_id, c.baris_angka):
                if (ai.alnum(r['label']), r['cur']) in lihat:
                    continue
                kutip = ai.cari_baris(c.teks, r['nilai'][:1])
                hal = letak(c, kutip) if kutip else None
                angka = [ai.fmt_angka(r['cur']), ai.fmt_angka(r['total'])]
                if hal is None or not ai.angka_valid(angka, c.teks)[0]:
                    continue
                lihat.add((ai.alnum(r['label']), r['cur']))
                pers = '%.1f' % r['persen']
                pers = pers.replace('.', ',')
                hasil.append({
                    'pernyataan': f"{r['label'][:120]}: {angka[0]} atau {pers}% dari jumlah {angka[1]} ({c.judul_id}).",
                    'kutipan': kutip, 'halaman': hal, 'angka': angka, 'sumber': _label(c)})
    return hasil


class Command(BaseCommand):
    help = "Analisis dokumen PDF: sorotan dihitung program + pembacaan AI lokal (Ollama), semua diverifikasi terhadap teks sumber."

    def add_arguments(self, parser):
        parser.add_argument('--cek', action='store_true', help="Periksa koneksi Ollama dan model, lalu keluar.")
        parser.add_argument('--kode', help="Kode emiten.")
        parser.add_argument('--dokumen', type=int, help="ID dokumen.")
        parser.add_argument('--topik', nargs='+', choices=sorted(ai.TOPIK), help="Topik (default: semua yang relevan).")
        parser.add_argument('--ulang', action='store_true', help="Analisis ulang dan ganti hasil lama (model sama).")
        parser.add_argument('--kering', action='store_true', help="Hanya tampilkan bahan yang akan dibaca.")
        parser.add_argument('--tampilkan-ditolak', action='store_true', help="Tampilkan alasan temuan yang ditolak.")

    def handle(self, *a, **o):
        cfg = ai.konfigurasi()
        if o['cek']:
            ok, pesan = ai.ollama_siap(cfg)
            self.stdout.write(f"Ollama {cfg['url']}  model {cfg['model']}: {pesan}")
            return
        qs = DokumenPdf.objects.select_related('emiten')
        if o['dokumen']:
            qs = qs.filter(pk=o['dokumen'])
        if o['kode']:
            qs = qs.filter(emiten__emiten__iexact=o['kode'])
        if not qs.exists():
            raise CommandError("Tidak ada dokumen yang cocok. Impor PDF lebih dulu (import_laporan_pdf / import_annual_report).")
        dipilih = o['topik'] or list(ai.TOPIK)
        urut = [t for t in dipilih if t in ai.KODE_SAJA] + [t for t in dipilih if t not in ai.KODE_SAJA]
        siap = False
        for dok in qs:
            self.stdout.write(f"\n== {dok.emiten.emiten} | {dok.get_jenis_display()} | {dok.tahun} {dok.periode} | {dok.judul[:60]}")
            for topik in urut:
                if topik in ai.KODE_SAJA:
                    hasil = temuan_kode(dok, topik)
                    if o['kering']:
                        self.stdout.write(f"  [{topik}] {len(hasil)} sorotan (dihitung program)")
                        continue
                    TemuanAI.objects.filter(dokumen=dok, topik=topik).delete()
                    TemuanAI.objects.bulk_create([
                        TemuanAI(dokumen=dok, emiten=dok.emiten, topik=topik, pernyataan=t['pernyataan'], kutipan=t['kutipan'],
                                 halaman=t['halaman'], angka=t['angka'], sumber=t['sumber'][:60], model='kode') for t in hasil])
                    if hasil:
                        self.stdout.write(f"  [{topik}] {len(hasil)} sorotan (dihitung program, tanpa AI)")
                    continue
                tugas = tugas_topik(dok, topik)
                if not tugas:
                    continue
                if o['kering']:
                    self.stdout.write(f"  [{topik}] {len(tugas)} tugas, {sum(len(t) for _, b in tugas for _, t in b):,} karakter")
                    continue
                if not o['ulang'] and TemuanAI.objects.filter(dokumen=dok, topik=topik, model=cfg['model']).exists():
                    self.stdout.write(f"  [{topik}] sudah dianalisis (pakai --ulang untuk mengganti)")
                    continue
                if not siap:
                    ok, pesan = ai.ollama_siap(cfg)
                    if not ok:
                        raise CommandError(pesan)
                    siap = True
                diterima, ditolak = [], []
                for i, (sumber, bahan) in enumerate(tugas, 1):
                    for kel in ai.kelompokkan(bahan):
                        sumber_halaman = {}
                        for h, t in kel:
                            sumber_halaman[h] = sumber_halaman.get(h, '') + '\n' + t
                        try:
                            mentah = ai.tanya(ai.susun_pesan(topik, kel), cfg)
                        except ai.GagalAI as e:
                            raise CommandError(str(e))
                        d, x = ai.saring_temuan(mentah, sumber_halaman)
                        diterima += [(t, sumber) for t in d]
                        ditolak += x
                    if len(tugas) > 8 and i % 10 == 0:
                        self.stdout.write(f"    ... {i}/{len(tugas)}")
                TemuanAI.objects.filter(dokumen=dok, topik=topik, model=cfg['model']).delete()
                TemuanAI.objects.bulk_create([
                    TemuanAI(dokumen=dok, emiten=dok.emiten, topik=topik, pernyataan=t['pernyataan'], kutipan=t['kutipan'],
                             halaman=t['halaman'], angka=t['angka'], sumber=s[:60], model=cfg['model'])
                    for t, s in diterima])
                ket = tugas[0][0] if len(tugas) == 1 else f"{len(tugas)} bagian"
                self.stdout.write(f"  [{topik}] {ket}: {len(diterima)} temuan terverifikasi, {len(ditolak)} ditolak")
                if o['tampilkan_ditolak']:
                    for alasan, t in ditolak[:10]:
                        self.stdout.write(f"      ditolak: {alasan} | {str(t.get('pernyataan'))[:80]}")
