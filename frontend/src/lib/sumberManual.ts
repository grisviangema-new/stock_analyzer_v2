/** Sumber data untuk mengisi nilai indikator makro secara manual, per kode indikator.
 *  Tampil di form "Input nilai manual" (halaman Indikator makro). Tambahkan kode baru di sini bila perlu. */
export interface SumberManual {
  nama: string
  url: string
  catatan?: string
}

export interface PanduanSumber {
  saran?: string
  sumber: SumberManual[]
}

const TE = 'https://tradingeconomics.com'
const INV = 'https://www.investing.com'

const BI_SEKI: SumberManual = { nama: 'Bank Indonesia: SEKI (Statistik Ekonomi & Keuangan)', url: 'https://www.bi.go.id/id/statistik/ekonomi-keuangan/seki/default.aspx', catatan: 'bulanan' }
const BPS: SumberManual = { nama: 'Badan Pusat Statistik (BPS)', url: 'https://www.bps.go.id', catatan: 'berita resmi statistik tiap awal bulan' }
const TE_ID: SumberManual = { nama: 'Trading Economics: indikator Indonesia', url: `${TE}/indonesia/indicators`, catatan: 'ringkasan angka terbaru' }
const SBN: PanduanSumber = {
  saran: 'Isi yield penutupan hari Jumat (akhir minggu) agar konsisten dengan data mingguan.',
  sumber: [
    { nama: 'DJPPR Kemenkeu', url: 'https://www.djppr.kemenkeu.go.id', catatan: 'resmi, hasil lelang & statistik SBN' },
    { nama: 'PHEI (Penilai Harga Efek Indonesia)', url: 'https://www.phei.co.id', catatan: 'yield curve harian IBPR' },
    { nama: 'Trading Economics: Indonesia 10Y bond yield', url: `${TE}/indonesia/government-bond-yield` },
  ],
}
const MAKRO_ID: PanduanSumber = { saran: 'Isi tanggal sesuai periode data (bukan tanggal rilis) dan tulis bulan rilisnya di catatan.', sumber: [BPS, BI_SEKI, TE_ID] }

export const SUMBER_MANUAL: Record<string, PanduanSumber> = {
  BATUBARA_NEWC: {
    saran: 'Satuan USD/ton. Pakai satu sumber secara konsisten; jangan campur harga futures harian dengan rata-rata bulanan (IMF/HBA).',
    sumber: [
      { nama: 'Investing.com: Newcastle Coal Futures (data historis)', url: `${INV}/commodities/newcastle-coal-futures-historical-data`, catatan: 'harian/mingguan, paling cocok untuk input mingguan' },
      { nama: 'Trading Economics: Coal', url: `${TE}/commodity/coal`, catatan: 'harga terbaru Newcastle' },
      { nama: 'ICE: Newcastle Coal Futures', url: 'https://www.ice.com/products/243/Newcastle-Coal-Futures', catatan: 'bursa resmi kontraknya' },
      { nama: 'Kementerian ESDM: Harga Batubara Acuan (HBA)', url: 'https://www.minerba.esdm.go.id/harga_acuan', catatan: 'bulanan, patokan royalti Indonesia' },
      { nama: 'FRED: Global price of Coal, Australia (PCOALAUUSDM)', url: 'https://fred.stlouisfed.org/series/PCOALAUUSDM', catatan: 'bulanan, sama dengan sinkron otomatis' },
    ],
  },
  CPO: {
    saran: 'Satuan MYR/ton (kontrak FCPO Bursa Malaysia, bulan ketiga).',
    sumber: [
      { nama: 'Investing.com: Crude Palm Oil Futures (data historis)', url: `${INV}/commodities/palm-oil-historical-data` },
      { nama: 'Trading Economics: Palm Oil', url: `${TE}/commodity/palm-oil` },
      { nama: 'Bursa Malaysia: Crude Palm Oil Futures (FCPO)', url: 'https://www.bursamalaysia.com/trade/our_products_services/derivatives/commodity_derivatives/crude_palm_oil_futures' },
    ],
  },
  NIKEL: {
    saran: 'Satuan USD/ton (LME).',
    sumber: [
      { nama: 'Investing.com: Nickel Futures (data historis)', url: `${INV}/commodities/nickel-historical-data` },
      { nama: 'Trading Economics: Nickel', url: `${TE}/commodity/nickel` },
      { nama: 'LME: Nickel', url: 'https://www.lme.com/en/metals/non-ferrous/lme-nickel' },
    ],
  },
  BI_RATE: {
    sumber: [
      { nama: 'Bank Indonesia: BI-Rate', url: 'https://www.bi.go.id/id/statistik/indikator/bi-rate.aspx', catatan: 'resmi, berubah saat RDG bulanan' },
      { nama: 'Trading Economics: Indonesia interest rate', url: `${TE}/indonesia/interest-rate` },
    ],
  },
  SBN2Y: SBN,
  SBN5Y: SBN,
  SBN10Y: SBN,
  ID_CPI_YOY: MAKRO_ID,
  ID_CPI_MOM: MAKRO_ID,
  ID_INFLASI_INTI: MAKRO_ID,
  ID_NERACA_DAGANG: { ...MAKRO_ID, sumber: [BPS, TE_ID] },
  ID_EKSPOR: { ...MAKRO_ID, sumber: [BPS, TE_ID] },
  ID_IMPOR: { ...MAKRO_ID, sumber: [BPS, TE_ID] },
  ID_CADEV: { ...MAKRO_ID, sumber: [{ nama: 'Bank Indonesia: Cadangan Devisa', url: 'https://www.bi.go.id/id/statistik/ekonomi-keuangan/cadangan-devisa/default.aspx' }, BI_SEKI, TE_ID] },
  ID_PENJUALAN_RITEL: { ...MAKRO_ID, sumber: [{ nama: 'Bank Indonesia: Survei Penjualan Eceran', url: 'https://www.bi.go.id/id/publikasi/laporan/default.aspx' }, TE_ID] },
  ID_KEPERCAYAAN_KONSUMEN: { ...MAKRO_ID, sumber: [{ nama: 'Bank Indonesia: Survei Konsumen', url: 'https://www.bi.go.id/id/publikasi/laporan/default.aspx' }, TE_ID] },
  ID_M2: { ...MAKRO_ID, sumber: [BI_SEKI, TE_ID] },
  ID_UTANG_LN: { ...MAKRO_ID, sumber: [BI_SEKI, TE_ID] },
  ID_PMI: { ...MAKRO_ID, sumber: [{ nama: 'S&P Global PMI', url: 'https://www.pmi.spglobal.com/Public/Release/PressReleases' }, { nama: 'Trading Economics: Indonesia manufacturing PMI', url: `${TE}/indonesia/manufacturing-pmi` }] },
}

export function sumberManual(kode: string): PanduanSumber | null {
  return SUMBER_MANUAL[kode] ?? null
}
