import { useState } from 'react'
import { useDaftar, useScreener, useSkema } from '@/hooks/useApi'
import { Badge, Button, Card, Judul, Muat } from '@/components/ui'
import { angka, persen } from '@/lib/format'
import { href } from '@/lib/router'
import type { KodeKriteria, ScreenerBaris } from '@/lib/types'

const INPUT = 'rounded-md border border-slate-300 px-2 py-1.5 text-sm'
const KRITERIA: { kode: KodeKriteria; pendek: string; panjang: string }[] = [
  { kode: 'pertumbuhan_laba', pendek: 'Laba↑', panjang: 'Pendapatan & laba bersih tumbuh' },
  { kode: 'kas_tumbuh', pendek: 'Kas↑', panjang: 'Kas tumbuh' },
  { kode: 'ekuitas_tumbuh', pendek: 'Ekuitas↑', panjang: 'Ekuitas tumbuh' },
  { kode: 'npm', pendek: 'NPM', panjang: 'Net Profit Margin > 10%' },
  { kode: 'per', pendek: 'PER', panjang: 'PER < 10x' },
  { kode: 'pbv', pendek: 'PBV', panjang: 'PBV < 2x' },
  { kode: 'pcf', pendek: 'PCF', panjang: 'PCF < 10x' },
  { kode: 'der', pendek: 'DER', panjang: 'DER < 1x (tidak berlaku untuk bank, konstruksi, investment)' },
  { kode: 'roe', pendek: 'ROE', panjang: 'ROE > 15%' },
]
interface Klas { id: number; sektor: string }
const unik = (a: string[]) => [...new Set(a.filter(Boolean))].sort()

const URUT = [
  ['jumlah_lulus', 'Jumlah kriteria lulus'], ['mos_rata_persen', 'Margin of Safety'], ['per', 'PER'], ['peg', 'PEG'],
  ['pbv', 'PBV'], ['roe_persen', 'ROE'], ['npm_persen', 'Net margin'], ['emiten', 'Kode'],
] as const

function Titik({ v }: { v: boolean | null }) {
  const kelas = v === null ? 'bg-slate-200' : v ? 'bg-emerald-500' : 'bg-rose-400'
  return <span className={`inline-block h-3.5 w-3.5 rounded-sm ${kelas}`} title={v === null ? 'data kosong / tidak berlaku' : v ? 'lulus' : 'tidak lulus'} />
}

function Baris({ b }: { b: ScreenerBaris }) {
  const mos = b.mos_rata_persen
  return (
    <tr className="border-b border-slate-100 hover:bg-slate-50">
      <td className="px-2 py-1.5">
        <a href={href(`/emiten/${b.emiten}`)} className="font-semibold text-sky-700 hover:underline">{b.emiten}</a>
        <div className="max-w-[14rem] truncate text-xs text-slate-500">{b.nama}</div>
      </td>
      <td className="px-2 py-1.5 text-right tabular-nums">{angka(b.harga, 0)}</td>
      <td className="px-2 py-1.5 text-center">
        <Badge warna={b.jumlah_lulus >= 7 ? 'hijau' : b.jumlah_lulus >= 5 ? 'kuning' : 'abu'}>{b.jumlah_lulus}/{b.jumlah_dinilai}</Badge>
      </td>
      <td className="px-2 py-1.5">
        <div className="flex justify-center gap-1">
          {KRITERIA.map((k) => <Titik key={k.kode} v={b.kriteria[k.kode]} />)}
        </div>
      </td>
      <td className="px-2 py-1.5 text-right tabular-nums">{angka(b.per, 1)}</td>
      <td className={`px-2 py-1.5 text-right tabular-nums ${b.peg !== null && b.peg !== undefined && b.peg < 1 ? 'font-semibold text-emerald-600' : ''}`} title={b.peg_label ?? undefined}>{angka(b.peg, 2)}</td>
      <td className="px-2 py-1.5 text-right tabular-nums">{angka(b.pbv, 2)}</td>
      <td className="px-2 py-1.5 text-right tabular-nums">{persen(b.roe_persen, 1)}</td>
      <td className="px-2 py-1.5 text-right tabular-nums">{persen(b.npm_persen, 1)}</td>
      <td className={`px-2 py-1.5 text-right tabular-nums ${mos !== null && mos >= 30 ? 'font-semibold text-emerald-600' : ''}`}>
        {mos === null ? '—' : persen(mos, 1)}
      </td>
      <td className="px-2 py-1.5 text-xs text-slate-500">{b.periode_acuan}</td>
    </tr>
  )
}

export default function ScreenerPage() {
  const skema = useSkema('emiten')
  const klas = useDaftar<Klas>('klasifikasi')
  const [kelompok, setKelompok] = useState('')
  const [sektor, setSektor] = useState('')
  const [q, setQ] = useState('')
  const [minLulus, setMinLulus] = useState('7')
  const [mosMin, setMosMin] = useState('')
  const [wajib, setWajib] = useState<KodeKriteria[]>([])
  const [urut, setUrut] = useState('jumlah_lulus')
  const [params, setParams] = useState<Record<string, string>>({ min_lulus: '7', urut: 'jumlah_lulus' })
  const hasil = useScreener(params, true)
  const kelompokOpsi = skema.data?.kelompok_usaha?.choices ?? []
  const sektorOpsi = unik((klas.data ?? []).map((k) => k.sektor))

  function cari() {
    const p: Record<string, string> = { min_lulus: minLulus, urut }
    if (kelompok) p.kelompok_usaha = kelompok
    if (sektor) p.sektor = sektor
    if (q.trim()) p.q = q.trim()
    if (mosMin.trim()) p.mos_min = mosMin.replace(',', '.')
    if (wajib.length) p.wajib = wajib.join(',')
    setParams(p)
  }

  return (
    <div>
      <Judul>Screener saham (metode Cheat Sheet)</Judul>
      <Card className="mb-4">
        <form className="flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); cari() }}>
          <label className="text-sm">Cari kode / nama<br />
            <input className={`${INPUT} w-40`} value={q} onChange={(e) => setQ(e.target.value)} placeholder="BBCA" />
          </label>
          <label className="text-sm">Sektor<br />
            <select className={INPUT} value={sektor} onChange={(e) => setSektor(e.target.value)}>
              <option value="">Semua</option>
              {sektorOpsi.map((x) => <option key={x} value={x}>{x}</option>)}
            </select>
          </label>
          <label className="text-sm">Kelompok usaha<br />
            <select className={INPUT} value={kelompok} onChange={(e) => setKelompok(e.target.value)}>
              <option value="">Semua</option>
              {kelompokOpsi.map((c) => <option key={String(c.value)} value={String(c.value)}>{c.display_name}</option>)}
            </select>
          </label>
          <label className="text-sm">Minimal lulus<br />
            <select className={INPUT} value={minLulus} onChange={(e) => setMinLulus(e.target.value)}>
              {[0, 3, 4, 5, 6, 7, 8, 9].map((n) => <option key={n} value={n}>{n === 0 ? 'Semua' : `≥ ${n} dari 9`}</option>)}
            </select>
          </label>
          <label className="text-sm">MOS rata-rata minimal (%)<br />
            <input className={`${INPUT} w-28`} value={mosMin} onChange={(e) => setMosMin(e.target.value)} placeholder="30" inputMode="decimal" />
          </label>
          <label className="text-sm">Urutkan<br />
            <select className={INPUT} value={urut} onChange={(e) => setUrut(e.target.value)}>
              {URUT.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
            </select>
          </label>
          <Button type="submit">Cari</Button>
        </form>
        <fieldset className="mt-3">
          <legend className="text-xs text-slate-500">Kriteria yang wajib lulus:</legend>
          <div className="mt-1 flex flex-wrap gap-x-4 gap-y-1">
            {KRITERIA.map((k) => (
              <label key={k.kode} className="flex items-center gap-1 text-sm" title={k.panjang}>
                <input
                  type="checkbox" checked={wajib.includes(k.kode)}
                  onChange={(e) => setWajib(e.target.checked ? [...wajib, k.kode] : wajib.filter((x) => x !== k.kode))}
                />
                {k.panjang.replace(/ \(.*\)/, '')}
              </label>
            ))}
          </div>
        </fieldset>
        <p className="mt-2 text-xs text-slate-500">
          Mengikuti manual Cheat Sheet: kotak hijau = lulus, merah = tidak lulus, abu-abu = data kosong atau tidak berlaku.
          Angka PER/ROE/PCF memakai laporan terbaru yang dianualisasi dan harga terakhir di database. MOS rata-rata dihitung dari
          metode nilai wajar yang cocok (lihat tab “Nilai wajar” di halaman emiten).
        </p>
      </Card>

      <Muat q={hasil} kosong="Tidak ada emiten yang cocok.">
        {(d) => (
          <Card judul={`${d.jumlah_cocok} emiten cocok dari ${d.jumlah_dianalisis} dianalisis${d.ditampilkan < d.jumlah_cocok ? ` (menampilkan ${d.ditampilkan})` : ''}`}>
            {d.data.length === 0 ? (
              <p className="py-6 text-center text-sm text-slate-400">
                Tidak ada emiten yang memenuhi syarat. Turunkan “minimal lulus” atau jalankan <code>import_cheatsheet</code> bila data keuangan masih kosong.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs text-slate-500">
                      <th className="px-2 py-1.5 text-left font-medium">Emiten</th>
                      <th className="px-2 py-1.5 text-right font-medium">Harga</th>
                      <th className="px-2 py-1.5 font-medium">Lulus</th>
                      <th className="px-2 py-1.5 font-medium">
                        <div className="flex justify-center gap-1">
                          {KRITERIA.map((k) => <span key={k.kode} className="w-3.5 text-center text-[9px]" title={k.panjang}>{k.pendek.slice(0, 2)}</span>)}
                        </div>
                      </th>
                      <th className="px-2 py-1.5 text-right font-medium">PER</th>
                      <th className="px-2 py-1.5 text-right font-medium" title="PER / pertumbuhan laba (%). < 1 murah terhadap growth">PEG</th>
                      <th className="px-2 py-1.5 text-right font-medium">PBV</th>
                      <th className="px-2 py-1.5 text-right font-medium">ROE</th>
                      <th className="px-2 py-1.5 text-right font-medium">NPM</th>
                      <th className="px-2 py-1.5 text-right font-medium">MOS</th>
                      <th className="px-2 py-1.5 text-left font-medium">Laporan</th>
                    </tr>
                  </thead>
                  <tbody>{d.data.map((b) => <Baris key={b.emiten} b={b} />)}</tbody>
                </table>
              </div>
            )}
          </Card>
        )}
      </Muat>
    </div>
  )
}
