import { useEffect, useState } from 'react'
import { useRingkasan, useSimpan, useSkema } from '@/hooks/useApi'
import { Button, Card, ErrorBox, Muat } from '@/components/ui'

const BIDANG: { kunci: 'ringkasan_bisnis'; label: string; petunjuk: string }[] = [
  { kunci: 'ringkasan_bisnis', label: 'Ringkasan bisnis', petunjuk: 'Apa yang dijual, ke siapa, bagaimana menghasilkan uang, sumber pendapatan utama…' },
]

const SWOT: { kunci: string; label: string; warna: string }[] = [
  { kunci: 'swot_kekuatan', label: 'Strengths (kekuatan internal)', warna: 'border-emerald-200 bg-emerald-50/40' },
  { kunci: 'swot_kelemahan', label: 'Weaknesses (kelemahan internal)', warna: 'border-amber-200 bg-amber-50/40' },
  { kunci: 'swot_peluang', label: 'Opportunities (peluang eksternal)', warna: 'border-sky-200 bg-sky-50/40' },
  { kunci: 'swot_ancaman', label: 'Threats (ancaman eksternal)', warna: 'border-rose-200 bg-rose-50/40' },
]
const SEMUA = ['jenis_saham', 'jenis_saham_alasan', 'ringkasan_bisnis', ...SWOT.map((x) => x.kunci)] as const

function Penyunting({ kode, awal }: { kode: string; awal: Record<string, string> }) {
  const { simpan } = useSimpan('emiten')
  const skema = useSkema('emiten')
  const pilihan = skema.data?.jenis_saham?.choices ?? []
  const [v, setV] = useState(awal)
  useEffect(() => setV(awal), [awal.ringkasan_bisnis, awal.swot_kekuatan, awal.swot_kelemahan, awal.swot_peluang, awal.swot_ancaman, awal.jenis_saham, awal.jenis_saham_alasan]) // eslint-disable-line react-hooks/exhaustive-deps
  const berubah = SEMUA.some((k) => (v[k] ?? '') !== (awal[k] ?? ''))
  return (
    <Card judul="Catatan bisnis & jenis saham">
      <div className="mb-3 grid gap-3 md:grid-cols-[260px_1fr]">
        <label className="block text-sm"><span className="font-medium text-slate-700">Jenis saham (Peter Lynch)</span>
          <select value={v.jenis_saham ?? ''} onChange={(e) => setV({ ...v, jenis_saham: e.target.value })}
            className="mt-0.5 w-full rounded border border-slate-300 px-2 py-1.5 text-sm">
            <option value="">— belum ditentukan —</option>
            {pilihan.filter((c) => String(c.value) !== '').map((c) => <option key={String(c.value)} value={String(c.value)}>{c.display_name}</option>)}
          </select>
        </label>
        <label className="block text-sm"><span className="font-medium text-slate-700">Alasan jenis saham</span>
          <textarea value={v.jenis_saham_alasan ?? ''} onChange={(e) => setV({ ...v, jenis_saham_alasan: e.target.value })} rows={2}
            placeholder="Mengapa saham ini masuk jenis tersebut?" className="mt-0.5 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" />
        </label>
      </div>
      <div className="grid gap-3">
        {BIDANG.map((b) => (
          <label key={b.kunci} className="block text-sm">
            <span className="font-medium text-slate-700">{b.label}</span>
            <textarea value={v[b.kunci] ?? ''} onChange={(e) => setV({ ...v, [b.kunci]: e.target.value })} rows={5}
              placeholder={b.petunjuk} className="mt-0.5 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" />
          </label>
        ))}
      </div>
      <div className="mt-4 text-sm font-medium text-slate-700">Analisis SWOT <span className="text-xs font-normal text-slate-400">(keunggulan kompetitif/moat → Strengths; risiko utama → Threats/Weaknesses)</span></div>
      <div className="mt-1 grid gap-3 md:grid-cols-2">
        {SWOT.map((x) => (
          <label key={x.kunci} className={`block rounded-lg border p-2 text-sm ${x.warna}`}>
            <span className="text-xs font-semibold text-slate-600">{x.label}</span>
            <textarea value={v[x.kunci] ?? ''} onChange={(e) => setV({ ...v, [x.kunci]: e.target.value })} rows={4}
              className="mt-0.5 w-full rounded border border-slate-300 bg-white px-2 py-1.5 text-sm" />
          </label>
        ))}
      </div>
      <div className="mt-2 flex items-center gap-3">
        <Button disabled={!berubah || simpan.isPending}
          onClick={() => simpan.mutate({ id: kode, data: Object.fromEntries(SEMUA.map((k) => [k, v[k] ?? ''])) })}>
          {simpan.isPending ? 'Menyimpan…' : 'Simpan'}
        </Button>
        {simpan.isSuccess && !berubah && <span className="text-xs text-emerald-700">Tersimpan.</span>}
      </div>
      {simpan.error && <div className="mt-2"><ErrorBox error={simpan.error} /></div>}
    </Card>
  )
}

/** Catatan bisnis yang Anda tulis sendiri: jenis saham, ringkasan bisnis, dan SWOT. Identitas usaha, KPI, dan kejadian aktif ada di tab Ringkasan. */
export default function BisnisOverview({ kode }: { kode: string }) {
  const q = useRingkasan(kode)
  return (
    <Muat q={q}>
      {(d) => {
        const awal = Object.fromEntries(SEMUA.map((k) => [k, String(d.profil[k] ?? '')]))
        return <Penyunting kode={kode} awal={awal} />
      }}
    </Muat>
  )
}
