const KOTAK = [
  { k: 'swot_kekuatan', label: 'Strengths', warna: 'border-emerald-200 bg-emerald-50/50', teks: 'text-emerald-700' },
  { k: 'swot_kelemahan', label: 'Weaknesses', warna: 'border-amber-200 bg-amber-50/50', teks: 'text-amber-700' },
  { k: 'swot_peluang', label: 'Opportunities', warna: 'border-sky-200 bg-sky-50/50', teks: 'text-sky-700' },
  { k: 'swot_ancaman', label: 'Threats', warna: 'border-rose-200 bg-rose-50/50', teks: 'text-rose-700' },
] as const

export const adaSwot = (profil: Record<string, unknown>) => KOTAK.some((x) => profil[x.k])

/** Empat kotak SWOT (baca saja). Diisi di Bisnis & aset → Catatan bisnis. */
export default function SwotKartu({ profil }: { profil: Record<string, unknown> }) {
  return (
    <div className="grid gap-3 md:grid-cols-2">
      {KOTAK.map((x) => (
        <div key={x.k} className={`rounded-lg border p-3 ${x.warna}`}>
          <div className={`mb-1 text-xs font-semibold uppercase tracking-wide ${x.teks}`}>{x.label}</div>
          <p className="whitespace-pre-line text-sm leading-relaxed text-slate-800">{String(profil[x.k] || '—')}</p>
        </div>
      ))}
    </div>
  )
}
