import { useMemo, useState } from 'react'
import { Plus } from 'lucide-react'
import { useSektoral } from '@/hooks/useApi'
import { Badge, Button, Card, Muat, Petunjuk } from '@/components/ui'
import GrafikKeuangan, { PALET, type ModeGrafik } from '@/components/GrafikKeuangan'
import { angka, uang } from '@/lib/format'
import { href, hrefData } from '@/lib/router'
import type { SektoralItem, SektoralPeriode, SektoralRespons, SektoralTurunanDef } from '@/lib/types'

const URUT: Record<string, number> = { Q1: 1, Q2: 2, Q3: 3, Q4: 4 }

/** Laporan terakhir tiap tahun (Q4 bila ada, selain itu kuartal terbaru), urut naik. */
function tahunan(p: SektoralPeriode[]): SektoralPeriode[] {
  const per = new Map<number, SektoralPeriode>()
  for (const x of p) {
    const lama = per.get(x.tahun)
    if (!lama || (URUT[x.periode] ?? 0) >= (URUT[lama.periode] ?? 0)) per.set(x.tahun, x)
  }
  return [...per.values()].sort((a, b) => a.tahun - b.tahun)
}

function fmtAngka(v: number | null | undefined): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return '—'
  const a = Math.abs(v)
  return angka(v, a >= 1000 ? 0 : a >= 100 ? 1 : 2)
}

function fmtTurunan(v: number | null | undefined, satuan: string): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return '—'
  return satuan === '%' ? `${angka(v, 1)}%` : fmtAngka(v)
}

function modeGrafik(satuan: string): ModeGrafik {
  if (satuan === '%') return 'persen'
  if (satuan === 'x' || satuan === 'kali') return 'kali'
  return 'angka'
}

function fmtNilai(v: number | null | undefined, it: SektoralItem, mu: string): string {
  if (v === null || v === undefined) return '—'
  if (it.jenis === 'uang') return uang(v, 1, mu)
  if (it.jenis === 'persen') return `${angka(v, 1)}%`
  return fmtAngka(v)
}

function Ringkas({ d }: { d: SektoralRespons }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="text-base font-semibold text-slate-800">{d.judul}</h3>
        <Badge warna="biru">{d.kelompok_label}</Badge>
      </div>
      {d.resource && (
        <a href={hrefData(d.resource)}>
          <Button varian="abu"><Plus className="h-4 w-4" /> Isi / ubah data</Button>
        </a>
      )}
    </div>
  )
}

function TabelRasio({ defs, periode }: { defs: SektoralTurunanDef[]; periode: SektoralPeriode[] }) {
  const [aktif, setAktif] = useState(defs[0]?.kunci ?? '')
  const dipilih = defs.find((x) => x.kunci === aktif) ?? defs[0]
  if (!dipilih) return null
  const warnaUbah = (d: SektoralTurunanDef, delta: number) =>
    d.arah_baik === 'netral' || delta === 0 ? 'text-slate-500' : (delta > 0) === (d.arah_baik === 'tinggi') ? 'text-emerald-700' : 'text-rose-600'
  return (
    <Card judul="Rasio & indikator turunan">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-xs uppercase text-slate-500">
              <th className="sticky left-0 bg-white px-2 py-1 text-left">Indikator</th>
              {periode.map((p) => <th key={p.id} className="px-2 py-1 text-right">{p.label}</th>)}
            </tr>
          </thead>
          <tbody>
            {defs.map((df) => {
              const nilai = periode.map((p) => p.turunan[df.kunci] ?? null)
              const akhir = nilai[nilai.length - 1]
              const sebelum = nilai.length > 1 ? nilai[nilai.length - 2] : null
              const delta = akhir !== null && sebelum !== null ? akhir - sebelum : null
              return (
                <tr key={df.kunci} onClick={() => setAktif(df.kunci)}
                  className={`cursor-pointer border-t border-slate-100 hover:bg-slate-50 ${df.kunci === dipilih.kunci ? 'bg-sky-50' : ''}`}>
                  <td className="sticky left-0 bg-inherit px-2 py-1.5">
                    <div className="font-medium text-slate-800">{df.label}</div>
                    <div className="text-xs text-slate-400">{df.satuan}</div>
                  </td>
                  {nilai.map((v, i) => (
                    <td key={periode[i].id} className={`px-2 py-1.5 text-right tabular-nums ${i === nilai.length - 1 && delta !== null ? warnaUbah(df, delta) : ''}`}>
                      {fmtTurunan(v, df.satuan)}
                    </td>
                  ))}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-slate-500"><b>{dipilih.label}:</b> {dipilih.penjelasan} Klik baris untuk melihat grafiknya.</p>
      <GrafikKeuangan
        label={periode.map((p) => p.label)}
        jenis={periode.length > 2 ? 'garis' : 'batang'}
        mode={modeGrafik(dipilih.satuan)} satuan={dipilih.satuan}
        seri={[{ kunci: dipilih.kunci, nama: dipilih.label, warna: PALET[0], data: periode.map((p) => p.turunan[dipilih.kunci] ?? null) }]}
      />
    </Card>
  )
}

function TabelData({ d, periode }: { d: SektoralRespons; periode: SektoralPeriode[] }) {
  return (
    <div className="space-y-4">
      {(d.grup ?? []).map((g) => (
        <Card key={g.judul} judul={g.judul}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-xs uppercase text-slate-500">
                  <th className="sticky left-0 bg-white px-2 py-1 text-left">Pos</th>
                  {periode.map((p) => <th key={p.id} className="px-2 py-1 text-right">{p.label}</th>)}
                </tr>
              </thead>
              <tbody>
                {g.item.map((it) => (
                  <tr key={it.kunci} className="border-t border-slate-100">
                    <td className="sticky left-0 bg-white px-2 py-1.5">
                      {it.label}{it.satuan && it.jenis !== 'uang' && it.satuan !== '%' && <span className="text-xs text-slate-400"> ({it.satuan})</span>}
                    </td>
                    {periode.map((p) => (
                      <td key={p.id} className="px-2 py-1.5 text-right tabular-nums">{fmtNilai(p.nilai[it.kunci], it, p.mata_uang)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      ))}
    </div>
  )
}

function Isi({ d }: { d: SektoralRespons }) {
  const [semua, setSemua] = useState(false)
  const periode = useMemo(() => (semua ? d.periode : tahunan(d.periode)), [d.periode, semua])
  const catatan = [...d.periode].reverse().find((p) => p.catatan)?.catatan
  const campur = new Set(d.periode.map((p) => p.mata_uang)).size > 1

  return (
    <div className="space-y-4">
      <Ringkas d={d} />
      {d.periode.length === 0 ? (
        <Card judul="Belum ada data">
          <p className="text-sm text-slate-600">{d.pesan}</p>
          {d.jenis_contoh && <p className="mt-1 text-xs text-slate-500">Tabel ini cocok untuk: {d.jenis_contoh}.</p>}
          <p className="mt-3 text-xs font-semibold uppercase text-slate-500">Data yang dicatat per periode</p>
          <ul className="mt-1 grid gap-x-6 gap-y-0.5 text-sm text-slate-700 md:grid-cols-2">
            {(d.grup ?? []).flatMap((g) => g.item.map((it) => <li key={it.kunci}>{it.label}{it.satuan && it.satuan !== '%' && it.jenis !== 'uang' ? ` (${it.satuan})` : ''}</li>))}
          </ul>
        </Card>
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <label className="inline-flex items-center gap-2 text-slate-600">
              <input type="checkbox" checked={semua} onChange={(e) => setSemua(e.target.checked)} />
              Tampilkan semua periode (default: laporan terakhir tiap tahun)
            </label>
            {campur && <span className="text-xs text-amber-700">Mata uang laporan berbeda antar periode; angka uang ditampilkan dalam mata uang aslinya.</span>}
          </div>
          {(d.turunan_def ?? []).length > 0 && <TabelRasio defs={d.turunan_def ?? []} periode={periode} />}
          <TabelData d={d} periode={periode} />
          {catatan && <Card judul="Catatan"><p className="whitespace-pre-wrap text-sm text-slate-700">{catatan}</p></Card>}
        </>
      )}
    </div>
  )
}

export default function SektoralPanel({ kode }: { kode: string }) {
  const q = useSektoral(kode)
  return (
    <Muat q={q}>
      {(d) =>
        !d.tersedia ? (
          <Card judul="Laporan sektoral">
            <p className="text-sm text-slate-600">{d.pesan}</p>
            <p className="mt-2 text-sm"><a className="text-sky-700 underline" href={href('/data/emiten')}>Buka Data Manual → Profil emiten</a></p>
          </Card>
        ) : (
          <div className="space-y-3">
            <Petunjuk>
              Laporan khusus industri <b>{d.kelompok_label}</b>: angka operasional dari Data Manual ditambah rasio turunan yang
              dihitung otomatis bersama laporan keuangan standar. Klik baris rasio untuk melihat grafiknya.
            </Petunjuk>
            <Isi d={d} />
          </div>
        )
      }
    </Muat>
  )
}
