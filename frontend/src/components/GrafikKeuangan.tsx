import { useEffect, useRef, useState } from 'react'
import { angka, judulUnit, PEMBAGI_UNIT, pilihUnit, uang, type UnitUang } from '@/lib/format'

export interface SeriKeu {
  kunci: string
  nama: string
  warna: string
  data: (number | null)[]
  /** garis putus-putus sebagai penanda tambahan selain warna */
  putus?: boolean
}

/** Satu baris tabel gaya laporan keuangan (pos di kiri, periode di kanan). */
export interface BarisLaporan {
  nama: string
  nilai: (number | null)[]
  tebal?: boolean
  /** menjorok ke dalam (rincian dari pos di atasnya) */
  masuk?: boolean
}

export type JenisGrafik = 'batang' | 'garis' | 'tumpuk'
export type ModeGrafik = 'uang' | 'persen' | 'kali' | 'hari' | 'angka'

/** Urutan hue kategorikal tetap (palet referensi dataviz). Warna mengikuti item, bukan urutan pilihan. */
export const PALET = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#008300', '#6250d6', '#e34948']

const TINGGI_DEFAULT = 280
const PAD = { r: 18, t: 14, b: 30 }

function useLebar(): [React.RefObject<HTMLDivElement>, number] {
  const ref = useRef<HTMLDivElement>(null)
  const [lebar, setLebar] = useState(640)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const ukur = () => setLebar(Math.max(300, Math.round(el.getBoundingClientRect().width)))
    ukur()
    if (typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(ukur)
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  return [ref, lebar]
}

/** Skala sumbu dengan langkah "cantik" (1, 2, 5 x 10^n). */
function skalaBagus(min: number, max: number, n = 5) {
  if (!(max > min)) max = min + 1
  const kasar = (max - min) / n
  const p = 10 ** Math.floor(Math.log10(kasar))
  const f = kasar / p
  const langkah = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p
  const awal = Math.floor(min / langkah + 1e-9) * langkah
  const akhir = Math.ceil(max / langkah - 1e-9) * langkah
  const ticks: number[] = []
  for (let v = awal; v <= akhir + langkah * 1e-6; v += langkah) ticks.push(Math.abs(v) < langkah * 1e-9 ? 0 : v)
  return { awal, akhir, langkah, ticks }
}

function desimalTick(langkahTampil: number): number {
  if (langkahTampil >= 1) return Number.isInteger(Math.round(langkahTampil * 1e6) / 1e6) ? 0 : 1
  return Math.min(3, Math.ceil(-Math.log10(langkahTampil) - 1e-9))
}

function TabelLaporan({ label, baris, mataUang, unit }: { label: string[]; baris: BarisLaporan[]; mataUang: string; unit: UnitUang }) {
  const nilai = baris.flatMap((b) => b.nilai).filter((x): x is number => x !== null && Number.isFinite(x))
  const maks = nilai.length ? Math.max(...nilai.map(Math.abs)) : 0
  const u = unit === 'otomatis' ? pilihUnit(maks, mataUang) : unit
  const bagi = PEMBAGI_UNIT[u]
  const besar = maks / bagi
  const dec = besar >= 1000 ? 0 : besar >= 100 ? 1 : 2
  const fmt = (v: number | null) => {
    if (v === null) return '—'
    const t = angka(Math.abs(v / bagi), dec)
    return v < 0 && Math.abs(v / bagi) >= 0.5 * 10 ** -dec ? `(${t})` : t
  }
  return (
    <div>
      <div className="mb-1 text-xs text-slate-500">Dalam {u === 'juta' ? 'jutaan' : u} {mataUang}; angka dalam kurung bernilai negatif.</div>
      <div className="max-h-[32rem] overflow-auto rounded border border-slate-200">
        <table className="min-w-full border-separate border-spacing-0 text-sm">
          <thead>
            <tr className="text-xs text-slate-500">
              <th className="sticky left-0 top-0 z-20 border-b border-r border-slate-200 bg-slate-50 px-3 py-2 text-left font-medium">Pos laporan</th>
              {label.map((l) => <th key={l} className="sticky top-0 z-10 whitespace-nowrap border-b border-slate-200 bg-slate-50 px-3 py-2 text-right font-medium">{l}</th>)}
            </tr>
          </thead>
          <tbody>
            {baris.map((b) => (
              <tr key={b.nama} className={b.tebal ? 'bg-slate-50/70 font-semibold' : ''}>
                <td className={`sticky left-0 z-10 whitespace-nowrap border-b border-r border-slate-100 px-3 py-1.5 ${b.tebal ? 'bg-slate-50' : 'bg-white'} ${b.masuk ? 'pl-7 text-slate-600' : ''}`}>{b.nama}</td>
                {b.nilai.map((v, i) => (
                  <td key={i} className={`whitespace-nowrap border-b border-slate-100 px-3 py-1.5 text-right tabular-nums ${v !== null && v < 0 ? 'text-rose-600' : ''}`}>{fmt(v)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default function GrafikKeuangan({ label, seri, jenis, mode, mataUang = 'IDR', unit = 'otomatis', tinggi = TINGGI_DEFAULT, judul, tabelLaporan, satuan }: {
  label: string[]
  seri: SeriKeu[]
  jenis: JenisGrafik
  mode: ModeGrafik
  mataUang?: string
  unit?: UnitUang
  tinggi?: number
  judul?: string
  /** keterangan satuan untuk sumbu y pada mode 'angka' */
  satuan?: string
  /** bila diisi, "Lihat sebagai tabel" menampilkan laporan keuangan lengkap (pos ke bawah, periode ke kanan) */
  tabelLaporan?: BarisLaporan[]
}) {
  const [ref, W] = useLebar()
  const [hover, setHover] = useState<number | null>(null)
  const [tabel, setTabel] = useState(false)
  const H = tinggi
  const n = label.length

  const semua = seri.flatMap((s) => s.data).filter((x): x is number => x !== null && Number.isFinite(x))
  if (n === 0 || seri.length === 0 || semua.length === 0) {
    return <div className="py-8 text-center text-sm text-slate-400">Pilih minimal satu data (centang di atas) atau data belum tersedia.</div>
  }

  // satuan sumbu
  const maksAbs = Math.max(...semua.map(Math.abs))
  const unitPakai = unit === 'otomatis' ? pilihUnit(maksAbs, mataUang) : unit
  const bagi = mode === 'uang' ? PEMBAGI_UNIT[unitPakai] : 1
  const nilai = (v: number | null) => (v === null ? null : v / bagi)

  // domain
  let lo = Infinity
  let hi = -Infinity
  if (jenis === 'tumpuk') {
    for (let i = 0; i < n; i++) {
      let pos = 0
      let neg = 0
      for (const s of seri) { const v = nilai(s.data[i]); if (v !== null) { if (v >= 0) pos += v; else neg += v } }
      lo = Math.min(lo, neg); hi = Math.max(hi, pos)
    }
  } else {
    for (const v of semua) { lo = Math.min(lo, v / bagi); hi = Math.max(hi, v / bagi) }
  }
  const pakaiNol = mode === 'uang' || jenis !== 'garis' || (lo < 0 && hi > 0)
  if (pakaiNol) { lo = Math.min(lo, 0); hi = Math.max(hi, 0) } else { const sisi = (hi - lo || Math.abs(hi) || 1) * 0.1; lo -= sisi; hi += sisi }
  const sk = skalaBagus(lo, hi)

  const dec = mode === 'hari' ? 0 : desimalTick(sk.langkah)
  const fmtTick = (v: number) => {
    const t = angka(v, dec)
    return mode === 'persen' ? `${t}%` : mode === 'kali' ? `${t}x` : t
  }
  const fmtPenuh = (v: number | null) => {
    if (v === null) return '—'
    if (mode === 'uang') return uang(v, 1, mataUang)
    if (mode === 'persen') return `${angka(v, 1)}%`
    if (mode === 'kali') return `${angka(v, 2)}x`
    if (mode === 'angka') return angka(v, Math.abs(v) >= 1000 ? 0 : Math.abs(v) >= 100 ? 1 : 2)
    return `${angka(v, 0)} hari`
  }
  const fmtLabel = (v: number) => angka(v, mode === 'uang' ? (Math.abs(v) >= 100 ? 0 : Math.max(dec, 1)) : mode === 'hari' ? 0 : 1)

  const labelTick = sk.ticks.map(fmtTick)
  const padL = Math.max(...labelTick.map((t) => t.length)) * 6.8 + 16
  const lebar = W - padL - PAD.r
  const tinggiPlot = H - PAD.t - PAD.b
  const y = (v: number) => PAD.t + ((sk.akhir - v) / (sk.akhir - sk.awal)) * tinggiPlot
  const grup = lebar / n
  const x = (i: number) => padL + grup * (i + 0.5)
  const y0 = y(0)

  // label sumbu X: dari kanan agar periode terbaru selalu tampil, jarak minimum antar label
  const jarakMin = 54
  const tampil: number[] = []
  let terakhir = Infinity
  for (let i = n - 1; i >= 0; i--) {
    if (terakhir - x(i) >= jarakMin || tampil.length === 0) { tampil.push(i); terakhir = x(i) }
  }

  function gerak(e: React.PointerEvent<SVGSVGElement>) {
    const r = e.currentTarget.getBoundingClientRect()
    const px = e.clientX - r.left
    const i = Math.floor((px - padL) / grup)
    setHover(i < 0 || i >= n ? null : i)
  }

  // geometri batang
  const garis = jenis === 'garis'
  const k = seri.length
  const lebarBatang = jenis === 'tumpuk' ? Math.min(grup * 0.62, 48) : Math.min((grup * 0.72) / k, 30)
  const bayangan = 2 // celah 2px antar-isi

  const labelAkhir = seri.length <= 4

  return (
    <div ref={ref}>
      <div className="mb-1 flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className="font-medium text-slate-600">
          {judul ? `${judul} — ` : ''}{mode === 'uang' ? judulUnit(mataUang, unitPakai) : mode === 'persen' ? 'Persen (%)' : mode === 'kali' ? 'Kali (x)' : mode === 'angka' ? (satuan || 'Nilai') : 'Hari'}
        </span>
        <button type="button" className="text-sky-700 hover:underline" onClick={() => setTabel(!tabel)}>
          {tabel ? 'Tampilkan grafik' : 'Lihat sebagai tabel'}
        </button>
      </div>

      {tabel ? (
        tabelLaporan && tabelLaporan.length > 0
          ? <TabelLaporan label={label} baris={tabelLaporan} mataUang={mataUang} unit={unit} />
          : (
            <div className="max-h-72 overflow-auto">
              <table className="min-w-full text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-left text-slate-500">
                    <th className="px-2 py-1 font-medium">Periode</th>
                    {seri.map((s) => <th key={s.kunci} className="px-2 py-1 text-right font-medium">{s.nama}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {label.map((l, i) => (
                    <tr key={l} className="border-b border-slate-50">
                      <td className="px-2 py-1">{l}</td>
                      {seri.map((s) => <td key={s.kunci} className="px-2 py-1 text-right tabular-nums">{fmtPenuh(s.data[i])}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
      ) : (
        <div className="relative">
          <svg
            width={W} height={H} viewBox={`0 0 ${W} ${H}`} className="block max-w-full" role="img"
            aria-label={`Grafik ${seri.map((s) => s.nama).join(', ')}`}
            onPointerMove={gerak} onPointerLeave={() => setHover(null)}
          >
            {/* grid & sumbu Y di sisi kiri */}
            {sk.ticks.map((t, j) => (
              <g key={j}>
                <line x1={padL} x2={W - PAD.r} y1={y(t)} y2={y(t)} stroke={t === 0 ? 'rgb(var(--c-slate-400))' : 'rgb(var(--c-slate-200))'} strokeWidth={t === 0 ? 1 : 1} />
                <text x={padL - 8} y={y(t) + 4} textAnchor="end" fontSize="11" fill="rgb(var(--c-slate-500))" className="tabular-nums">{labelTick[j]}</text>
              </g>
            ))}
            {tampil.map((i) => (
              <text key={i} x={x(i)} y={H - 10} textAnchor="middle" fontSize="11" fill="rgb(var(--c-slate-500))">{label[i]}</text>
            ))}

            {hover !== null && (
              <rect x={padL + grup * hover} y={PAD.t} width={grup} height={tinggiPlot} fill="rgb(var(--c-slate-100))" opacity={0.8} />
            )}

            {/* batang berkelompok */}
            {jenis === 'batang' && seri.map((s, si) => s.data.map((raw, i) => {
              const v = nilai(raw)
              if (v === null) return null
              const x0 = x(i) - (lebarBatang * k) / 2 + si * lebarBatang
              const atas = Math.min(y(v), y0)
              const h = Math.max(Math.abs(y(v) - y0), 1)
              return <rect key={`${s.kunci}-${i}`} x={x0 + bayangan / 2} y={atas} width={Math.max(lebarBatang - bayangan, 2)} height={h} rx={2} fill={s.warna} />
            }))}

            {/* batang bertumpuk: positif ke atas, negatif ke bawah */}
            {jenis === 'tumpuk' && label.map((_, i) => {
              let pos = 0
              let neg = 0
              return seri.map((s) => {
                const v = nilai(s.data[i])
                if (v === null || v === 0) return null
                const dari = v >= 0 ? pos : neg
                const ke = dari + v
                if (v >= 0) pos = ke; else neg = ke
                const yA = Math.min(y(dari), y(ke))
                const h = Math.max(Math.abs(y(dari) - y(ke)) - bayangan, 1)
                return <rect key={`${s.kunci}-${i}`} x={x(i) - lebarBatang / 2} y={yA + (v >= 0 ? bayangan : 0)} width={lebarBatang} height={h} fill={s.warna} />
              })
            })}

            {/* garis */}
            {garis && seri.map((s) => {
              const titik = s.data.map((d, i) => ({ i, v: nilai(d) })).filter((p): p is { i: number; v: number } => p.v !== null)
              return (
                <g key={s.kunci}>
                  <polyline fill="none" stroke={s.warna} strokeWidth={2} strokeLinejoin="round" strokeDasharray={s.putus ? '6 4' : undefined}
                    points={titik.map((p) => `${x(p.i)},${y(p.v)}`).join(' ')} />
                  {titik.length <= 30 && titik.map((p) => (
                    <circle key={p.i} cx={x(p.i)} cy={y(p.v)} r={3.5} fill={s.warna} stroke="rgb(var(--c-white))" strokeWidth={2} />
                  ))}
                </g>
              )
            })}

            {/* label nilai periode terbaru (maks. 4 seri) */}
            {labelAkhir && jenis !== 'tumpuk' && seri.map((s, si) => {
              let li = -1
              s.data.forEach((d, i) => { if (d !== null) li = i })
              if (li < 0) return null
              const v = nilai(s.data[li])!
              const xx = garis ? x(li) : x(li) - (lebarBatang * k) / 2 + si * lebarBatang + lebarBatang / 2
              const dekatKanan = xx > W - PAD.r - 34
              const teks = mode === 'persen' ? `${fmtLabel(v)}%` : mode === 'kali' ? `${fmtLabel(v)}x` : fmtLabel(v)
              return (
                <text key={s.kunci} x={xx} y={v >= 0 ? y(v) - 7 : y(v) + 15} textAnchor={dekatKanan ? 'end' : 'middle'}
                  fontSize="11" fontWeight="600" fill="rgb(var(--c-slate-700))" className="tabular-nums">{teks}</text>
              )
            })}
          </svg>

          {hover !== null && (
            <div
              className="pointer-events-none absolute z-10 rounded-md border border-slate-200 bg-white px-3 py-2 text-xs shadow-md"
              style={{ top: 4, [x(hover) > W / 2 ? 'right' : 'left']: x(hover) > W / 2 ? W - x(hover) + 12 : x(hover) + 12 }}
            >
              <div className="mb-1 font-semibold text-slate-700">{label[hover]}</div>
              {seri.map((s) => (
                <div key={s.kunci} className="flex items-center justify-between gap-4 whitespace-nowrap">
                  <span className="flex items-center gap-1.5 text-slate-600">
                    <span className="inline-block h-2 w-2 rounded-sm" style={{ background: s.warna }} />{s.nama}
                  </span>
                  <span className="tabular-nums font-medium text-slate-800">{fmtPenuh(nilai(s.data[hover]) === null ? null : (nilai(s.data[hover]) as number) * bagi)}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {seri.length >= 2 && !tabel && (
        <div className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-600">
          {seri.map((s) => (
            <span key={s.kunci} className="flex items-center gap-1.5">
              <span className="inline-block h-2.5 w-2.5 rounded-sm" style={{ background: s.warna }} />{s.nama}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}
