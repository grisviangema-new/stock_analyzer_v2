import type { KpiStatSeri } from '@/lib/types'
import { angka } from '@/lib/format'

const W = 720
const H = 240
const KIRI = 8
const KANAN = 64
const ATAS = 12
const BAWAH = 28

/** Grafik KPI: garis nilai, rata-rata, dan pita +-1 std (tengah) serta +-2 std (luar). */
export default function KpiBandChart({ s }: { s: KpiStatSeri }) {
  const titik = s.titik
  if (titik.length < 2) return <p className="text-sm text-slate-400">Butuh minimal 2 titik untuk grafik.</p>
  const b = s.batas
  const semua = [...titik.map((t) => t.nilai), ...(b ? [b.plus2, b.minus2] : [s.rata])]
  const lo = Math.min(...semua)
  const hi = Math.max(...semua)
  const pad = (hi - lo || Math.abs(hi) || 1) * 0.06
  const y = (v: number) => ATAS + (1 - (v - (lo - pad)) / (hi - lo + 2 * pad)) * (H - ATAS - BAWAH)
  const x = (i: number) => KIRI + (i / (titik.length - 1)) * (W - KIRI - KANAN)
  const garis = titik.map((t, i) => `${x(i)},${y(t.nilai)}`).join(' ')
  const lebar = W - KIRI - KANAN
  const label = (v: number, teks: string, warna: string) => (
    <text x={W - KANAN + 4} y={y(v) + 3} fontSize="10" fill={warna}>{teks} {angka(v, 2)}</text>
  )
  // label tahun di titik pertama tiap tahun
  const tahun: { i: number; th: string }[] = []
  titik.forEach((t, i) => {
    const th = t.tanggal.slice(0, 4)
    if (i === 0 || th !== titik[i - 1].tanggal.slice(0, 4)) tahun.push({ i, th })
  })
  const warnaTitik = (z: number | null) => (z === null ? '#0284c7' : Math.abs(z) >= 2 ? '#e11d48' : Math.abs(z) >= 1 ? '#d97706' : '#0284c7')
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label={`Grafik ${s.nama}`}>
      {b && (
        <>
          <rect x={KIRI} width={lebar} y={y(b.plus2)} height={y(b.minus2) - y(b.plus2)} fill="#0ea5e9" opacity="0.07" />
          <rect x={KIRI} width={lebar} y={y(b.plus1)} height={y(b.minus1) - y(b.plus1)} fill="#0ea5e9" opacity="0.13" />
          {([[b.plus2, '+2σ'], [b.plus1, '+1σ'], [b.minus1, '−1σ'], [b.minus2, '−2σ']] as [number, string][]).map(([v, t]) => (
            <g key={t}>
              <line x1={KIRI} x2={KIRI + lebar} y1={y(v)} y2={y(v)} stroke="rgb(var(--c-slate-400))" strokeDasharray="2 3" strokeWidth="1" />
              {label(v, t, 'rgb(var(--c-slate-500))')}
            </g>
          ))}
        </>
      )}
      <line x1={KIRI} x2={KIRI + lebar} y1={y(s.rata)} y2={y(s.rata)} stroke="rgb(var(--c-slate-600))" strokeDasharray="6 3" strokeWidth="1.2" />
      {label(s.rata, 'rata', 'rgb(var(--c-slate-700))')}
      <polyline points={garis} fill="none" stroke="#0369a1" strokeWidth="1.8" strokeLinejoin="round" />
      {titik.map((t, i) => (
        <circle key={t.tanggal} cx={x(i)} cy={y(t.nilai)} r={i === titik.length - 1 ? 4.2 : 2.6} fill={warnaTitik(t.z)} stroke="white" strokeWidth="1">
          <title>{`${t.tanggal}: ${angka(t.nilai, 2)}${t.z === null ? '' : ` (z ${angka(t.z, 2)})`}`}</title>
        </circle>
      ))}
      {tahun.map(({ i, th }) => <text key={th} x={x(i)} y={H - 8} fontSize="10" fill="rgb(var(--c-slate-500))" textAnchor="middle">{th}</text>)}
    </svg>
  )
}
