import { useState } from 'react'
import { useBanding, useDaftar, useSkema } from '@/hooks/useApi'
import { Badge, Button, Card, Judul, KodeEmiten, Muat } from '@/components/ui'
import { angka, judulField, keAngka, unikUrut } from '@/lib/format'
import { queryParam } from '@/lib/router'
import type { BandingBaris } from '@/lib/types'

const INPUT = 'rounded-md border border-slate-300 px-2 py-1.5 text-sm'

function kunciUnik(baris: BandingBaris[], ambil: (b: BandingBaris) => Record<string, unknown> | null | undefined): string[] {
  const s = new Set<string>()
  for (const b of baris) Object.keys(ambil(b) ?? {}).forEach((k) => s.add(k))
  return [...s]
}

const fmt = (v: unknown) => (v === null || v === undefined || v === '' ? '—' : typeof v === 'number' || /^-?\d+(\.\d+)?$/.test(String(v)) ? angka(v as number | string, 2) : String(v))

type Mode = 'emiten' | 'kelompok' | 'industri'
interface Klas { id: number; sektor: string; subsektor: string; industri: string }

export default function BandingPage() {
  const skema = useSkema('emiten')
  const klas = useDaftar<Klas>('klasifikasi', { dipakai: true })
  // Dari tombol "Bandingkan" di halaman emiten (#/banding?kode=BBCA): langsung mode per emiten dengan kode itu terisi.
  const kodeAwal = queryParam('kode').toUpperCase()
  const [mode, setMode] = useState<Mode>(kodeAwal ? 'emiten' : 'industri')
  const [emiten, setEmiten] = useState(kodeAwal ? `${kodeAwal}, ` : '')
  const [kelompok, setKelompok] = useState('')
  const [sektor, setSektor] = useState('')
  const [subsektor, setSubsektor] = useState('')
  const [industri, setIndustri] = useState('')
  const [tahun, setTahun] = useState('')
  const [periode, setPeriode] = useState('')
  const [params, setParams] = useState<Record<string, string> | null>(null)
  const [urutKunci, setUrutKunci] = useState<string | null>(null)
  const [urutNaik, setUrutNaik] = useState(false)
  const q = useBanding(params ?? {}, params !== null)
  const kelompokOpsi = skema.data?.kelompok_usaha?.choices ?? []
  const semuaKlas = klas.data ?? []
  const sektorOpsi = unikUrut(semuaKlas.map((k) => k.sektor))
  const subOpsi = unikUrut(semuaKlas.filter((k) => k.sektor === sektor).map((k) => k.subsektor))
  const indOpsi = unikUrut(semuaKlas.filter((k) => k.sektor === sektor && (!subsektor || k.subsektor === subsektor)).map((k) => k.industri))
  const bisaCari = mode === 'emiten' ? emiten.trim() !== '' : mode === 'kelompok' ? kelompok !== '' : sektor !== ''

  function ubahMode(m: Mode) {
    setMode(m)
    setParams(null)
  }

  function cari() {
    if (!bisaCari) return
    const dasar: Record<string, string> = { tahun, periode }
    if (mode === 'emiten') dasar.emiten = emiten.replace(/\s+/g, '').toUpperCase()
    else if (mode === 'kelompok') dasar.kelompok_usaha = kelompok
    else Object.assign(dasar, { sektor, subsektor, industri })
    setUrutKunci(null)
    setParams(dasar)
  }

  return (
    <div>
      <Judul sub="Letakkan beberapa emiten berdampingan untuk membandingkan rasio, harga, dan KPI-nya.">Bandingkan emiten</Judul>
      <Card className="mb-4">
        <div className="mb-3 flex flex-wrap gap-4 text-sm">
          {([['industri', 'Satu industri (semua saham)'], ['kelompok', 'Satu kelompok usaha'], ['emiten', 'Pilih kode emiten']] as [Mode, string][]).map(([m, l]) => (
            <label key={m} className="flex items-center gap-1">
              <input type="radio" name="mode" checked={mode === m} onChange={() => ubahMode(m)} /> {l}
            </label>
          ))}
        </div>
        <form className="flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); cari() }}>
          {mode === 'emiten' && (
            <label className="text-sm">Kode emiten (pisah koma)<br />
              <input className={INPUT} value={emiten} onChange={(e) => setEmiten(e.target.value)} placeholder="BBCA,BBRI,BMRI" />
            </label>
          )}
          {mode === 'kelompok' && (
            <label className="text-sm">Kelompok usaha<br />
              <select className={INPUT} value={kelompok} onChange={(e) => setKelompok(e.target.value)}>
                <option value="">— pilih —</option>
                {kelompokOpsi.map((c) => <option key={String(c.value)} value={String(c.value)}>{c.display_name}</option>)}
              </select>
            </label>
          )}
          {mode === 'industri' && (
            <>
              <label className="text-sm">Sektor<br />
                <select className={INPUT} value={sektor} onChange={(e) => { setSektor(e.target.value); setSubsektor(''); setIndustri('') }}>
                  <option value="">— pilih —</option>
                  {sektorOpsi.map((x) => <option key={x} value={x}>{x}</option>)}
                </select>
              </label>
              <label className="text-sm">Sub-sektor (opsional)<br />
                <select className={INPUT} value={subsektor} disabled={!sektor} onChange={(e) => { setSubsektor(e.target.value); setIndustri('') }}>
                  <option value="">Semua</option>
                  {subOpsi.map((x) => <option key={x} value={x}>{x}</option>)}
                </select>
              </label>
              <label className="text-sm">Industri (opsional)<br />
                <select className={INPUT} value={industri} disabled={!sektor} onChange={(e) => setIndustri(e.target.value)}>
                  <option value="">Semua</option>
                  {indOpsi.map((x) => <option key={x} value={x}>{x}</option>)}
                </select>
              </label>
            </>
          )}
          <label className="text-sm">Tahun<br />
            <input className={`${INPUT} w-24`} value={tahun} onChange={(e) => setTahun(e.target.value)} placeholder="2026" />
          </label>
          <label className="text-sm">Periode<br />
            <select className={INPUT} value={periode} onChange={(e) => setPeriode(e.target.value)}>
              <option value="">Terbaru</option>
              {['Q1', 'Q2', 'Q3', 'Q4'].map((x) => <option key={x} value={x}>{x}</option>)}
            </select>
          </label>
          <Button type="submit" disabled={!bisaCari}>Bandingkan</Button>
        </form>
        <p className="mt-2 text-xs text-slate-500">
          {mode === 'industri' && 'Menampilkan semua emiten aktif dalam klasifikasi IDX yang dipilih (maksimal 50). '}
          Isi tahun & periode agar semua emiten dibandingkan pada periode yang sama. Klik judul kolom untuk mengurutkan.
        </p>
      </Card>

      {params && (
        <Muat q={q} kosong="Tidak ada emiten yang cocok.">
          {(d) => {
            const umum = kunciUnik(d.baris, (b) => b.umum)
            const spes = kunciUnik(d.baris, (b) => b.spesifik)
            const kpi = kunciUnik(d.baris, (b) => b.kpi)
            const pasar = ['per', 'pbv', 'dividend_yield_persen']
            const nilaiKolom = (b: BandingBaris, k: string): number | null => {
              const [grup, nama] = [k.slice(0, 1), k.slice(1)]
              const v = grup === 'u' ? b.umum?.[nama] : grup === 'p' ? (b.pasar as Record<string, unknown>)[nama]
                : grup === 's' ? b.spesifik[nama] : b.kpi[nama]?.nilai
              return keAngka(v as string | number | null | undefined)
            }
            const baris = urutKunci === null ? d.baris : [...d.baris].sort((x, y) => {
              const a = nilaiKolom(x, urutKunci), b = nilaiKolom(y, urutKunci)
              if (a === null && b === null) return 0
              if (a === null) return 1
              if (b === null) return -1
              return urutNaik ? a - b : b - a
            })
            const Th = ({ k, teks }: { k: string; teks: string }) => (
              <th
                className="cursor-pointer select-none px-2 py-2 text-right hover:text-slate-800"
                onClick={() => { if (urutKunci === k) setUrutNaik(!urutNaik); else { setUrutKunci(k); setUrutNaik(false) } }}
              >
                {teks}{urutKunci === k ? (urutNaik ? ' ▲' : ' ▼') : ''}
              </th>
            )
            return (
              <Card judul={`${d.baris.length} emiten`}>
                {!d.periode_sama && <div className="mb-3"><Badge warna="kuning">Periode laporan tidak sama antar emiten — hati-hati saat membandingkan.</Badge></div>}
                {d.tipe_laporan.length > 1 && <div className="mb-3"><Badge warna="kuning">Tipe laporan berbeda ({d.tipe_laporan.join(', ')}); hanya kolom umum yang sepadan.</Badge></div>}
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                        <th className="px-2 py-2">Emiten</th>
                        <th className="px-2 py-2">Periode</th>
                        {umum.map((k) => <Th key={`u${k}`} k={`u${k}`} teks={judulField(k)} />)}
                        {pasar.map((k) => <Th key={`p${k}`} k={`p${k}`} teks={judulField(k)} />)}
                        {spes.map((k) => <Th key={`s${k}`} k={`s${k}`} teks={judulField(k)} />)}
                        {kpi.map((k) => <Th key={`k${k}`} k={`k${k}`} teks={k} />)}
                      </tr>
                    </thead>
                    <tbody>
                      {baris.map((b) => (
                        <tr key={b.emiten} className="border-b border-slate-100">
                          <td className="px-2 py-2">
                            <KodeEmiten k={b.emiten} />
                            <div className="text-xs text-slate-500">{b.nama}</div>
                          </td>
                          <td className="px-2 py-2">{b.laporan ? `${b.laporan.tahun} ${b.laporan.periode}` : <Badge warna="merah">Tanpa laporan</Badge>}</td>
                          {umum.map((k) => <td key={`u${k}`} className="px-2 py-2 text-right tabular-nums">{fmt(b.umum?.[k])}</td>)}
                          {pasar.map((k) => <td key={`p${k}`} className="px-2 py-2 text-right tabular-nums">{fmt((b.pasar as Record<string, unknown>)[k])}</td>)}
                          {spes.map((k) => <td key={`s${k}`} className="px-2 py-2 text-right tabular-nums">{fmt(b.spesifik[k])}</td>)}
                          {kpi.map((k) => <td key={`k${k}`} className="px-2 py-2 text-right tabular-nums">{fmt(b.kpi[k]?.nilai)}</td>)}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            )
          }}
        </Muat>
      )}
    </div>
  )
}
