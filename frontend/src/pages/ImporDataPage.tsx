import { useEffect, useRef, useState } from 'react'
import { Play, PlayCircle } from 'lucide-react'
import { useTugasImpor } from '@/hooks/useApi'
import { Badge, Button, Card, ErrorBox, Judul, Muat, Petunjuk } from '@/components/ui'
import { HscBagian } from '@/pages/HscPage'
import UnggahBerkas from '@/components/UnggahBerkas'
import UnduhIdx from '@/components/UnduhIdx'
import type { TugasJob, TugasImporRespons } from '@/lib/types'

const WARNA_LANGKAH = { menunggu: 'abu', berjalan: 'biru', ok: 'hijau', gagal: 'merah' } as const
const TEKS_LANGKAH = { menunggu: 'Menunggu', berjalan: 'Berjalan…', ok: 'Selesai', gagal: 'Gagal' } as const

function Hasil({ job }: { job: TugasJob }) {
  const log = useRef<HTMLPreElement>(null)
  useEffect(() => { if (log.current) log.current.scrollTop = log.current.scrollHeight }, [job.log])
  const judul = job.status === 'berjalan' ? 'Sedang berjalan…'
    : job.status === 'selesai' ? 'Selesai' : 'Selesai, ada langkah yang gagal'
  return (
    <Card judul={`Proses terakhir — ${judul}${job.kering ? ' (simulasi)' : ''}`}>
      <div className="mb-3 flex flex-wrap gap-2">
        {job.langkah.map((l) => (
          <Badge key={l.kunci} warna={WARNA_LANGKAH[l.status]}>
            {l.judul}: {TEKS_LANGKAH[l.status]}{l.detik != null ? ` (${l.detik} dtk)` : ''}
          </Badge>
        ))}
      </div>
      <pre ref={log} className="max-h-80 overflow-auto rounded bg-slate-900 p-3 text-xs leading-relaxed text-slate-100 dark:bg-slate-50 dark:text-slate-800 whitespace-pre-wrap">
        {job.log || 'Menunggu keluaran…'}
      </pre>
      <p className="mt-2 text-xs text-slate-500">Mulai {job.mulai}{job.selesai ? `, selesai ${job.selesai}` : ''}. Setelah selesai, buka ulang halaman terkait atau tekan Ctrl+Shift+R bila angka belum berubah.</p>
    </Card>
  )
}

function Proses({ d, mulai, memulai, galat }: {
  d: TugasImporRespons; mulai: (v: { tugas: string[]; kering: boolean; minggu: number; riwayat_tahun: number }) => void
  memulai: boolean; galat: unknown
}) {
  const [kering, setKering] = useState(false)
  const [minggu, setMinggu] = useState(8)
  const [riwayat, setRiwayat] = useState(5)
  const sibuk = memulai || d.job?.status === 'berjalan'
  const nama = (k: string) => d.katalog.find((x) => x.kunci === k)?.judul ?? k
  const jalan = (tugas: string[]) => mulai({ tugas, kering, minggu, riwayat_tahun: riwayat })
  return (
    <>
      <Card judul="Jalankan proses (setara mulai.bat)">
        <div className="mb-4 flex flex-wrap items-center gap-4 text-sm text-slate-600">
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={kering} onChange={(e) => setKering(e.target.checked)} /> Simulasi (jangan simpan)
          </label>
          <label className="flex items-center gap-1.5">Makro, minggu ke belakang
            <input type="number" min={1} max={520} value={minggu} onChange={(e) => setMinggu(Number(e.target.value) || 8)}
              className="w-20 rounded border border-slate-300 px-2 py-1" />
          </label>
          <label className="flex items-center gap-1.5">Riwayat harga, tahun
            <input type="number" min={1} max={30} value={riwayat} onChange={(e) => setRiwayat(Number(e.target.value) || 5)}
              className="w-16 rounded border border-slate-300 px-2 py-1" />
          </label>
        </div>
        <div className="mb-4 rounded-md border border-sky-200 bg-sky-50 p-3">
          <Button disabled={sibuk} onClick={() => jalan(['semua'])}>
            <PlayCircle className="h-4 w-4" /> Jalankan semua
          </Button>
          <span className="ml-3 text-sm text-slate-600">Berurutan: {d.urutan_semua.map(nama).join(' → ')}. Isi 260 minggu untuk riwayat makro ±5 tahun.</span>
        </div>
        <ul className="divide-y divide-slate-100">
          {d.katalog.map((t) => (
            <li key={t.kunci} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
              <div className="min-w-0 flex-1">
                <div className="text-sm font-semibold text-slate-800">{t.judul}</div>
                <div className="text-xs text-slate-500">{t.keterangan}</div>
              </div>
              <Button varian="abu" disabled={sibuk} onClick={() => jalan([t.kunci])}><Play className="h-4 w-4" /> Jalankan</Button>
            </li>
          ))}
        </ul>
        {galat != null && <div className="mt-3"><ErrorBox error={galat} /></div>}
        <p className="mt-3 text-xs text-slate-500">
          Hanya satu proses berjalan pada satu waktu. Proses terus berjalan di server walau halaman ditutup. Profil emiten
          (<code>sync_profiles</code>) tidak ada di sini karena membuka Chrome untuk captcha; jalankan dari terminal.
        </p>
      </Card>
    </>
  )
}

export default function ImporDataPage() {
  const { q, mulai } = useTugasImpor()
  return (
    <div className="space-y-4">
      <Judul>Impor Data</Judul>
      <Petunjuk>
        Semua proses yang biasanya dijalankan oleh mulai.bat bisa dijalankan dari sini: update data makro, import laporan IDX,
        import HSC, sinkron harga, dan lainnya. Berkas bisa diunggah langsung dari kotak &quot;Unggah berkas&quot; di bawah, atau diletakkan di sub-folder <code>../file import/…</code> lebih dulu. Gunakan
        &quot;Simulasi&quot; untuk melihat hasilnya tanpa menyimpan.
      </Petunjuk>
      <Muat q={q}>
        {(d) => (
          <>
            <UnduhIdx sibuk={d.job?.status === 'berjalan'} />
            <UnggahBerkas sibuk={d.job?.status === 'berjalan'} />
            {d.job && <Hasil job={d.job} />}
            <Proses d={d} mulai={(v) => mulai.mutate(v)} memulai={mulai.isPending} galat={mulai.error} />
          </>
        )}
      </Muat>
      <HscBagian />
    </div>
  )
}
