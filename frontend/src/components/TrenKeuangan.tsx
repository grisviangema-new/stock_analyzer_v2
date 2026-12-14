import { useMemo, useState, type ReactNode } from 'react'
import { useKeuangan } from '@/hooks/useApi'
import { Badge, Card, Empty, Muat, Tabs } from '@/components/ui'
import DataTable from '@/components/DataTable'
import ProyeksiVsAktual from '@/components/ProyeksiVsAktual'
import GrafikKeuangan, { PALET, type BarisLaporan, type JenisGrafik, type ModeGrafik, type SeriKeu } from '@/components/GrafikKeuangan'
import { angka, namaSkala, persen, tanggal, uang, warnaTanda, type UnitUang } from '@/lib/format'
import type { BlokAngka, InfoRasio, KeuanganRespons, PeriodeKeuangan } from '@/lib/types'

type Basis = 'kumulatif' | 'kuartal'
type Rentang = 'semua' | 'tahunan' | '8'
type Bagian = 'ringkasan' | 'laba' | 'neraca' | 'kas' | 'qoq' | 'rasio' | 'tabel'

const BAGIAN: { id: Bagian; label: string }[] = [
  { id: 'ringkasan', label: 'Kesehatan keuangan' },
  { id: 'laba', label: 'Laba rugi' },
  { id: 'neraca', label: 'Neraca & aset' },
  { id: 'kas', label: 'Arus kas' },
  { id: 'qoq', label: 'Q-o-Q' },
  { id: 'rasio', label: 'Rasio' },
  { id: 'tabel', label: 'Tabel' },
]

interface Item { kunci: string; nama: string; blok: 'laba_rugi' | 'neraca' | 'arus_kas'; bantuan?: string }
interface Kelompok { nama: string; item: Item[] }

const KEL_LABA: Kelompok[] = [
  { nama: 'Pendapatan & laba', item: [
    { kunci: 'penjualan', nama: 'Pendapatan', blok: 'laba_rugi' },
    { kunci: 'laba_kotor', nama: 'Laba kotor', blok: 'laba_rugi' },
    { kunci: 'laba_usaha', nama: 'Laba usaha (EBIT)', blok: 'laba_rugi' },
    { kunci: 'ebitda', nama: 'EBITDA', blok: 'laba_rugi' },
    { kunci: 'laba_sebelum_pajak', nama: 'Laba sebelum pajak', blok: 'laba_rugi' },
    { kunci: 'laba_bersih', nama: 'Laba bersih', blok: 'laba_rugi' },
    { kunci: 'laba_bersih_induk', nama: 'Laba bersih induk', blok: 'laba_rugi' },
    { kunci: 'laba_bersih_disesuaikan', nama: 'Laba bersih disesuaikan', blok: 'laba_rugi', bantuan: 'Laba bersih dikurangi pos non-operasional/sekali jalan' },
  ] },
  { nama: 'Beban', item: [
    { kunci: 'cogs', nama: 'Beban pokok', blok: 'laba_rugi' },
    { kunci: 'beban_operasional', nama: 'Beban operasional', blok: 'laba_rugi' },
    { kunci: 'beban_keuangan', nama: 'Beban keuangan', blok: 'laba_rugi' },
    { kunci: 'beban_pajak', nama: 'Beban pajak', blok: 'laba_rugi' },
  ] },
]
const KEL_NERACA: Kelompok[] = [
  { nama: 'Aset', item: [
    { kunci: 'total_aset', nama: 'Total aset', blok: 'neraca' },
    { kunci: 'aset_lancar', nama: 'Aset lancar', blok: 'neraca' },
    { kunci: 'aset_tetap', nama: 'Aset tetap', blok: 'neraca' },
    { kunci: 'kas', nama: 'Kas & setara kas', blok: 'neraca' },
    { kunci: 'piutang_usaha', nama: 'Piutang usaha', blok: 'neraca' },
    { kunci: 'persediaan', nama: 'Persediaan', blok: 'neraca' },
    { kunci: 'goodwill', nama: 'Goodwill', blok: 'neraca' },
  ] },
  { nama: 'Liabilitas', item: [
    { kunci: 'total_liabilitas', nama: 'Total liabilitas', blok: 'neraca' },
    { kunci: 'liabilitas_lancar', nama: 'Liabilitas lancar', blok: 'neraca' },
    { kunci: 'liabilitas_jangka_panjang', nama: 'Liabilitas jangka panjang', blok: 'neraca' },
    { kunci: 'utang_berbunga', nama: 'Utang berbunga', blok: 'neraca' },
  ] },
  { nama: 'Ekuitas', item: [
    { kunci: 'total_ekuitas', nama: 'Total ekuitas', blok: 'neraca' },
    { kunci: 'ekuitas_induk', nama: 'Ekuitas induk', blok: 'neraca' },
  ] },
]
const KEL_KAS: Kelompok[] = [
  { nama: 'Arus kas', item: [
    { kunci: 'cfo', nama: 'Operasi (CFO)', blok: 'arus_kas' },
    { kunci: 'cfi', nama: 'Investasi (CFI)', blok: 'arus_kas' },
    { kunci: 'cff', nama: 'Pendanaan (CFF)', blok: 'arus_kas' },
    { kunci: 'perubahan_kas', nama: 'Perubahan kas bersih', blok: 'arus_kas' },
  ] },
  { nama: 'Kas bebas & penggunaan', item: [
    { kunci: 'fcf', nama: 'Arus kas bebas (FCF)', blok: 'arus_kas', bantuan: 'CFO dikurangi capex' },
    { kunci: 'capex', nama: 'Capex', blok: 'arus_kas' },
    { kunci: 'dividen_dibayar', nama: 'Dividen dibayar', blok: 'arus_kas' },
  ] },
]

const AWAL_LABA = ['penjualan', 'laba_kotor', 'laba_bersih_induk']
const AWAL_NERACA = ['total_aset', 'total_liabilitas', 'total_ekuitas']
const AWAL_KAS = ['cfo', 'cfi', 'cff', 'fcf']
const AWAL_RASIO = ['margin_bersih', 'roe', 'roa']
const MAKS_SERI = 8

type Tampilan = 'IDR' | 'USD' | 'asli'

/** Kurs USD/IDR untuk satu periode: kurs isian pengguna; kalau tidak ada, kurs yang dicantumkan di laporan USD itu
 *  (kurs konversi pada tanggal pelaporan, dari file IDX); kalau tidak ada juga, kurs terkini indikator makro. */
function kursPeriode(p: PeriodeKeuangan, kursUmum: number | null, kursManual: number | null): number | null {
  if (kursManual) return kursManual
  if (p.mata_uang === 'USD' && p.kurs_laporan) return p.kurs_laporan
  return kursUmum
}

/** Konversi laporan IDR <-> USD (nilai uang dikali/dibagi kurs; rasio & jumlah saham tidak berubah). */
function konversi(p: PeriodeKeuangan, target: Tampilan, kursUmum: number | null, kursManual: number | null = null): PeriodeKeuangan {
  const kurs = kursPeriode(p, kursUmum, kursManual)
  const bisa = (p.mata_uang === 'USD' || p.mata_uang === 'IDR') && target !== 'asli' && p.mata_uang !== target
  if (!bisa || !kurs) return { ...p, mata_uang_asli: p.mata_uang, kurs: null }
  const faktor = target === 'IDR' ? kurs : 1 / kurs
  const k = (b: BlokAngka, kecuali: string[] = []): BlokAngka =>
    Object.fromEntries(Object.entries(b).map(([a, v]) => [a, v === null || kecuali.includes(a) ? v : v * faktor]))
  return {
    ...p, mata_uang: target, mata_uang_asli: p.mata_uang, kurs,
    laba_rugi: k(p.laba_rugi), neraca: k(p.neraca, ['saham']), arus_kas: k(p.arus_kas),
    laba_rugi_kuartal: k(p.laba_rugi_kuartal), arus_kas_kuartal: k(p.arus_kas_kuartal),
  }
}

/** Hitung ulang angka kuartal berdiri sendiri dari angka kumulatif SETELAH konversi (kuartal sebelumnya harus semata uang). */
function hitungKuartal(daftar: PeriodeKeuangan[]): PeriodeKeuangan[] {
  const peta = new Map(daftar.map((p) => [`${p.tahun}-${p.periode}`, p]))
  const sebelumnya: Record<string, string> = { Q2: 'Q1', Q3: 'Q2', Q4: 'Q3' }
  const beda = (a: BlokAngka, b: BlokAngka | null): BlokAngka =>
    Object.fromEntries(Object.entries(a).map(([k, v]) => [k, b === null ? null : (v === null || b[k] === null || b[k] === undefined ? null : v - (b[k] as number))]))
  return daftar.map((p) => {
    if (p.periode === 'Q1') return { ...p, laba_rugi_kuartal: p.laba_rugi, arus_kas_kuartal: p.arus_kas }
    const pr = peta.get(`${p.tahun}-${sebelumnya[p.periode]}`)
    const ok = pr && pr.mata_uang === p.mata_uang
    return { ...p, laba_rugi_kuartal: beda(p.laba_rugi, ok ? pr.laba_rugi : null), arus_kas_kuartal: beda(p.arus_kas, ok ? pr.arus_kas : null) }
  })
}

const SEL = 'rounded-md border border-slate-300 bg-white px-2 py-1 text-sm'

function fmtRasio(v: number | null | undefined, satuan: InfoRasio['satuan']): string {
  if (v === null || v === undefined) return '—'
  if (satuan === '%') return persen(v, 1)
  if (satuan === 'x') return `${angka(v, 2)}x`
  return `${angka(v, 0)} hari`
}

// ---------- kotak centang ----------

function PilihData({ kelompok, warna, dipilih, setDipilih }: {
  kelompok: { nama: string; item: { kunci: string; nama: string; bantuan?: string }[] }[]
  warna: Record<string, string>
  dipilih: string[]
  setDipilih: (v: string[]) => void
}) {
  const penuh = dipilih.length >= MAKS_SERI
  const ubah = (k: string) => setDipilih(dipilih.includes(k) ? dipilih.filter((x) => x !== k) : [...dipilih, k])
  return (
    <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
      {kelompok.map((g) => {
        const kunci = g.item.map((i) => i.kunci)
        const semuaAda = kunci.every((k) => dipilih.includes(k))
        return (
          <fieldset key={g.nama} className="rounded-md border border-slate-200 p-2">
            <legend className="px-1 text-xs font-semibold text-slate-600">{g.nama}</legend>
            <div className="mb-1 flex gap-3 text-xs">
              <button type="button" className="text-sky-700 hover:underline"
                onClick={() => setDipilih([...dipilih, ...kunci.filter((k) => !dipilih.includes(k))].slice(0, MAKS_SERI))}>
                pilih semua
              </button>
              <button type="button" className="text-slate-500 hover:underline" onClick={() => setDipilih(dipilih.filter((k) => !kunci.includes(k)))}>
                kosongkan
              </button>
              {semuaAda && <span className="text-slate-400">semua terpilih</span>}
            </div>
            {g.item.map((i) => {
              const aktif = dipilih.includes(i.kunci)
              return (
                <label key={i.kunci} title={i.bantuan}
                  className={`flex items-center gap-2 py-0.5 text-sm ${!aktif && penuh ? 'cursor-not-allowed text-slate-300' : 'cursor-pointer text-slate-700'}`}>
                  <input type="checkbox" checked={aktif} disabled={!aktif && penuh} onChange={() => ubah(i.kunci)} />
                  <span className="inline-block h-2.5 w-2.5 rounded-sm" style={{ background: warna[i.kunci] }} />
                  {i.nama}
                </label>
              )
            })}
          </fieldset>
        )
      })}
    </div>
  )
}

function Pilihan<T extends string>({ label, nilai, opsi, onUbah }: {
  label: string; nilai: T; opsi: { id: T; teks: string }[]; onUbah: (v: T) => void
}) {
  return (
    <label className="text-xs text-slate-600">
      {label}<br />
      <select className={SEL} value={nilai} onChange={(e) => onUbah(e.target.value as T)}>
        {opsi.map((o) => <option key={o.id} value={o.id}>{o.teks}</option>)}
      </select>
    </label>
  )
}

// ---------- bagian: kesehatan keuangan ----------

const WARNA_LABEL = { Sehat: 'hijau', Cukup: 'kuning', Waspada: 'merah' } as const

function Kesehatan({ d, periode }: { d: KeuanganRespons; periode: PeriodeKeuangan[] }) {
  const kes = d.kesehatan!
  const katalog = Object.fromEntries((d.katalog_rasio ?? []).map((r) => [r.kunci, r]))
  const p = kes.pemeriksaan
  const fs = kes.f_score
  const terakhir = periode[periode.length - 1]
  const lalu = periode.find((x) => x.tahun === terakhir.tahun - 1 && x.periode === terakhir.periode)
  const kelompok = [...new Set((d.katalog_rasio ?? []).filter((r) => r.berlaku).map((r) => r.kelompok))]

  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-2">
        <Card judul={`Pemeriksaan kesehatan (${kes.periode})`}
          aksi={<Badge warna={WARNA_LABEL[p.label as keyof typeof WARNA_LABEL] ?? 'abu'}>{p.label}</Badge>}>
          <p className="mb-2 text-sm text-slate-600">Lulus {p.lulus} dari {p.dinilai} pemeriksaan yang datanya tersedia.</p>
          <ul className="divide-y divide-slate-100">
            {p.daftar.map((x) => {
              const info = katalog[x.kunci]
              return (
                <li key={x.kunci} className="flex items-center justify-between gap-2 py-1.5 text-sm" title={info?.penjelasan}>
                  <span>{x.nama} <span className="text-xs text-slate-400">({x.ambang})</span></span>
                  <span className="flex items-center gap-2">
                    <span className="tabular-nums text-slate-600">{info ? fmtRasio(x.nilai, info.satuan) : angka(x.nilai, 2)}</span>
                    <Badge warna={x.lulus === null ? 'abu' : x.lulus ? 'hijau' : 'merah'}>
                      {x.lulus === null ? 'n/a' : x.lulus ? 'lulus' : 'tidak'}
                    </Badge>
                  </span>
                </li>
              )
            })}
          </ul>
          {!d.rasio_standar && (
            <p className="mt-2 text-xs text-slate-500">
              Emiten kelompok {d.kelompok_usaha?.toLowerCase()}: rasio lancar, cakupan bunga, dan sejenisnya tidak berlaku.
              Untuk bank, lihat juga tab KPI (CAR, NPL, NIM, dst).
            </p>
          )}
        </Card>

        <Card judul="Piotroski F-Score"
          aksi={<Badge warna={fs.tafsir === 'Kuat' ? 'hijau' : fs.tafsir === 'Sedang' ? 'kuning' : fs.tafsir === 'Lemah' ? 'merah' : 'abu'}>
            {fs.skor}/{fs.dinilai} · {fs.tafsir}
          </Badge>}>
          <p className="mb-2 text-sm text-slate-600">
            Sembilan uji tren profitabilitas, leverage, dan efisiensi dibanding periode yang sama tahun lalu. Skor 8–9 kuat, 0–2 lemah.
          </p>
          <ul className="divide-y divide-slate-100">
            {fs.komponen.map((k) => (
              <li key={k.kode} className="flex items-center justify-between py-1.5 text-sm">
                <span>{k.nama}</span>
                <Badge warna={k.lulus === null ? 'abu' : k.lulus ? 'hijau' : 'merah'}>{k.lulus === null ? 'n/a' : k.lulus ? 'ya' : 'tidak'}</Badge>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Card judul={`Rasio keuangan (${terakhir.label}${lalu ? ` vs ${lalu.label}` : ''})`}>
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {kelompok.map((kel) => (
            <div key={kel} className="rounded-lg border border-slate-200 p-3">
              <h3 className="mb-1 flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
                <span>{kel}</span>
                {lalu && <span className="font-normal normal-case text-slate-400">{terakhir.label} · {lalu.label}</span>}
              </h3>
              <table className="w-full text-sm">
                <tbody>
                  {(d.katalog_rasio ?? []).filter((r) => r.berlaku && r.kelompok === kel).map((r) => {
                    const v = terakhir.rasio[r.kunci]
                    const v0 = lalu?.rasio[r.kunci]
                    const selisih = v !== null && v !== undefined && v0 !== null && v0 !== undefined ? v - v0 : null
                    const baik = selisih === null || r.arah_baik === 'netral' ? null : (r.arah_baik === 'naik' ? selisih > 0 : selisih < 0)
                    const panah = selisih === null || selisih === 0 ? '' : selisih > 0 ? '▲' : '▼'
                    return (
                      <tr key={r.kunci} className="border-t border-slate-100" title={r.penjelasan}>
                        <td className="py-1 pr-2 leading-tight">{r.nama}</td>
                        <td className="whitespace-nowrap py-1 text-right font-medium tabular-nums">{r.kunci === 'cakupan_bunga' && terakhir.tanpa_beban_bunga && (v === null || v === undefined) ? 'tanpa bunga' : fmtRasio(v, r.satuan)}</td>
                        <td className="hidden whitespace-nowrap py-1 pl-2 text-right text-xs tabular-nums text-slate-400 sm:table-cell">{lalu ? fmtRasio(v0, r.satuan) : ''}</td>
                        <td className={`w-4 py-1 pl-1 text-right text-xs ${baik === null ? 'text-slate-400' : baik ? 'text-emerald-600' : 'text-rose-600'}`} title={baik === null ? undefined : baik ? 'membaik' : 'memburuk'}>{panah}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          ))}
        </div>
        <p className="mt-2 text-xs text-slate-400">▲▼ arah perubahan (hijau membaik, merah memburuk). Arahkan kursor ke nama rasio untuk penjelasan.</p>
        {terakhir.yoy_basis === 'fy' && (
          <p className="mt-3 rounded bg-sky-50 px-3 py-2 text-xs text-sky-800">
            Pertumbuhan (YoY) {terakhir.label} dibandingkan dengan tahun penuh {terakhir.tahun - 1} karena laporan {terakhir.periode} {terakhir.tahun - 1} belum ada di database:
            pendapatan, laba, dan arus kas periode ini disetahunkan (× 12/{terakhir.bulan}); aset dan ekuitas dibandingkan dengan akhir tahun {terakhir.tahun - 1}.
            Tambahkan laporan {terakhir.periode} {terakhir.tahun - 1} agar perbandingannya periode yang sama.
          </p>
        )}
        {terakhir.yoy_basis == null && (
          <p className="mt-3 rounded bg-amber-50 px-3 py-2 text-xs text-amber-800">
            Pertumbuhan belum bisa dihitung karena belum ada laporan tahun sebelumnya sebagai pembanding.
          </p>
        )}
        {terakhir.fcf_perkiraan && (
          <p className="mt-2 rounded bg-amber-50 px-3 py-2 text-xs text-amber-800">
            Capex belum diisi, jadi margin arus kas bebas dan capex/CFO diperkirakan dari arus kas investasi total (kasar: mencakup investasi non-aset-tetap).
            Isi capex pada Tambah &amp; ubah laporan → arus kas untuk angka yang tepat.
          </p>
        )}
        {terakhir.tanpa_beban_bunga && (
          <p className="mt-2 text-xs text-slate-500">Emiten ini tidak mencatat beban bunga pada periode ini, sehingga cakupan bunga tidak terhingga dan dianggap lulus.</p>
        )}
        <p className="mt-3 text-xs text-slate-500">
          Rasio laba terhadap aset/ekuitas dan perputaran disetahunkan (laporan Q3 dikali 12/9). Hasil adalah alat bantu analisis, bukan rekomendasi investasi.
        </p>
      </Card>
    </div>
  )
}



/** Urutan pos seperti laporan keuangan pada umumnya (tebal = subtotal/total, masuk = rincian). */
interface PosLaporan { kunci: string; nama: string; blok: Item['blok']; tebal?: boolean; masuk?: boolean }
const LAPORAN_LABA: PosLaporan[] = [
  { kunci: 'penjualan', nama: 'Pendapatan / penjualan', blok: 'laba_rugi', tebal: true },
  { kunci: 'cogs', nama: 'Beban pokok pendapatan', blok: 'laba_rugi' },
  { kunci: 'laba_kotor', nama: 'Laba kotor', blok: 'laba_rugi', tebal: true },
  { kunci: 'beban_operasional', nama: 'Beban operasional', blok: 'laba_rugi' },
  { kunci: 'laba_usaha', nama: 'Laba usaha (EBIT)', blok: 'laba_rugi', tebal: true },
  { kunci: 'ebitda', nama: 'EBITDA', blok: 'laba_rugi', masuk: true },
  { kunci: 'beban_keuangan', nama: 'Beban keuangan', blok: 'laba_rugi' },
  { kunci: 'laba_sebelum_pajak', nama: 'Laba sebelum pajak', blok: 'laba_rugi', tebal: true },
  { kunci: 'beban_pajak', nama: 'Beban pajak', blok: 'laba_rugi' },
  { kunci: 'laba_bersih', nama: 'Laba bersih', blok: 'laba_rugi', tebal: true },
  { kunci: 'laba_bersih_induk', nama: 'Laba bersih induk', blok: 'laba_rugi', masuk: true },
  { kunci: 'laba_bersih_disesuaikan', nama: 'Laba bersih disesuaikan', blok: 'laba_rugi', masuk: true },
]
const LAPORAN_NERACA: PosLaporan[] = [
  { kunci: 'kas', nama: 'Kas & setara kas', blok: 'neraca', masuk: true },
  { kunci: 'piutang_usaha', nama: 'Piutang usaha', blok: 'neraca', masuk: true },
  { kunci: 'persediaan', nama: 'Persediaan', blok: 'neraca', masuk: true },
  { kunci: 'aset_lancar', nama: 'Total aset lancar', blok: 'neraca', tebal: true },
  { kunci: 'aset_tetap', nama: 'Aset tetap (bersih)', blok: 'neraca', masuk: true },
  { kunci: 'goodwill', nama: 'Goodwill', blok: 'neraca', masuk: true },
  { kunci: 'total_aset', nama: 'TOTAL ASET', blok: 'neraca', tebal: true },
  { kunci: 'liabilitas_lancar', nama: 'Liabilitas jangka pendek', blok: 'neraca', masuk: true },
  { kunci: 'liabilitas_jangka_panjang', nama: 'Liabilitas jangka panjang', blok: 'neraca', masuk: true },
  { kunci: 'utang_berbunga', nama: 'Utang berbunga (memo)', blok: 'neraca', masuk: true },
  { kunci: 'total_liabilitas', nama: 'TOTAL LIABILITAS', blok: 'neraca', tebal: true },
  { kunci: 'ekuitas_induk', nama: 'Ekuitas pemilik induk', blok: 'neraca', masuk: true },
  { kunci: 'total_ekuitas', nama: 'TOTAL EKUITAS', blok: 'neraca', tebal: true },
]
const LAPORAN_KAS: PosLaporan[] = [
  { kunci: 'cfo', nama: 'Arus kas dari aktivitas operasi', blok: 'arus_kas', tebal: true },
  { kunci: 'cfi', nama: 'Arus kas dari aktivitas investasi', blok: 'arus_kas', tebal: true },
  { kunci: 'capex', nama: 'Capex (pembelian aset tetap)', blok: 'arus_kas', masuk: true },
  { kunci: 'cff', nama: 'Arus kas dari aktivitas pendanaan', blok: 'arus_kas', tebal: true },
  { kunci: 'dividen_dibayar', nama: 'Dividen dibayar', blok: 'arus_kas', masuk: true },
  { kunci: 'perubahan_kas', nama: 'Kenaikan (penurunan) kas bersih', blok: 'arus_kas', tebal: true },
  { kunci: 'fcf', nama: 'Arus kas bebas (FCF)', blok: 'arus_kas', masuk: true },
]

// ---------- bantu: nilai per item & perbandingan kuartal ----------

const URUT_Q: Record<string, number> = { Q1: 1, Q2: 2, Q3: 3, Q4: 4 }
const idxQ = (p: PeriodeKeuangan) => p.tahun * 4 + (URUT_Q[p.periode] ?? 4) - 1
const labelQ = (idx: number) => `${Math.floor(idx / 4)} Q${(idx % 4) + 1}`

function nilaiItem(p: PeriodeKeuangan, i: Item, basis: Basis): number | null {
  const blok = i.blok === 'laba_rugi' ? (basis === 'kuartal' ? p.laba_rugi_kuartal : p.laba_rugi)
    : i.blok === 'arus_kas' ? (basis === 'kuartal' ? p.arus_kas_kuartal : p.arus_kas) : p.neraca
  return blok[i.kunci] ?? null
}

function PerbandinganKuartal({ semua, item, basis, mataUang }: {
  semua: PeriodeKeuangan[]; item: Item[]; basis: Basis; mataUang: string
}) {
  const terbaru = semua[semua.length - 1]
  if (!terbaru || item.length === 0) return null
  const sebelum = semua.find((p) => idxQ(p) === idxQ(terbaru) - 1)
  return (
    <Card judul={`Kuartal sebelumnya vs terbaru${sebelum ? ` (${sebelum.label} → ${terbaru.label})` : ''}`}>
      {!sebelum ? (
        <p className="text-sm text-slate-500">
          Laporan kuartal sebelum {terbaru.label} ({labelQ(idxQ(terbaru) - 1)}) belum ada di database. Letakkan file laporannya di folder “../file import/file laporan keuangan” lalu jalankan impor.
        </p>
      ) : (
        <>
          <table className="min-w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-xs text-slate-500">
                <th className="px-2 py-1.5 font-medium">Data</th>
                <th className="px-2 py-1.5 text-right font-medium">{sebelum.label}</th>
                <th className="px-2 py-1.5 text-right font-medium">{terbaru.label}</th>
                <th className="px-2 py-1.5 text-right font-medium">Selisih</th>
                <th className="px-2 py-1.5 text-right font-medium">{basis === 'kuartal' ? 'Q-o-Q' : 'Perubahan'}</th>
              </tr>
            </thead>
            <tbody>
              {item.map((i) => {
                const a = nilaiItem(sebelum, i, basis)
                const b = nilaiItem(terbaru, i, basis)
                const sel = a !== null && b !== null ? b - a : null
                const pct = sel !== null && a !== null && a !== 0 ? (sel / Math.abs(a)) * 100 : null
                return (
                  <tr key={i.kunci} className="border-b border-slate-50">
                    <td className="px-2 py-1.5">{i.nama}</td>
                    <td className="px-2 py-1.5 text-right tabular-nums">{uang(a, 1, mataUang)}</td>
                    <td className="px-2 py-1.5 text-right font-medium tabular-nums">{uang(b, 1, mataUang)}</td>
                    <td className={`px-2 py-1.5 text-right tabular-nums ${warnaTanda(sel)}`}>{uang(sel, 1, mataUang)}</td>
                    <td className={`px-2 py-1.5 text-right tabular-nums ${warnaTanda(pct)}`}>{persen(pct, 1)}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
          <p className="mt-2 text-xs text-slate-500">
            {basis === 'kumulatif'
              ? `Angka laba rugi/arus kas sesuai laporan (kumulatif: ${sebelum.bulan} bulan vs ${terbaru.bulan} bulan), sehingga selisihnya bukan kinerja satu kuartal. Pilih “Per kuartal” pada Basis angka, atau buka tab Q-o-Q, untuk perbandingan kuartal berdiri sendiri.`
              : 'Angka per kuartal berdiri sendiri (kumulatif dikurangi kuartal sebelumnya). Kosong bila kuartal pembentuknya belum ada di database.'}
          </p>
        </>
      )}
    </Card>
  )
}

// ---------- bagian: perbandingan kuartal ke kuartal (Q-o-Q) ----------

function BagianQoQ({ semua, mataUang, unit }: { semua: PeriodeKeuangan[]; mataUang: string; unit: UnitUang }) {
  const kelompok = [...KEL_LABA, ...KEL_NERACA, ...KEL_KAS]
  const [dipilih, setDipilih] = useState<string[]>(['penjualan', 'laba_kotor', 'laba_bersih_induk'])
  const [jenis, setJenis] = useState<JenisGrafik>('garis')
  const [jumlah, setJumlah] = useState<'4' | '8' | '12' | '16'>('8')
  const [sembunyiKosong, setSembunyiKosong] = useState(true)
  const flat = kelompok.flatMap((g) => g.item)
  const warna = useMemo(() => Object.fromEntries(flat.map((i, idx) => [i.kunci, PALET[idx % PALET.length]])), [flat])
  if (semua.length === 0) return null

  const peta = new Map(semua.map((p) => [idxQ(p), p]))
  const akhir = idxQ(semua[semua.length - 1])
  const n = Number(jumlah)
  // 'sembunyiKosong': ambil N kuartal terakhir yang laporannya ada (kuartal tanpa laporan dilewati); selain itu deret kuartal berurutan
  const ada = [...peta.keys()].sort((a, b) => a - b)
  const idxs = sembunyiKosong ? ada.slice(-n) : Array.from({ length: n }, (_, k) => akhir - n + 1 + k)
  const butuhKuartalLalu = idxs
    .map((x) => peta.get(x))
    .filter((p): p is PeriodeKeuangan => !!p && p.periode !== 'Q1' && !peta.has(idxQ(p) - 1))
    .map((p) => `${p.label} (butuh ${labelQ(idxQ(p) - 1)})`)
  const terpilih = flat.filter((i) => dipilih.includes(i.kunci))
  const nilai = (idx: number, i: Item) => { const p = peta.get(idx); return p ? nilaiItem(p, i, 'kuartal') : null }
  const seriNilai: SeriKeu[] = terpilih.map((i) => ({
    kunci: i.kunci, nama: i.nama, warna: warna[i.kunci], putus: flat.indexOf(i) >= PALET.length, data: idxs.map((x) => nilai(x, i)),
  }))
  const seriPersen: SeriKeu[] = terpilih.map((i) => ({
    kunci: i.kunci, nama: i.nama, warna: warna[i.kunci], putus: flat.indexOf(i) >= PALET.length,
    data: idxs.map((x) => {
      const a = nilai(x - 1, i)
      const b = nilai(x, i)
      return a === null || b === null || a === 0 ? null : ((b - a) / Math.abs(a)) * 100
    }),
  }))
  const label = idxs.map(labelQ)
  const adaNilai = seriNilai.some((s) => s.data.some((v) => v !== null))

  return (
    <div className="space-y-4">
      <Card judul="Pilih data untuk dibandingkan kuartal ke kuartal"
        aksi={
          <div className="flex gap-3">
            <Pilihan label="Jumlah kuartal" nilai={jumlah} onUbah={setJumlah} opsi={[{ id: '4', teks: '4 kuartal' }, { id: '8', teks: '8 kuartal' }, { id: '12', teks: '12 kuartal' }, { id: '16', teks: '16 kuartal' }]} />
            <Pilihan label="Jenis grafik" nilai={jenis} onUbah={(v) => setJenis(v === 'tumpuk' ? 'batang' : v)} opsi={[{ id: 'garis', teks: 'Garis' }, { id: 'batang', teks: 'Batang' }]} />
          </div>
        }>
        <PilihData kelompok={kelompok} warna={warna} dipilih={dipilih} setDipilih={setDipilih} />
        <p className="mt-2 text-xs text-slate-500">
          Laba rugi dan arus kas memakai angka kuartal berdiri sendiri (kumulatif dikurangi kuartal sebelumnya); neraca memakai posisi akhir kuartal.
          Kuartal yang laporan pembentuknya belum ada di database dibiarkan kosong. Menambah file laporan Q1/Q2 dari IDX akan mengisinya.
        </p>
        <label className="mt-2 flex items-center gap-1.5 text-xs text-slate-600">
          <input type="checkbox" checked={sembunyiKosong} onChange={(e) => setSembunyiKosong(e.target.checked)} />
          Lewati kuartal yang tidak punya laporan (grafik hanya memuat kuartal yang ada di database)
        </label>
        <p className="mt-2 text-xs text-slate-600">
          Laporan kuartalan di database ({ada.length}): {ada.length > 16 ? '… ' : ''}{ada.length > 0 ? ada.slice(-16).map(labelQ).join(', ') : '—'}.
        </p>
        {butuhKuartalLalu.length > 0 && (
          <p className="mt-2 rounded bg-amber-50 px-3 py-2 text-xs text-amber-800">
            Angka laba rugi/arus kas per kuartal belum bisa dihitung untuk: <b>{butuhKuartalLalu.join(', ')}</b>, karena laporan kuartal sebelumnya belum ada di database
            (angka kuartal = kumulatif dikurangi kuartal sebelumnya). Neraca tetap tampil. Letakkan file laporan kuartal yang kurang di folder “../file import/file lk excel” lalu jalankan impor.
          </p>
        )}
      </Card>
      {!adaNilai && <Empty teks="Belum ada kuartal berurutan untuk data ini. Tambahkan laporan kuartalan (Q1–Q3) ke database." />}
      {adaNilai && (
        <>
          <Card judul="Nilai per kuartal">
            <GrafikKeuangan label={label} seri={seriNilai} jenis={jenis} mode="uang" mataUang={mataUang} unit={unit} />
          </Card>
          <Card judul="Perubahan kuartal ke kuartal (Q-o-Q, %)">
            {seriPersen.some((x) => x.data.some((v) => v !== null))
              ? <GrafikKeuangan label={label} seri={seriPersen} jenis={jenis} mode="persen" />
              : <Empty teks="Perubahan Q-o-Q butuh dua kuartal berurutan yang sama-sama terhitung. Tambahkan laporan Q1/Q2 (file IDX) ke database agar persentasenya muncul." />}
          </Card>
        </>
      )}
      <PerbandinganKuartal semua={semua} item={terpilih} basis="kuartal" mataUang={mataUang} />
    </div>
  )
}

// ---------- bagian: grafik nilai uang (laba rugi, neraca, arus kas) ----------

function BagianUang({ id, judul, kelompok, awal, periode, laporan, mataUang, unit, basis, jenisAwal, catatan }: {
  id: string; judul: string; kelompok: Kelompok[]; awal: string[]
  periode: PeriodeKeuangan[]; laporan: PosLaporan[]; mataUang: string; unit: UnitUang; basis: Basis; jenisAwal: JenisGrafik; catatan?: string
}) {
  const [dipilih, setDipilih] = useState<string[]>(awal)
  const [jenis, setJenis] = useState<JenisGrafik>(jenisAwal)
  const semua = kelompok.flatMap((g) => g.item)
  const warna = useMemo(() => Object.fromEntries(semua.map((i, idx) => [i.kunci, PALET[idx % PALET.length]])), [semua])
  const label = periode.map((p) => p.label)
  // tabel gaya laporan keuangan: pos yang dicentang, berurutan seperti laporan; pos yang kosong di seluruh periode disembunyikan
  const tabelLaporan: BarisLaporan[] = laporan
    .filter((p) => dipilih.includes(p.kunci))      // tabel mengikuti data yang dicentang, sama seperti grafik
    .map((p): BarisLaporan => ({
      nama: p.nama, tebal: p.tebal, masuk: p.masuk,
      nilai: periode.map((per) => nilaiItem(per, { kunci: p.kunci, nama: p.nama, blok: p.blok }, basis)),
    }))
  const seri: SeriKeu[] = semua.filter((i) => dipilih.includes(i.kunci)).map((i) => ({
    kunci: i.kunci, nama: i.nama, warna: warna[i.kunci],
    putus: semua.indexOf(i) >= PALET.length,
    data: periode.map((p) => {
      const blok = i.blok === 'laba_rugi' ? (basis === 'kuartal' ? p.laba_rugi_kuartal : p.laba_rugi)
        : i.blok === 'arus_kas' ? (basis === 'kuartal' ? p.arus_kas_kuartal : p.arus_kas) : p.neraca
      return blok[i.kunci] ?? null
    }),
  }))
  const tanpaData = semua.filter((i) => dipilih.includes(i.kunci)
    && periode.every((p) => nilaiItem(p, i, basis) === null)).map((i) => i.nama)
  return (
    <div className="space-y-4">
      <Card judul={`Pilih data ${judul.toLowerCase()}`}
        aksi={<Pilihan label="Jenis grafik" nilai={jenis} onUbah={setJenis}
          opsi={[{ id: 'garis', teks: 'Garis' }, { id: 'batang', teks: 'Batang' }, { id: 'tumpuk', teks: 'Batang bertumpuk' }]} />}>
        <PilihData kelompok={kelompok} warna={warna} dipilih={dipilih} setDipilih={setDipilih} />
        <p className="mt-2 text-xs text-slate-500">
          Maksimal {MAKS_SERI} data sekaligus. “Lihat sebagai tabel” hanya memuat data yang dicentang. {jenis === 'tumpuk' ? 'Mode bertumpuk cocok untuk komponen yang saling terpisah (mis. kas + piutang + persediaan), jangan campur dengan total. ' : ''}
          {catatan}
        </p>
        {tanpaData.length > 0 && (
          <p className="mt-2 rounded bg-amber-50 px-3 py-2 text-xs text-amber-800">
            Belum ada data di database untuk: <b>{tanpaData.join(', ')}</b>, jadi tidak tergambar di grafik dan tampil “—” di tabel.
            Pos ini tidak ada di file Cheat Sheet (mis. capex dan dividen dibayar, sehingga arus kas bebas ikut kosong); terisi dari impor laporan keuangan IDX
            (<code>import_laporan_idx --ulang</code>) untuk periode yang filenya ada, atau lewat input manual.
          </p>
        )}
      </Card>
      <Card judul={judul}>
        <GrafikKeuangan key={id} label={label} seri={seri} jenis={jenis} mode="uang" mataUang={mataUang} unit={unit} tabelLaporan={tabelLaporan} />
      </Card>
    </div>
  )
}

// ---------- bagian: rasio ----------

function BagianRasio({ d, periode }: { d: KeuanganRespons; periode: PeriodeKeuangan[] }) {
  const katalog = (d.katalog_rasio ?? []).filter((r) => r.berlaku)
  const [dipilih, setDipilih] = useState<string[]>(AWAL_RASIO)
  const [jenis, setJenis] = useState<JenisGrafik>('garis')
  const kelompok: Kelompok[] = [...new Set(katalog.map((r) => r.kelompok))].map((nama) => ({
    nama,
    item: katalog.filter((r) => r.kelompok === nama).map((r) => ({ kunci: r.kunci, nama: `${r.nama} (${r.satuan})`, blok: 'neraca' as const, bantuan: r.penjelasan })),
  }))
  const warna = useMemo(() => Object.fromEntries(katalog.map((r, idx) => [r.kunci, PALET[idx % PALET.length]])), [katalog])
  const label = periode.map((p) => p.label)
  const satuan = (['%', 'x', 'hari'] as const).filter((s) => katalog.some((r) => r.satuan === s && dipilih.includes(r.kunci)))
  const mode: Record<string, ModeGrafik> = { '%': 'persen', x: 'kali', hari: 'hari' }
  const judulSatuan: Record<string, string> = { '%': 'Rasio dalam persen', x: 'Rasio dalam kali (x)', hari: 'Rasio dalam hari' }
  return (
    <div className="space-y-4">
      <Card judul="Pilih rasio"
        aksi={<Pilihan label="Jenis grafik" nilai={jenis} onUbah={(v) => setJenis(v === 'tumpuk' ? 'batang' : v)}
          opsi={[{ id: 'garis', teks: 'Garis' }, { id: 'batang', teks: 'Batang' }]} />}>
        <PilihData kelompok={kelompok} warna={warna} dipilih={dipilih} setDipilih={setDipilih} />
        <p className="mt-2 text-xs text-slate-500">
          Rasio dengan satuan berbeda (%, x, hari) ditampilkan di grafik terpisah agar skalanya tidak menyesatkan. Arahkan kursor ke nama rasio untuk melihat artinya.
        </p>
      </Card>
      {satuan.length === 0 && <Empty teks="Centang minimal satu rasio." />}
      {satuan.map((s) => (
        <Card key={s} judul={judulSatuan[s]}>
          <GrafikKeuangan
            label={label} jenis={jenis} mode={mode[s]}
            seri={katalog.filter((r) => r.satuan === s && dipilih.includes(r.kunci)).map((r) => ({
              kunci: r.kunci, nama: r.nama, warna: warna[r.kunci],
              putus: katalog.indexOf(r) >= PALET.length,
              data: periode.map((p) => p.rasio[r.kunci] ?? null),
            }))}
          />
        </Card>
      ))}
    </div>
  )
}

// ---------- tabel ----------

function BagianTabel({ periode, judul = 'Tabel ringkas per periode (nilai kumulatif sesuai laporan)', aksi, atas }: {
  periode: PeriodeKeuangan[]; judul?: string; aksi?: ReactNode; atas?: ReactNode
}) {
  const u = (p: PeriodeKeuangan, v: number | null | undefined) => uang(v, 1, p.mata_uang)
  return (
    <Card judul={judul} aksi={aksi}>
      {atas}
      <DataTable
        baris={[...periode].reverse()} kunciBaris={(p) => p.label}
        kolom={[
          { kunci: 'label', judul: 'Periode', tetap: 'kiri' },
          { kunci: 'asli', judul: 'Laporan asli', render: (p) => `${p.mata_uang_asli ?? p.mata_uang}, ${namaSkala(p.skala)}` },
          { kunci: 'kurs', judul: 'Kurs dipakai', kanan: true, render: (p) => (p.kurs ? `Rp ${angka(p.kurs, 0)}` : '—') },
          { kunci: 'penjualan', judul: 'Pendapatan', kanan: true, render: (p) => u(p, p.laba_rugi.penjualan) },
          { kunci: 'laba_kotor', judul: 'Laba kotor', kanan: true, render: (p) => u(p, p.laba_rugi.laba_kotor) },
          { kunci: 'laba_bersih_induk', judul: 'Laba bersih induk', kanan: true, render: (p) => u(p, p.laba_rugi.laba_bersih_induk) },
          { kunci: 'total_aset', judul: 'Total aset', kanan: true, render: (p) => u(p, p.neraca.total_aset) },
          { kunci: 'total_liabilitas', judul: 'Total liabilitas', kanan: true, render: (p) => u(p, p.neraca.total_liabilitas) },
          { kunci: 'total_ekuitas', judul: 'Ekuitas', kanan: true, render: (p) => u(p, p.neraca.total_ekuitas) },
          { kunci: 'cfo', judul: 'Arus kas operasi', kanan: true, render: (p) => u(p, p.arus_kas.cfo) },
          { kunci: 'fcf', judul: 'Arus kas bebas', kanan: true, render: (p) => u(p, p.arus_kas.fcf) },
          { kunci: 'margin_bersih', judul: 'Net margin', kanan: true, render: (p) => persen(p.rasio.margin_bersih, 1) },
          { kunci: 'roe', judul: 'ROE', kanan: true, render: (p) => persen(p.rasio.roe, 1) },
          { kunci: 'yoy_pendapatan', judul: 'YoY pendapatan', kanan: true, render: (p) => <span className={warnaTanda(p.rasio.yoy_pendapatan)}>{persen(p.rasio.yoy_pendapatan, 1)}</span> },
          { kunci: 'yoy_laba', judul: 'YoY laba', kanan: true, render: (p) => <span className={warnaTanda(p.rasio.yoy_laba)}>{persen(p.rasio.yoy_laba, 1)}</span> },
        ]}
      />
    </Card>
  )
}

/** Titik data sesuai rentang: tahunan = laporan terakhir tiap tahun (Q4/tahunan, atau kuartal terbaru bila tahun berjalan). */
function pilihPeriode(semua: PeriodeKeuangan[], rentang: Rentang): PeriodeKeuangan[] {
  if (rentang === 'tahunan') {
    const terakhir = new Map<number, PeriodeKeuangan>()
    for (const p of semua) {
      const lama = terakhir.get(p.tahun)
      if (!lama || idxQ(p) > idxQ(lama)) terakhir.set(p.tahun, p)
    }
    return [...terakhir.values()].sort((a, b) => idxQ(a) - idxQ(b))
  }
  if (rentang === '8') return semua.slice(-8)
  return semua
}

// ---------- komponen utama ----------

function Isi({ d }: { d: KeuanganRespons }) {
  const [bagian, setBagian] = useState<Bagian>('ringkasan')
  const [rentang, setRentang] = useState<Rentang>('tahunan')
  const [unit, setUnit] = useState<UnitUang>('otomatis')
  const [tampilan, setTampilan] = useState<Tampilan>('IDR')
  const [kursManual, setKursManual] = useState('')
  const asli = d.periode ?? []
  const kursAsli = d.kurs?.nilai ?? null
  const kursManualAngka = Number(kursManual.replace(',', '.'))
  const kursIsian = kursManual.trim() !== '' && kursManualAngka > 0 ? kursManualAngka : null
  const kursPakai = kursIsian ?? kursAsli
  const adaUsd = asli.some((p) => p.mata_uang === 'USD')
  const perluKurs = tampilan !== 'asli' && asli.some((p) => p.mata_uang !== tampilan)   // ada laporan yang harus dikonversi
  // laporan USD yang mencantumkan kurs sendiri diterjemahkan dengan kurs itu (kecuali kurs diisi manual)
  const kursDariLaporan = !kursIsian && tampilan === 'IDR' && asli.some((p) => p.mata_uang === 'USD' && p.kurs_laporan)
  const semua = useMemo(
    () => hitungKuartal(asli.map((p) => konversi(p, tampilan, kursAsli, kursIsian))),
    [asli, tampilan, kursAsli, kursIsian],
  )
  // Grafik (laba rugi, neraca, arus kas, rasio) selalu satu titik per tahun = laporan terakhir tahun itu; kuartalan hanya di tab Q-o-Q, rentang bebas hanya di Tabel.
  const tahunan = useMemo(() => pilihPeriode(semua, 'tahunan'), [semua])
  const periode = bagian === 'tabel' ? pilihPeriode(semua, rentang) : tahunan
  const mataUang = periode[periode.length - 1]?.mata_uang ?? d.mata_uang ?? 'IDR'
  const campur = periode.some((p) => p.mata_uang !== mataUang)
  const basis: Basis = 'kumulatif'
  const terbaruTahunan = tahunan[tahunan.length - 1]
  const tahunBerjalanParsial = !!terbaruTahunan && terbaruTahunan.periode !== 'Q4'

  return (
    <div className="space-y-4">
      <Tabs tabs={BAGIAN} aktif={bagian} onPilih={setBagian} />

      <div className="flex flex-wrap items-end gap-x-3 gap-y-2 rounded-lg border border-slate-200 bg-white px-3 py-2 shadow-sm">
        {bagian === 'tabel' && (
          <Pilihan label="Rentang" nilai={rentang} onUbah={setRentang}
            opsi={[{ id: 'tahunan', teks: 'Tahunan' }, { id: 'semua', teks: 'Semua kuartal' }, { id: '8', teks: '8 laporan terakhir' }]} />
        )}
        <Pilihan label="Satuan angka" nilai={unit} onUbah={setUnit}
          opsi={[{ id: 'otomatis', teks: 'Otomatis' }, { id: 'juta', teks: 'Jutaan' }, { id: 'miliar', teks: 'Miliar' }, { id: 'triliun', teks: 'Triliun' }]} />
        <Pilihan label="Mata uang tampilan" nilai={tampilan} onUbah={setTampilan}
          opsi={[{ id: 'IDR', teks: 'Rupiah (IDR)' }, { id: 'USD', teks: 'Dolar AS (USD)' }, { id: 'asli', teks: 'Mata uang asli' }]} />
        {perluKurs && (
          <label className="text-xs text-slate-600">
            Kurs USD/IDR (kosong = {kursDariLaporan ? 'kurs laporan' : 'terkini'})<br />
            <input className="w-28 rounded-md border border-slate-300 px-2 py-1 text-sm" inputMode="decimal"
              value={kursManual} placeholder={kursAsli ? String(Math.round(kursAsli)) : 'isi kurs'} onChange={(e) => setKursManual(e.target.value)} />
          </label>
        )}
        <p className="min-w-[12rem] flex-1 text-xs leading-snug text-slate-500">
          Mata uang: <b>{mataUang}</b>.
          {bagian === 'qoq'
            ? ' Tab ini membandingkan kuartal ke kuartal (angka per kuartal berdiri sendiri).'
            : bagian === 'tabel' && rentang !== 'tahunan'
              ? ' Angka laba rugi/arus kas sesuai laporan (kumulatif: Q2 = 6 bulan).'
              : <> Satu titik per tahun = laporan terakhir tahun itu{tahunBerjalanParsial && terbaruTahunan ? <> (tahun {terbaruTahunan.tahun} baru sampai {terbaruTahunan.label}, angka laba rugi/arus kas kumulatif {terbaruTahunan.bulan} bulan)</> : null}. Grafik kuartalan ada di tab Q-o-Q.</>}
        </p>
      </div>
      {(adaUsd || perluKurs) && (
        <details className="rounded-md border border-sky-200 bg-sky-50 px-3 py-1.5 text-xs text-sky-900">
          <summary className="cursor-pointer select-none">
            <b>Laporan asli: {(d.mata_uang_asli ?? []).join(' & ') || 'IDR'}.</b>{' '}
            {perluKurs && kursDariLaporan ? <>Tampil dalam rupiah dengan kurs dari masing-masing laporan. </>
              : perluKurs && kursPakai ? <>Tampil dalam {tampilan === 'IDR' ? 'rupiah' : 'dolar AS'}, kurs Rp {angka(kursPakai, 0)}. </> : null}
            <span className="underline">Rincian</span>
          </summary>
          <p className="mt-1.5">
          {perluKurs && kursDariLaporan
            ? <>Laporan USD diterjemahkan ke rupiah dengan <b>kurs yang dicantumkan emiten di laporannya</b> (kurs konversi pada
              tanggal pelaporan, lihat kolom &quot;Kurs dipakai&quot; di tab Tabel), jadi tiap periode memakai kursnya sendiri.
              {kursAsli ? <> Periode tanpa kurs laporan memakai kurs terkini Rp {angka(kursAsli, 0)}.</> : null}
              {' '}Isi kolom Kurs untuk memakai satu kurs bagi semua periode.</>
            : perluKurs && kursPakai
            ? <>Ditampilkan dalam {tampilan === 'IDR' ? 'rupiah' : 'dolar AS'} dengan kurs USD/IDR <b>Rp {angka(kursPakai, 0)}</b>
              {kursManual.trim() !== '' && kursManualAngka > 0
                ? ' (kurs isian Anda)'
                : d.kurs ? ` (kurs terkini ${tanggal(d.kurs.tanggal)}, sumber indikator makro USDIDR)` : ''}
              {' '}dan sama untuk semua periode, sehingga perubahan antar-periode tidak memuat efek kurs historis.</>
            : perluKurs
              ? <>Belum ada data kurs USDIDR; isi kurs di kolom Kurs atau jalankan sinkron makro. Sementara ini angka tetap dalam mata uang asli.</>
              : tampilan === 'asli'
                ? <>Ditampilkan dalam mata uang asli (tanpa konversi).</>
                : <>Laporan sudah dalam {tampilan}; tidak perlu konversi.</>}
          {' '}Skala laporan yang berbeda (ribuan/jutaan/miliar) sudah disamakan otomatis.
          </p>
        </details>
      )}
      {campur && <p className="text-xs text-amber-700">Sebagian laporan memakai mata uang berbeda; grafik memakai skala {mataUang}. Pilih tampilan Rupiah atau Dolar AS agar seragam.</p>}

      {bagian === 'ringkasan' && d.kesehatan && <Kesehatan d={d} periode={semua} />}
      {bagian === 'laba' && (
        <BagianUang id="laba" judul="Laba rugi" kelompok={KEL_LABA} awal={AWAL_LABA} periode={periode} laporan={LAPORAN_LABA} mataUang={mataUang}
          unit={unit} basis={basis} jenisAwal="garis" catatan="Laba bersih induk dipakai untuk EPS/PER; laba disesuaikan mengeluarkan pos non-operasional." />
      )}
      {bagian === 'laba' && <ProyeksiVsAktual kode={d.emiten} semua={semua} kurs={kursPakai} />}
      {bagian === 'neraca' && (
        <BagianUang id="neraca" judul="Neraca & aset" kelompok={KEL_NERACA} awal={AWAL_NERACA} periode={periode} laporan={LAPORAN_NERACA} mataUang={mataUang}
          unit={unit} basis={basis} jenisAwal="garis" catatan="Nilai neraca adalah posisi pada akhir periode." />
      )}
      {bagian === 'kas' && (
        <BagianUang id="kas" judul="Arus kas" kelompok={KEL_KAS} awal={AWAL_KAS} periode={periode} laporan={LAPORAN_KAS} mataUang={mataUang}
          unit={unit} basis={basis} jenisAwal="garis" catatan="Nilai negatif (di bawah garis nol) berarti kas keluar." />
      )}
      {bagian === 'qoq' && <BagianQoQ semua={semua} mataUang={mataUang} unit={unit} />}
      {bagian === 'rasio' && <BagianRasio d={d} periode={periode} />}
      {bagian === 'tabel' && <BagianTabel periode={periode} />}
    </div>
  )
}

export default function TrenKeuangan({ kode }: { kode: string }) {
  const q = useKeuangan(kode)
  return (
    <Muat q={q} kosong="Belum ada laporan keuangan untuk emiten ini.">
      {(d) => (d.tersedia && d.periode && d.periode.length > 0 ? <Isi d={d} /> : <Empty teks={d.detail ?? 'Belum ada laporan keuangan untuk emiten ini.'} />)}
    </Muat>
  )
}

/** Tabel ringkas yang sama dengan tab Keuangan → Tren keuangan → Tabel, berdiri sendiri (dipakai di tab Ringkasan). */
export function TabelKeuangan({ kode, aksi }: { kode: string; aksi?: ReactNode }) {
  const q = useKeuangan(kode)
  const [rentang, setRentang] = useState<Rentang>('tahunan')
  const [tampilan, setTampilan] = useState<Tampilan>('IDR')
  const d = q.data
  const asli = useMemo(() => (d?.tersedia ? d.periode ?? [] : []), [d])
  const kurs = d?.kurs?.nilai ?? null
  const kursDariLaporan = tampilan === 'IDR' && asli.some((p) => p.mata_uang === 'USD' && p.kurs_laporan)
  const periode = useMemo(
    () => pilihPeriode(hitungKuartal(asli.map((p) => konversi(p, tampilan, kurs))), rentang),
    [asli, tampilan, kurs, rentang],
  )
  if (q.isPending) return <Card judul="Tabel keuangan" aksi={aksi}><p className="text-sm text-slate-400">Memuat…</p></Card>
  if (!d || !d.tersedia || asli.length === 0) {
    return <Card judul="Tabel keuangan" aksi={aksi}><p className="text-sm text-slate-400">{d?.detail ?? 'Belum ada laporan keuangan. Tambahkan lewat Keuangan → Tambah & ubah laporan, atau Impor Data.'}</p></Card>
  }
  const butuhKurs = tampilan !== 'asli' && asli.some((p) => p.mata_uang !== tampilan)
  const kontrol = (
    <div className="mb-3 flex flex-wrap items-end gap-x-3 gap-y-2">
        <Pilihan label="Rentang" nilai={rentang} onUbah={setRentang}
          opsi={[{ id: 'tahunan', teks: 'Tahunan' }, { id: 'semua', teks: 'Semua kuartal' }, { id: '8', teks: '8 laporan terakhir' }]} />
        <Pilihan label="Mata uang tampilan" nilai={tampilan} onUbah={setTampilan}
          opsi={[{ id: 'IDR', teks: 'Rupiah (IDR)' }, { id: 'USD', teks: 'Dolar AS (USD)' }, { id: 'asli', teks: 'Mata uang asli' }]} />
        {butuhKurs && kursDariLaporan && <span className="text-xs text-slate-500">Laporan USD memakai kurs dari laporannya masing-masing (lihat kolom Kurs dipakai).</span>}
        {butuhKurs && !kursDariLaporan && !kurs && <span className="text-xs text-amber-700">Belum ada kurs USDIDR; angka tetap dalam mata uang asli.</span>}
        {butuhKurs && !kursDariLaporan && kurs && <span className="text-xs text-slate-500">Kurs USD/IDR Rp {angka(kurs, 0)} untuk semua periode.</span>}
      </div>
  )
  return <BagianTabel periode={periode} judul="Tabel keuangan" aksi={aksi} atas={kontrol} />
}
