import { useTimeline } from '@/hooks/useApi'
import { Badge, Muat } from '@/components/ui'
import { tanggal } from '@/lib/format'

/** KODE_PILIHAN -> 'Kode pilihan' (nilai dari API berupa kode huruf besar). */
const rapi = (t: string) => { const x = t.replace(/_/g, ' ').toLowerCase(); return x.charAt(0).toUpperCase() + x.slice(1) }

/** Garis waktu kejadian perusahaan dan pembaruannya. `batas` = tampilkan N terbaru saja (untuk ringkasan). */
export default function TimelineKejadian({ kode, batas, onSemua }: { kode: string; batas?: number; onSemua?: () => void }) {
  const q = useTimeline(kode)
  return (
    <Muat q={q} kosong="Belum ada kejadian. Tambahkan lewat Bisnis & aset → Timeline kejadian.">
      {(rows) => {
        const tampil = batas ? rows.slice(0, batas) : rows
        return (
          <>
            <ol className="space-y-3 border-l-2 border-slate-200 pl-4">
              {tampil.map((t) => (
                <li key={`${t.tipe}-${t.id}`} className="relative">
                  <span className="absolute -left-[1.4rem] top-1.5 h-2.5 w-2.5 rounded-full bg-sky-500" />
                  <div className="text-xs text-slate-500">{tanggal(t.tanggal)} · {rapi(t.tipe)}</div>
                  <div className="font-medium">{t.judul}</div>
                  {t.ringkasan && <p className="text-sm text-slate-600">{t.ringkasan}</p>}
                  <div className="mt-1 flex flex-wrap gap-1">
                    {t.kategori && <Badge>{rapi(t.kategori)}</Badge>}
                    {t.status && <Badge warna="kuning">{rapi(t.status)}</Badge>}
                    {t.arah_dampak && <Badge warna="biru">{rapi(t.arah_dampak)}</Badge>}
                    {t.terlambat && <Badge warna="merah">Estimasi terlewat ({tanggal(t.estimasi_selesai)})</Badge>}
                  </div>
                </li>
              ))}
            </ol>
            {batas && rows.length > batas && (
              <p className="mt-3 text-xs text-slate-500">
                Menampilkan {batas} dari {rows.length} entri.{' '}
                {onSemua && <button type="button" className="text-sky-700 hover:underline" onClick={onSemua}>Lihat semua →</button>}
              </p>
            )}
          </>
        )
      }}
    </Muat>
  )
}
