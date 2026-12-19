import { useState, type FormEvent } from 'react'
import { ArrowRight } from 'lucide-react'
import { useKpiStatistik } from '@/hooks/useApi'
import { Badge, Card, Judul, Muat, Stat } from '@/components/ui'
import KpiBandChart from '@/components/KpiBandChart'
import { angka, persen, tanggal, warnaTanda } from '@/lib/format'
import { href, navigate } from '@/lib/router'
import type { KpiStatSeri } from '@/lib/types'

const KESAN: Record<string, { warna: 'hijau' | 'kuning' | 'biru' | 'abu'; ket: string }> = {
  baik: { warna: 'hijau', ket: 'searah dengan yang diinginkan' },
  waspada: { warna: 'kuning', ket: 'berlawanan dengan yang diinginkan' },
  normal: { warna: 'biru', ket: 'dalam kisaran wajar' },
  netral: { warna: 'abu', ket: '' },
}
const sat = (s: string) => (s ? ` ${s}` : '')
const f = (v: number | null | undefined, d = 2) => (v === null || v === undefined ? '—' : angka(v, d))

function Pencari({ kode }: { kode: string }) {
  const [v, setV] = useState(kode)
  const kirim = (e: FormEvent) => { e.preventDefault(); const k = v.trim().toUpperCase(); if (k) navigate(`/kpi/${k}`) }
  return (
    <form onSubmit={kirim} className="mb-4 flex items-center gap-2">
      <input value={v} onChange={(e) => setV(e.target.value)} maxLength={4} placeholder="Kode emiten, mis. ADRO"
        className="w-48 rounded border border-slate-300 px-2 py-1.5 text-sm uppercase placeholder:normal-case" aria-label="Kode emiten" />
      <button className="rounded bg-sky-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-sky-700">Lihat kinerja KPI</button>
    </form>
  )
}

function Ikhtisar({ daftar }: { daftar: KpiStatSeri[] }) {
  return (
    <Card judul="Ikhtisar semua KPI">
      <div className="overflow-x-auto">
        <table className="min-w-full text-sm">
          <thead><tr className="border-b border-slate-200 text-left text-xs text-slate-500">
            {['KPI', 'Terakhir', 'Rata-rata', 'Std', 'z-score', 'Posisi', 'Titik'].map((h, i) => <th key={h} className={`px-2 py-1.5 font-medium ${i && i < 5 ? 'text-right' : ''}`}>{h}</th>)}
          </tr></thead>
          <tbody>
            {daftar.map((s) => (
              <tr key={`${s.kode}-${s.aset ?? ''}`} className="border-b border-slate-100">
                <td className="px-2 py-1.5"><button type="button" className="font-medium text-sky-700 hover:underline" onClick={() => document.getElementById(`kpi-${s.kode}-${s.aset ?? ''}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })}>{s.nama}</button>{s.aset ? <span className="text-xs text-slate-500"> · {s.aset}</span> : null}</td>
                <td className="px-2 py-1.5 text-right tabular-nums">{f(s.terakhir.nilai)}{sat(s.satuan)}</td>
                <td className="px-2 py-1.5 text-right tabular-nums">{f(s.rata)}</td>
                <td className="px-2 py-1.5 text-right tabular-nums">{f(s.std)}</td>
                <td className="px-2 py-1.5 text-right tabular-nums">{f(s.terakhir.z)}</td>
                <td className="px-2 py-1.5"><Badge warna={KESAN[s.posisi.kesan]?.warna ?? 'abu'}>{s.posisi.label}</Badge></td>
                <td className="px-2 py-1.5 tabular-nums text-slate-500">{s.n}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  )
}

function KartuKpi({ s }: { s: KpiStatSeri }) {
  const kesan = KESAN[s.posisi.kesan] ?? KESAN.netral
  return (
    <div id={`kpi-${s.kode}-${s.aset ?? ''}`}>
      <Card
        judul={`${s.nama}${s.aset ? ` · ${s.aset}` : ''}`}
        aksi={<div className="flex flex-wrap items-center gap-1.5">
          <Badge warna={kesan.warna}>{s.posisi.label}</Badge>
          <Badge>{s.arah_baik === 'TINGGI' ? 'makin tinggi makin baik' : s.arah_baik === 'RENDAH' ? 'makin rendah makin baik' : 'netral'}</Badge>
        </div>}
      >
        {s.deskripsi && <p className="mb-3 whitespace-pre-line text-xs text-slate-500">{s.deskripsi}</p>}
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-6">
          <Stat label="Terakhir" nilai={`${f(s.terakhir.nilai)}${sat(s.satuan)}`} sub={tanggal(s.terakhir.tanggal)} />
          <Stat label="Rata-rata" nilai={f(s.rata)} sub={`median ${f(s.median)}`} />
          <Stat label="Std (±1)" nilai={f(s.std)} sub={s.batas ? `${f(s.batas.minus1)} s.d. ${f(s.batas.plus1)}` : undefined} />
          <Stat label="Batas ±2 std" nilai={s.batas ? `${f(s.batas.minus2)} s.d. ${f(s.batas.plus2)}` : '—'} />
          <Stat label="z-score terakhir" nilai={f(s.terakhir.z)} tanda={s.terakhir.z} />
          <Stat label="Min / Maks" nilai={`${f(s.minimum)} / ${f(s.maksimum)}`} sub={`${s.n} titik data`} />
        </div>
        {!s.memadai && <p className="mt-3 rounded bg-amber-50 px-3 py-2 text-xs text-amber-800">Baru {s.n} titik data. Std dan pita ±1/±2 std baru dihitung bila ada minimal 4 titik.</p>}
        <div className="mt-4"><KpiBandChart s={s} /></div>
        <p className="text-xs text-slate-400">Biru = dalam ±1 std, oranye = di luar ±1 std, merah = di luar ±2 std. Pita gelap = ±1 std, pita terang = ±2 std.</p>
        {kesan.ket && s.memadai && <p className="mt-1 text-xs text-slate-500">Nilai terakhir {kesan.ket}.</p>}

        <div className="mt-4 overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead><tr className="border-b border-slate-200 text-left text-xs text-slate-500">
              {['Tahun', 'Titik', 'Rata-rata', 'Min', 'Maks', 'Perubahan rata-rata', 'Terhadap rata-rata seluruh data (std)'].map((h, i) => <th key={h} className={`px-2 py-1.5 font-medium ${i ? 'text-right' : ''}`}>{h}</th>)}
            </tr></thead>
            <tbody>
              {s.per_tahun.map((p) => (
                <tr key={p.tahun} className="border-b border-slate-100">
                  <td className="px-2 py-1.5 font-medium">{p.tahun}</td>
                  <td className="px-2 py-1.5 text-right tabular-nums">{p.n}</td>
                  <td className="px-2 py-1.5 text-right tabular-nums">{f(p.rata)}</td>
                  <td className="px-2 py-1.5 text-right tabular-nums">{f(p.min)}</td>
                  <td className="px-2 py-1.5 text-right tabular-nums">{f(p.maks)}</td>
                  <td className={`px-2 py-1.5 text-right tabular-nums ${s.arah_baik === 'RENDAH' && p.perubahan_persen ? warnaTanda(-p.perubahan_persen) : warnaTanda(p.perubahan_persen)}`}>{p.perubahan_persen === null ? '—' : persen(p.perubahan_persen, 1)}</td>
                  <td className="px-2 py-1.5 text-right tabular-nums">{p.vs_rata === null ? '—' : `${p.vs_rata > 0 ? '+' : ''}${angka(p.vs_rata, 2)}σ`}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}

/** Isi analisis KPI satu emiten. `tanpaTautan` dipakai saat ditanam di halaman emiten (Bisnis & aset → KPI). */
export function KpiIsi({ kode, tanpaTautan = false }: { kode: string; tanpaTautan?: boolean }) {
  const q = useKpiStatistik(kode)
  return (
    <Muat q={q}>
      {(d) => (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-slate-600">
            <span><b>{d.emiten}</b> · {d.nama}</span>
            {!tanpaTautan && <a className="inline-flex items-center gap-1 text-sky-700 hover:underline" href={href(`/emiten/${kode}`)}>Buka halaman emiten <ArrowRight className="h-3.5 w-3.5" /></a>}
          </div>
          {d.kpi.length === 0 ? (
            <Card judul="Belum ada data KPI">
              <p className="text-sm text-slate-500">
                Emiten ini belum punya nilai KPI. Tambahkan lewat Data Manual → Nilai KPI (atau tab Bisnis &amp; aset → KPI di halaman emiten),
                lalu isi nilainya per periode agar rata-rata dan simpangan baku dapat dihitung.
              </p>
            </Card>
          ) : (
            <>
              <Ikhtisar daftar={d.kpi} />
              {d.kpi.map((s) => <KartuKpi key={`${s.kode}-${s.aset ?? ''}`} s={s} />)}
            </>
          )}
        </div>
      )}
    </Muat>
  )
}

export default function KpiKinerjaPage({ kode }: { kode?: string }) {
  return (
    <div>
      <Judul sub="Lihat KPI operasional satu emiten dari periode ke periode dan seberapa jauh dari rata-ratanya.">Kinerja KPI dari tahun ke tahun</Judul>
      <p className="mb-3 text-sm text-slate-600">
        Lihat bagaimana KPI perusahaan bergerak dibanding rata-rata historisnya. Pita ±1 std mencakup kira-kira dua pertiga data;
        nilai di luar ±2 std tergolong jarang dan layak dicermati.
      </p>
      <Pencari kode={kode ?? ''} />
      {kode ? <KpiIsi key={kode} kode={kode} /> : (
        <Card judul="Pilih emiten"><p className="text-sm text-slate-500">Ketik kode emiten (mis. ADRO, MAPI, BBCA) lalu tekan tombol di atas. Data KPI diisi di Data Manual → Nilai KPI.</p></Card>
      )}
    </div>
  )
}
