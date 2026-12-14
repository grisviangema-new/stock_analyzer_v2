import { useState } from 'react'
import { keAngka, type Nilai } from '@/lib/format'

export interface Seri {
  nama: string
  warna: string
  data: Nilai[]
}

const W = 640
const PAD = { l: 62, r: 14, t: 14, b: 28 }

/**
 * Grafik garis SVG tanpa library.
 * - label: teks sumbu X (satu per titik); label berulang disembunyikan otomatis dan label dijarangkan agar tidak bertumpuk.
 * - labelDetail: teks lengkap untuk kotak info saat kursor digerakkan di atas grafik (default = label).
 * - tanpaNol: sumbu Y tidak dipaksa mulai dari 0 (cocok untuk harga/yield/kurs agar pergerakannya terlihat).
 */
export default function LineChart({ label, labelDetail, seri, format, tinggi = 200, tanpaNol = false }: {
  label: string[]; labelDetail?: string[]; seri: Seri[]; format: (n: number) => string; tinggi?: number; tanpaNol?: boolean
}) {
  const [hover, setHover] = useState<number | null>(null)
  const H = tinggi
  const nilai = seri.flatMap((s) => s.data.map(keAngka)).filter((x): x is number => x !== null)
  if (nilai.length === 0 || label.length === 0) {
    return <div className="py-6 text-center text-sm text-slate-400">Tidak ada data untuk grafik.</div>
  }
  let min = Math.min(...nilai)
  let max = Math.max(...nilai)
  if (!tanpaNol) { min = Math.min(min, 0); max = Math.max(max, 0) }
  if (min === max) { min -= 1; max += 1 }
  if (tanpaNol) { const sisi = (max - min) * 0.08; min -= sisi; max += sisi }

  const n = label.length
  const lebar = W - PAD.l - PAD.r
  const x = (i: number) => PAD.l + (n === 1 ? lebar / 2 : (i * lebar) / (n - 1))
  const y = (v: number) => PAD.t + ((max - v) / (max - min)) * (H - PAD.t - PAD.b)
  const garis = [0, 0.25, 0.5, 0.75, 1].map((f) => min + (max - min) * f)

  // label sumbu X: lewati yang sama dengan sebelumnya & jaga jarak minimum antar label
  const tampilLabel: number[] = []
  let terakhirX = -Infinity
  label.forEach((l, i) => {
    if (i > 0 && l === label[i - 1]) return
    if (x(i) - terakhirX < 58) return
    tampilLabel.push(i)
    terakhirX = x(i)
  })

  function gerak(e: React.MouseEvent<SVGSVGElement>) {
    const r = e.currentTarget.getBoundingClientRect()
    const vx = ((e.clientX - r.left) / r.width) * W
    const i = Math.round(((vx - PAD.l) / lebar) * (n - 1))
    setHover(Math.max(0, Math.min(n - 1, i)))
  }

  const detail = labelDetail ?? label
  const titikHover = hover === null ? [] : seri
    .map((s) => ({ s, v: keAngka(s.data[hover]) }))
    .filter((p): p is { s: Seri; v: number } => p.v !== null)
  const kotakKiri = hover !== null && x(hover) > W * 0.6

  return (
    <div>
      <svg
        viewBox={`0 0 ${W} ${H}`} className="w-full" role="img"
        onMouseMove={gerak} onMouseLeave={() => setHover(null)}
      >
        {garis.map((g, k) => (
          <g key={k}>
            <line x1={PAD.l} x2={W - PAD.r} y1={y(g)} y2={y(g)} stroke="rgb(var(--c-slate-200))" strokeDasharray={k === 0 ? undefined : '3 3'} />
            <text x={PAD.l - 8} y={y(g) + 4} textAnchor="end" fontSize="11" fill="rgb(var(--c-slate-500))">{format(g)}</text>
          </g>
        ))}
        {tampilLabel.map((i) => (
          <text key={i} x={x(i)} y={H - 8} textAnchor="middle" fontSize="11" fill="rgb(var(--c-slate-500))">{label[i]}</text>
        ))}
        {seri.map((s) => {
          const titik = s.data.map((d, i) => ({ i, v: keAngka(d) })).filter((p): p is { i: number; v: number } => p.v !== null)
          const akhir = titik[titik.length - 1]
          return (
            <g key={s.nama}>
              <polyline fill="none" stroke={s.warna} strokeWidth="2" strokeLinejoin="round" points={titik.map((p) => `${x(p.i)},${y(p.v)}`).join(' ')} />
              {titik.length <= 40 && titik.map((p) => <circle key={p.i} cx={x(p.i)} cy={y(p.v)} r="2.5" fill={s.warna} />)}
              {akhir && (
                <>
                  <circle cx={x(akhir.i)} cy={y(akhir.v)} r="4" fill={s.warna} stroke="rgb(var(--c-white))" strokeWidth="1.5" />
                  <text x={x(akhir.i)} y={y(akhir.v) - 9} textAnchor="end" fontSize="11" fontWeight="600" fill={s.warna}>{format(akhir.v)}</text>
                </>
              )}
            </g>
          )
        })}
        {hover !== null && (
          <g pointerEvents="none">
            <line x1={x(hover)} x2={x(hover)} y1={PAD.t} y2={H - PAD.b} stroke="rgb(var(--c-slate-400))" strokeDasharray="3 3" />
            {titikHover.map((p) => <circle key={p.s.nama} cx={x(hover)} cy={y(p.v)} r="4" fill={p.s.warna} stroke="rgb(var(--c-white))" strokeWidth="1.5" />)}
            <g transform={`translate(${kotakKiri ? x(hover) - 150 : x(hover) + 10},${PAD.t})`}>
              <rect width="140" height={20 + titikHover.length * 15} rx="4" fill="rgb(var(--c-white))" stroke="rgb(var(--c-slate-300))" />
              <text x="8" y="14" fontSize="11" fontWeight="600" fill="rgb(var(--c-slate-700))">{detail[hover]}</text>
              {titikHover.map((p, k) => (
                <text key={p.s.nama} x="8" y={29 + k * 15} fontSize="11" fill={p.s.warna}>{`${p.s.nama.split(' (')[0]}: ${format(p.v)}`}</text>
              ))}
            </g>
          </g>
        )}
      </svg>
      <div className="flex flex-wrap gap-3 text-xs text-slate-600">
        {seri.map((s) => (
          <span key={s.nama} className="flex items-center gap-1">
            <span className="inline-block h-2 w-3 rounded-sm" style={{ background: s.warna }} /> {s.nama}
          </span>
        ))}
        <span className="ml-auto text-slate-400">Arahkan kursor ke grafik untuk melihat nilai per minggu</span>
      </div>
    </div>
  )
}
