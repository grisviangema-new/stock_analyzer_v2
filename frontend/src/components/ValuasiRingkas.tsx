import { useNilaiWajar } from '@/hooks/useApi'
import { angka, persen, warnaTanda } from '@/lib/format'
import { Badge } from '@/components/ui'
import type { MetodeNilaiWajar } from '@/lib/types'

type Stat = {
  n: number; n_awal?: number; dibuang?: number[]; rata: number; std: number; sekarang: number | null; z: number | null; minimum: number; maksimum: number
  level: Record<'minus2' | 'minus1' | 'rata' | 'plus1' | 'plus2', number | null>
  harga: Record<'minus2' | 'minus1' | 'rata' | 'plus1' | 'plus2', number | null>
}

const BARIS: { k: 'plus2' | 'plus1' | 'rata' | 'minus1' | 'minus2'; label: string }[] = [
  { k: 'plus2', label: '+2 std' }, { k: 'plus1', label: '+1 std' }, { k: 'rata', label: 'Rata-rata' },
  { k: 'minus1', label: '−1 std' }, { k: 'minus2', label: '−2 std' },
]

function Pita({ judul, s, harga, satuan }: { judul: string; s: Stat | null | undefined; harga: number | null | undefined; satuan: string }) {
  if (!s) {
    return (
      <div className="rounded-lg border border-slate-200 p-3">
        <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{judul} historis</div>
        <p className="mt-1 text-sm text-slate-400">Belum cukup riwayat (butuh minimal 4 tahun harga akhir tahun dan laporan tahunan).</p>
      </div>
    )
  }
  const kini = s.sekarang
  return (
    <div className="rounded-lg border border-slate-200 p-3">
      <div className="mb-1 flex flex-wrap items-baseline justify-between gap-1">
        <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{judul} historis · {s.n} tahun</div>
        <div className="text-xs text-slate-500">
          kini {kini === null ? '—' : `${angka(kini, 2)}${satuan}`}{s.z !== null && <> · z {angka(s.z, 2)}</>}
        </div>
      </div>
      {s.dibuang && s.dibuang.length > 0 && (
        <div className="mb-2 rounded bg-amber-50 px-2 py-1 text-xs text-amber-800">
          {s.dibuang.length} pencilan dikeluarkan dari hitungan ({s.dibuang.map((x) => `${angka(x, 1)}${satuan}`).join(', ')}) agar rata-rata dan std tidak melenceng; tersisa {s.n} dari {s.n_awal ?? s.n} tahun.
        </div>
      )}
      <div className="mb-2 text-xs text-slate-500">rata-rata {angka(s.rata, 2)}{satuan} · std {angka(s.std, 2)} · rentang {angka(s.minimum, 1)}–{angka(s.maksimum, 1)}{satuan}</div>
      <table className="w-full text-sm">
        <thead><tr className="text-left text-xs text-slate-500">
          <th className="font-medium">Level</th><th className="text-right font-medium">{judul}</th>
          <th className="text-right font-medium">Harga tersirat</th><th className="text-right font-medium">vs harga kini</th>
        </tr></thead>
        <tbody>
          {BARIS.map(({ k, label }) => {
            const lv = s.level[k]
            const hrg = s.harga[k]
            const pot = harga && hrg !== null ? (hrg / harga - 1) * 100 : null
            return (
              <tr key={k} className={`border-t border-slate-100 ${k === 'rata' ? 'bg-slate-50 font-medium' : ''}`}
                title={lv === null ? 'Rata-rata dikurangi simpangan baku jatuh di bawah nol: sebaran historis terlalu lebar sehingga level ini tidak bermakna.' : undefined}>
                <td className="py-1">{label}</td>
                <td className="text-right tabular-nums">{lv === null ? '—' : `${angka(lv, 2)}${satuan}`}</td>
                <td className="text-right tabular-nums">{hrg === null ? '—' : angka(hrg, 0)}</td>
                <td className={`text-right tabular-nums ${warnaTanda(pot)}`}>{pot === null ? '—' : persen(pot, 1)}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function Metode({ daftar, harga }: { daftar: MetodeNilaiWajar[]; harga: number | null | undefined }) {
  const cocok = daftar.filter((m) => m.cocok && m.nilai_wajar !== null)
  const terendah = cocok.length ? cocok.reduce((a, b) => ((b.nilai_wajar as number) < (a.nilai_wajar as number) ? b : a)) : null
  const mos = cocok.map((m) => m.mos_persen).filter((x): x is number => x !== null)
  const mosRata = mos.length ? mos.reduce((a, b) => a + b, 0) / mos.length : null
  return (
    <div className="rounded-lg border border-slate-200 p-3">
      <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Nilai wajar (metode yang cocok)</div>
      {cocok.length === 0 ? (
        <p className="text-sm text-slate-400">Belum ada metode yang cocok atau data belum cukup. Lihat tab Valuasi &amp; analisis → Nilai wajar.</p>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <div className="text-xs text-slate-500">MOS rata-rata</div>
              <div className={`text-lg font-semibold tabular-nums ${warnaTanda(mosRata)}`}>{mosRata === null ? '—' : persen(mosRata, 1)}</div>
              <div className="text-xs text-slate-500">dari {mos.length} metode</div>
            </div>
            <div>
              <div className="text-xs text-slate-500">Target harga terendah</div>
              <div className="text-lg font-semibold tabular-nums">{terendah ? `Rp ${angka(terendah.nilai_wajar, 0)}` : '—'}</div>
              {terendah && <div className="text-xs text-slate-500">{terendah.nama}{harga ? ` · ${persen(((terendah.nilai_wajar as number) / harga - 1) * 100, 1)} dari harga kini` : ''}</div>}
            </div>
          </div>
          <ul className="mt-3 space-y-1 text-sm">
            {[...cocok].sort((a, b) => (a.nilai_wajar as number) - (b.nilai_wajar as number)).map((m) => (
              <li key={m.metode} className="flex items-center justify-between gap-2">
                <span>{m.nama}{terendah?.metode === m.metode && <Badge warna="kuning">terendah</Badge>}</span>
                <span className="tabular-nums text-slate-600">Rp {angka(m.nilai_wajar, 0)} <span className={warnaTanda(m.mos_persen)}>(MOS {persen(m.mos_persen, 0)})</span></span>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-xs text-slate-400">Hanya metode yang cocok untuk emiten ini. Rincian dan asumsi di tab Valuasi &amp; analisis.</p>
        </>
      )}
    </div>
  )
}

/** Di bawah kartu Pasar: pita PER/PBV historis (rata-rata, ±1/±2 std) beserta harga tersirat, serta MOS dan target terendah nilai wajar. */
export default function ValuasiRingkas({ kode }: { kode: string }) {
  const q = useNilaiWajar(kode, {})
  if (q.isLoading) return <p className="mt-4 text-xs text-slate-400">Memuat statistik valuasi…</p>
  const d = q.data
  if (!d || !d.tersedia) return null
  const harga = d.harga ?? null
  return (
    <div className="mt-4 grid gap-3 border-t border-slate-100 pt-4 lg:grid-cols-3">
      <Pita judul="PER" s={d.rasio_historis?.per} harga={harga} satuan="x" />
      <Pita judul="PBV" s={d.rasio_historis?.pbv} harga={harga} satuan="x" />
      <Metode daftar={d.nilai_wajar?.metode ?? []} harga={harga} />
      <p className="text-xs text-slate-400 lg:col-span-3">
        Harga tersirat = PER (atau PBV) pada level tersebut × EPS (atau BVPS) terkini{d.periode_acuan ? ` (${d.periode_acuan}${d.dianualisasi ? ', disetahunkan' : ''})` : ''}.
        Statistik memakai PER/PBV akhir tahun sepanjang riwayat yang tersedia. Ini gambaran historis, bukan jaminan harga akan mencapainya.
      </p>
    </div>
  )
}
