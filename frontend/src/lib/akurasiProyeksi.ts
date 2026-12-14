// Perbandingan proyeksi laba rugi (Bear/Base/Bull) dengan angka aktual. Murni (tanpa React) agar mudah diuji.
// Semua angka dalam satuan penuh dan mata uang yang sama. EPS dalam Rp per lembar.

import type { SknId } from './analisisHitung'

export type KunciBanding = 'pendapatan' | 'cogs' | 'labaKotor' | 'labaBersih' | 'eps'

export type NilaiBanding = Record<KunciBanding, number | null>

export const BARIS_BANDING: { kunci: KunciBanding; nama: string; masukRataRata: boolean }[] = [
  { kunci: 'pendapatan', nama: 'Pendapatan', masukRataRata: true },
  { kunci: 'cogs', nama: 'COGS', masukRataRata: false },
  { kunci: 'labaKotor', nama: 'Laba kotor', masukRataRata: true },
  { kunci: 'labaBersih', nama: 'Laba bersih', masukRataRata: true },
  { kunci: 'eps', nama: 'EPS (Rp)', masukRataRata: true },
]

/** posisi aktual terhadap rentang proyeksi (nilai terkecil..terbesar dari skenario yang diisi) */
export type Posisi = 'DALAM' | 'ATAS' | 'BAWAH' | 'TUNGGAL' | null

export interface BarisHasil {
  kunci: KunciBanding
  nama: string
  /** target tiap skenario, sudah dikali faktor waktu (pro-rata bila tahun belum selesai) */
  target: Partial<Record<SknId, number | null>>
  aktual: number | null
  /** (aktual - acuan) / |acuan| x 100; acuan = Base, atau rata-rata skenario yang ada bila tidak ada Base */
  selisihPersen: number | null
  terdekat: SknId | null
  posisi: Posisi
  masukRataRata: boolean
}

export interface HasilBanding {
  /** bulan/12, 1 = tahun penuh */
  faktor: number
  baris: BarisHasil[]
  /** rata-rata |selisih %| dari pendapatan, laba kotor, laba bersih, EPS yang tersedia */
  rataSelisih: number | null
  nilai: 'AKURAT' | 'CUKUP' | 'MELESET' | null
}

const SKN_URUT: SknId[] = ['BEAR', 'BASE', 'BULL']

/** `bulan` = jumlah bulan realisasi (12 = laporan tahunan). Target dikali bulan/12 (anggapan sebaran merata; musiman tidak diperhitungkan). */
export function bandingkan(proyeksi: Partial<Record<SknId, NilaiBanding>>, aktual: NilaiBanding, bulan: number): HasilBanding {
  const faktor = Math.min(12, Math.max(1, bulan)) / 12
  const ada = SKN_URUT.filter((s) => proyeksi[s])
  const baris: BarisHasil[] = BARIS_BANDING.map((b) => {
    const target: Partial<Record<SknId, number | null>> = {}
    for (const s of ada) {
      const v = proyeksi[s]![b.kunci]
      target[s] = v === null ? null : v * faktor
    }
    const a = aktual[b.kunci]
    const nilaiAda = ada.map((s) => target[s]).filter((v): v is number => v !== null && v !== undefined)
    let selisih: number | null = null
    let terdekat: SknId | null = null
    let posisi: Posisi = null
    if (a !== null && nilaiAda.length > 0) {
      const acuan = target.BASE ?? nilaiAda.reduce((x, y) => x + y, 0) / nilaiAda.length
      selisih = Math.abs(acuan) > 1e-9 ? ((a - acuan) / Math.abs(acuan)) * 100 : null
      let jarak = Infinity
      for (const s of ada) {
        const t = target[s]
        if (t === null || t === undefined) continue
        if (Math.abs(a - t) < jarak) { jarak = Math.abs(a - t); terdekat = s }
      }
      if (nilaiAda.length === 1) posisi = 'TUNGGAL'
      else {
        const lo = Math.min(...nilaiAda), hi = Math.max(...nilaiAda)
        posisi = a > hi ? 'ATAS' : a < lo ? 'BAWAH' : 'DALAM'
      }
    }
    return { kunci: b.kunci, nama: b.nama, target, aktual: a, selisihPersen: selisih, terdekat, posisi, masukRataRata: b.masukRataRata }
  })
  const dipakai = baris.filter((r) => r.masukRataRata && r.selisihPersen !== null).map((r) => Math.abs(r.selisihPersen as number))
  const rata = dipakai.length > 0 ? dipakai.reduce((x, y) => x + y, 0) / dipakai.length : null
  return { faktor, baris, rataSelisih: rata, nilai: rata === null ? null : rata <= 10 ? 'AKURAT' : rata <= 25 ? 'CUKUP' : 'MELESET' }
}
