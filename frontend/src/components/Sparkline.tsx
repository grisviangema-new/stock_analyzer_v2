/** Mini-grafik garis tanpa sumbu, untuk kartu indikator: ada titik akhir dan garis acuan nilai awal. */
export default function Sparkline({ nilai, naik }: { nilai: number[]; naik?: boolean | null }) {
  if (nilai.length < 2) return <div className="flex h-10 items-center text-xs text-slate-400">Riwayat belum cukup untuk grafik</div>
  const min = Math.min(...nilai)
  const max = Math.max(...nilai)
  const rentang = max - min || 1
  const W = 120
  const H = 36
  const y = (v: number) => H - 4 - ((v - min) / rentang) * (H - 8)
  const x = (i: number) => 3 + (i / (nilai.length - 1)) * (W - 8)
  const warna = naik === true ? '#059669' : naik === false ? '#e11d48' : '#0284c7'
  const titik = nilai.map((v, i) => `${x(i)},${y(v)}`).join(' ')
  const area = `${x(0)},${H} ${titik} ${x(nilai.length - 1)},${H}`
  return (
    <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="h-10 w-full" aria-hidden>
      <line x1="0" x2={W} y1={y(nilai[0])} y2={y(nilai[0])} stroke="rgb(var(--c-slate-300))" strokeDasharray="2 2" strokeWidth="1" vectorEffect="non-scaling-stroke" />
      <polygon points={area} fill={warna} opacity="0.08" />
      <polyline points={titik} fill="none" stroke={warna} strokeWidth="1.8" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
      <circle cx={x(nilai.length - 1)} cy={y(nilai[nilai.length - 1])} r="2.6" fill={warna} />
    </svg>
  )
}
