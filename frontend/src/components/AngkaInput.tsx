import { angka } from '@/lib/format'
import { angkaPolos, angkaTeksId, hitung } from '@/lib/hitung'

const INPUT = 'w-full rounded-md border border-slate-300 px-2 py-1.5 text-right text-sm tabular-nums focus:border-sky-500 focus:outline-none'

/** Isian angka yang menerima rumus (mis. 1200+350*2). Hasil tampil langsung dan dibakukan saat keluar dari kotak. */
export default function AngkaInput({ value, onChange, bulat }: {
  value: string; onChange: (v: string) => void; bulat?: boolean
}) {
  const teks = value.trim()
  const h = teks === '' ? null : hitung(teks)
  const rumus = teks !== '' && !angkaPolos(teks)
  const salahBulat = h?.ok === true && bulat === true && !Number.isInteger(h.nilai)
  return (
    <div>
      <input
        type="text"
        inputMode="decimal"
        autoComplete="off"
        className={`${INPUT} ${h && (!h.ok || salahBulat) ? 'border-rose-400' : ''}`}
        value={value}
        placeholder="angka atau rumus, mis. 1.200+350"
        onChange={(e) => onChange(e.target.value)}
        onBlur={() => { if (h?.ok && rumus && !salahBulat) onChange(angkaTeksId(h.nilai)) }}
      />
      {rumus && h?.ok === true && !salahBulat && (
        <span className="mt-0.5 block text-right text-xs text-emerald-700">= {angka(h.nilai, 4)}</span>
      )}
      {h && !h.ok && <span className="mt-0.5 block text-right text-xs text-rose-600">{h.pesan}</span>}
      {salahBulat && <span className="mt-0.5 block text-right text-xs text-rose-600">Isian ini harus bilangan bulat</span>}
    </div>
  )
}
