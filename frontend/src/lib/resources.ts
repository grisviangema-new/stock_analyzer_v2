// Daftar semua endpoint CRUD backend (router di urls.py) untuk halaman "Data Manual".
export interface Sumber {
  kunci: string // path di /api/
  label: string
  grup: string
  /** kolom yang ditampilkan di tabel; kosong = ditentukan otomatis dari data */
  kolom?: string[]
  /** parameter filter wajib (mis. harga-saham wajib ?emiten_kode=) */
  wajibEmiten?: boolean
  /** field penentu alamat satu data di URL (default 'id'; emiten memakai kodenya) */
  lookup?: string
}

export const SUMBER: Sumber[] = [
  { kunci: 'emiten', label: 'Profil emiten', grup: 'Master', lookup: 'emiten', kolom: ['emiten', 'nama', 'kelompok_usaha', 'sektor', 'is_aktif'] },
  { kunci: 'klasifikasi', label: 'Klasifikasi industri', grup: 'Master' },
  { kunci: 'watchlist', label: 'Watchlist & trading/investment plan', grup: 'Pasar', kolom: ['emiten_kode', 'status_display', 'jenis_display', 'zona_beli_bawah', 'zona_beli_atas', 'harga_cut_loss', 'target_1', 'harga_terakhir'] },
  { kunci: 'skenario-harga', label: 'Skenario harga (bear/base/bull)', grup: 'Pasar', kolom: ['emiten_kode', 'skenario_display', 'harga_target', 'probabilitas', 'horizon_bulan'] },
  { kunci: 'posisi-portofolio', label: 'Portofolio (posisi saham)', grup: 'Pasar', kolom: ['emiten_kode', 'jumlah_lot', 'harga_rata_rata', 'harga_terakhir', 'untung_rugi_persen'] },
  { kunci: 'aset-lain', label: 'Aset non-saham (kas, valas, deposito, ...)', grup: 'Pasar', kolom: ['jenis_display', 'nama', 'mata_uang', 'jumlah', 'nilai_idr', 'tanggal_jatuh_tempo'] },
  { kunci: 'harga-saham', label: 'Harga saham', grup: 'Pasar', wajibEmiten: true, kolom: ['tanggal', 'open', 'high', 'low', 'close', 'volume'] },
  { kunci: 'hsc', label: 'Konsentrasi kepemilikan (HSC)', grup: 'Pasar', kolom: ['emiten_kode', 'tanggal_data', 'konsentrasi_top10', 'baru', 'tanda'] },
  { kunci: 'ringkasan-saham', label: 'Ringkasan saham harian (IDX)', grup: 'Pasar', kolom: ['emiten_kode', 'tanggal', 'harga_penutupan', 'selisih', 'volume', 'nilai', 'foreign_buy', 'foreign_sell'] },
  { kunci: 'dokumen-pdf', label: 'Dokumen PDF diimpor', grup: 'Dokumen', kolom: ['emiten_kode', 'jenis_display', 'tahun', 'periode', 'jumlah_halaman', 'jumlah_catatan', 'nama_berkas'] },
  { kunci: 'catatan-laporan', label: 'Catatan laporan keuangan (PDF)', grup: 'Dokumen', kolom: ['emiten_kode', 'tahun', 'periode', 'nomor', 'judul_id', 'kategori_display', 'halaman_awal', 'jumlah_baris_angka'] },
  { kunci: 'dokumen-riset', label: 'Dokumen riset (unggahan manual)', grup: 'Dokumen', kolom: ['emiten_kode', 'cakupan_display', 'sektor', 'judul', 'kategori_display', 'sumber', 'tanggal_dokumen', 'nama_berkas', 'status_teks_display'] },
  { kunci: 'halaman-dokumen', label: 'Halaman dokumen PDF', grup: 'Dokumen', kolom: ['dokumen', 'nomor', 'bab', 'cuplikan'] },
  { kunci: 'kepemilikan-5persen', label: 'Kepemilikan >5% (KSEI, perubahan)', grup: 'Pasar', kolom: ['emiten_kode', 'nama', 'tanggal_data', 'jenis_display', 'persentase', 'jumlah_saham', 'selisih_saham'] },
  { kunci: 'dividen', label: 'Riwayat dividen', grup: 'Pasar' },
  { kunci: 'laporan-keuangan', label: 'Laporan keuangan (induk)', grup: 'Keuangan' },
  { kunci: 'laba-rugi', label: 'Laba rugi (standar)', grup: 'Keuangan' },
  { kunci: 'neraca', label: 'Neraca (standar)', grup: 'Keuangan' },
  { kunci: 'arus-kas', label: 'Arus kas', grup: 'Keuangan' },
  { kunci: 'breakdown', label: 'Rincian laporan', grup: 'Keuangan' },
  { kunci: 'laporan-perbankan', label: 'Laporan perbankan', grup: 'Laporan sektoral' },
  { kunci: 'laporan-asuransi', label: 'Laporan asuransi', grup: 'Laporan sektoral' },
  { kunci: 'laporan-pembiayaan', label: 'Laporan pembiayaan', grup: 'Laporan sektoral' },
  { kunci: 'laporan-pertambangan', label: 'Laporan pertambangan', grup: 'Laporan sektoral', kolom: ['emiten_kode', 'tahun', 'periode', 'updated_at'] },
  { kunci: 'laporan-perkebunan', label: 'Laporan perkebunan', grup: 'Laporan sektoral', kolom: ['emiten_kode', 'tahun', 'periode', 'updated_at'] },
  { kunci: 'laporan-properti', label: 'Laporan properti', grup: 'Laporan sektoral', kolom: ['emiten_kode', 'tahun', 'periode', 'updated_at'] },
  { kunci: 'laporan-retail', label: 'Laporan retail', grup: 'Laporan sektoral', kolom: ['emiten_kode', 'tahun', 'periode', 'updated_at'] },
  { kunci: 'laporan-manufaktur', label: 'Laporan manufaktur', grup: 'Laporan sektoral', kolom: ['emiten_kode', 'tahun', 'periode', 'updated_at'] },
  { kunci: 'laporan-energi-infra', label: 'Laporan energi & infrastruktur', grup: 'Laporan sektoral', kolom: ['emiten_kode', 'tahun', 'periode', 'updated_at'] },
  { kunci: 'laporan-telko-teknologi', label: 'Laporan telko & teknologi', grup: 'Laporan sektoral', kolom: ['emiten_kode', 'tahun', 'periode', 'updated_at'] },
  { kunci: 'laporan-kesehatan', label: 'Laporan kesehatan', grup: 'Laporan sektoral', kolom: ['emiten_kode', 'tahun', 'periode', 'updated_at'] },
  { kunci: 'laporan-logistik', label: 'Laporan logistik', grup: 'Laporan sektoral', kolom: ['emiten_kode', 'tahun', 'periode', 'updated_at'] },
  { kunci: 'laporan-jasa', label: 'Laporan jasa', grup: 'Laporan sektoral', kolom: ['emiten_kode', 'tahun', 'periode', 'updated_at'] },
  { kunci: 'laporan-sekuritas', label: 'Laporan sekuritas', grup: 'Laporan sektoral', kolom: ['emiten_kode', 'tahun', 'periode', 'updated_at'] },
  { kunci: 'ringkasan-keuangan', label: 'Ringkasan keuangan (generik)', grup: 'Keuangan' },
  { kunci: 'kpi-definisi', label: 'Definisi KPI', grup: 'KPI' },
  { kunci: 'kpi-nilai', label: 'Nilai KPI', grup: 'KPI' },
  { kunci: 'direksi-komisaris', label: 'Direksi & komisaris', grup: 'Korporasi' },
  { kunci: 'pemegang-saham', label: 'Pemegang saham', grup: 'Korporasi' },
  { kunci: 'anak-perusahaan', label: 'Anak perusahaan', grup: 'Korporasi' },
  { kunci: 'aset', label: 'Aset operasional', grup: 'Bisnis' },
  { kunci: 'metrik-aset', label: 'Metrik aset', grup: 'Bisnis' },
  { kunci: 'kejadian', label: 'Kejadian perusahaan', grup: 'Bisnis', kolom: ['emiten_kode', 'judul', 'status_display', 'tanggal_mulai', 'tanggal_selesai_estimasi'] },
  { kunci: 'pembaruan-kejadian', label: 'Pembaruan kejadian', grup: 'Bisnis' },
  { kunci: 'analisis-kualitatif', label: 'Investment thesis', grup: 'Analisis' },
  { kunci: 'lampiran-kualitatif', label: 'Lampiran investment thesis', grup: 'Analisis' },
  { kunci: 'proyeksi', label: 'Proyeksi laba rugi', grup: 'Analisis' },
  { kunci: 'valuasi', label: 'Valuasi', grup: 'Analisis' },
  { kunci: 'teknikal', label: 'Analisis teknikal', grup: 'Analisis' },
  { kunci: 'bandarmologi', label: 'Bandarmologi', grup: 'Analisis' },
  { kunci: 'indikator-makro', label: 'Indikator makro (katalog)', grup: 'Makro & sektor', kolom: ['kode', 'nama', 'kategori_display', 'sumber_display', 'frekuensi_asli_display', 'is_aktif', 'status_sinkron'] },
  { kunci: 'nilai-makro', label: 'Nilai indikator makro (mingguan)', grup: 'Makro & sektor', kolom: ['indikator', 'tanggal_data', 'nilai', 'sumber_tipe_display', 'catatan'] },
  { kunci: 'makro', label: 'Peristiwa makro', grup: 'Makro & sektor', kolom: ['tanggal_peristiwa', 'judul_peristiwa', 'kategori_display', 'status_display', 'tingkat_dampak_display'] },
  { kunci: 'sektor', label: 'Analisis sektor', grup: 'Makro & sektor', kolom: ['tanggal_analisis', 'nama_sektor', 'fase_siklus_display', 'outlook_display'] },
  { kunci: 'lampiran-sektor', label: 'Lampiran sektor', grup: 'Makro & sektor' },
]

export const SUMBER_MAP: Record<string, Sumber> = Object.fromEntries(SUMBER.map((s) => [s.kunci, s]))

/**
 * Peta field relasi (FK / M2M) -> endpoint tujuan. DRF OPTIONS hanya menyebut tipe 'field',
 * jadi frontend perlu tahu endpoint mana yang mengisi dropdown.
 */
const KE_EMITEN = 'emiten'
const KE_LAPORAN = 'laporan-keuangan'
export const RELASI: Record<string, Record<string, string>> = {
  emiten: { klasifikasi: 'klasifikasi' },
  watchlist: { emiten: KE_EMITEN },
  'skenario-harga': { emiten: KE_EMITEN },
  'posisi-portofolio': { emiten: KE_EMITEN },
  'harga-saham': { emiten: KE_EMITEN },
  'laporan-keuangan': { emiten: KE_EMITEN },
  'laba-rugi': { laporan_keuangan: KE_LAPORAN },
  neraca: { laporan_keuangan: KE_LAPORAN },
  'arus-kas': { laporan_keuangan: KE_LAPORAN },
  breakdown: { laporan_keuangan: KE_LAPORAN, aset_operasional: 'aset' },
  'direksi-komisaris': { emiten: KE_EMITEN },
  'pemegang-saham': { emiten: KE_EMITEN },
  'anak-perusahaan': { emiten: KE_EMITEN },
  dividen: { emiten: KE_EMITEN },
  hsc: { emiten: KE_EMITEN },
  'ringkasan-saham': { emiten: KE_EMITEN },
  'kepemilikan-5persen': { emiten: KE_EMITEN },
  'dokumen-pdf': { emiten: KE_EMITEN, laporan_keuangan: KE_LAPORAN },
  'catatan-laporan': { emiten: KE_EMITEN, dokumen: 'dokumen-pdf' },
  'halaman-dokumen': { dokumen: 'dokumen-pdf' },
  'dokumen-riset': { emiten: KE_EMITEN },
  'analisis-kualitatif': { emiten: KE_EMITEN },
  'lampiran-kualitatif': { analisis_kualitatif: 'analisis-kualitatif' },
  proyeksi: { laporan_historis: KE_LAPORAN },
  valuasi: { emiten: KE_EMITEN, laporan_dasar: KE_LAPORAN, proyeksi: 'proyeksi' },
  teknikal: { emiten: KE_EMITEN },
  bandarmologi: { emiten: KE_EMITEN },
  'nilai-makro': { indikator: 'indikator-makro' },
  makro: { sektor_diuntungkan: 'klasifikasi', sektor_dirugikan: 'klasifikasi', emiten_terkait: KE_EMITEN },
  sektor: { klasifikasi_idx: 'klasifikasi', peristiwa_makro: 'makro', top_picks: KE_EMITEN },
  'lampiran-sektor': { analisis_sektor: 'sektor' },
  aset: { emiten: KE_EMITEN, anak_perusahaan: 'anak-perusahaan' },
  'metrik-aset': { aset: 'aset' },
  kejadian: { emiten: KE_EMITEN, aset: 'aset', laporan_terdampak: KE_LAPORAN },
  'pembaruan-kejadian': { kejadian: 'kejadian' },
  'ringkasan-keuangan': { laporan_keuangan: KE_LAPORAN },
  'kpi-nilai': { emiten: KE_EMITEN, kpi: 'kpi-definisi', aset: 'aset', laporan_keuangan: KE_LAPORAN },
  'laporan-pertambangan': { laporan_keuangan: KE_LAPORAN },
  'laporan-perkebunan': { laporan_keuangan: KE_LAPORAN },
  'laporan-properti': { laporan_keuangan: KE_LAPORAN },
  'laporan-retail': { laporan_keuangan: KE_LAPORAN },
  'laporan-manufaktur': { laporan_keuangan: KE_LAPORAN },
  'laporan-energi-infra': { laporan_keuangan: KE_LAPORAN },
  'laporan-telko-teknologi': { laporan_keuangan: KE_LAPORAN },
  'laporan-kesehatan': { laporan_keuangan: KE_LAPORAN },
  'laporan-logistik': { laporan_keuangan: KE_LAPORAN },
  'laporan-jasa': { laporan_keuangan: KE_LAPORAN },
  'laporan-sekuritas': { laporan_keuangan: KE_LAPORAN },
  'laporan-perbankan': { laporan_keuangan: KE_LAPORAN },
  'laporan-asuransi': { laporan_keuangan: KE_LAPORAN },
  'laporan-pembiayaan': { laporan_keuangan: KE_LAPORAN },
}

/** Label manusiawi untuk satu baris pada dropdown relasi, tebak dari field yang ada. */
export function labelOpsi(o: Record<string, unknown>): string {
  const s = (k: string) => (typeof o[k] === 'string' || typeof o[k] === 'number' ? String(o[k]) : '')
  const kode = s('emiten_kode') || (typeof o.emiten === 'string' ? s('emiten') : '')
  if (o.tahun !== undefined) return [kode, s('tahun'), s('periode')].filter(Boolean).join(' ') || `#${s('id')}`
  const utama = s('label') || s('judul') || s('judul_peristiwa') || s('nama_sektor') || s('nama')
  if (kode && utama) return `${kode} — ${utama}`
  if (utama) return s('kode') ? `${s('kode')} — ${utama}` : utama
  return kode || s('kode') || (s('tanggal_analisis') ? `${s('tanggal_analisis')} #${s('id')}` : `#${s('id')}`)
}

/** Field relasi banyak-ke-banyak (nilainya array id). */
export const MULTI = new Set([
  'sektor_diuntungkan', 'sektor_dirugikan', 'emiten_terkait',
  'klasifikasi_idx', 'peristiwa_makro', 'top_picks', 'laporan_terdampak',
])
