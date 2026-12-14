import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Download } from 'lucide-react'
import { kirim } from '@/lib/api'
import { Badge, Button, Card, ErrorBox } from '@/components/ui'
import type { TugasImporRespons } from '@/lib/types'

/** Unduh laporan keuangan Excel terbaru dari IDX ke folder '../file import/file lk excel', lalu perbarui database dari berkas itu. */
export default function UnduhIdx({ sibuk }: { sibuk: boolean }) {
  const qc = useQueryClient()
  const [kode, setKode] = useState('')
  const [tahun, setTahun] = useState('')
  const [periode, setPeriode] = useState('')
  const [kering, setKering] = useState(false)
  const [ulang, setUlang] = useState(false)
  const [tanpaImpor, setTanpaImpor] = useState(false)

  const mulai = useMutation({
    mutationFn: () => kirim<TugasImporRespons>('post', '/impor/unduh-idx/', {
      kode: kode.trim(), tahun: tahun.trim(), periode, kering: kering ? 1 : 0, ulang: ulang ? 1 : 0, tanpa_impor: tanpaImpor ? 1 : 0,
    }),
    onSuccess: (r) => qc.setQueryData(['impor-tugas'], r),
  })
  const semua = kode.trim() === ''
  const sedang = mulai.isPending || sibuk

  return (
    <Card judul="Unduh laporan keuangan terbaru dari IDX">
      <p className="mb-3 text-sm text-slate-600">
        Mengambil file Excel laporan keuangan langsung dari IDX. Periode dan tahun dikosongkan = <b>terbaru</b> (Q3 → Q2 → Q1 → tahunan, otomatis);
        pilih periode saja = tahun terbaru periode itu; isi tahun saja = periode terakhir yang ada di tahun itu; isi keduanya = satu laporan tertentu. Hasilnya disimpan di folder{' '}
        <code className="rounded bg-slate-100 px-1">../file import/file lk excel</code>, lalu memperbarui database dari file itu.
        File yang sudah ada di folder dilewati.
      </p>
      <div className="flex flex-wrap items-center gap-4 text-sm text-slate-600">
        <label className="flex items-center gap-1.5">Kode emiten
          <input value={kode} onChange={(e) => setKode(e.target.value.toUpperCase())} placeholder="mis. SWAT, CASS (kosong = semua)"
            className="w-64 rounded border border-slate-300 px-2 py-1 uppercase" />
        </label>
        <label className="flex items-center gap-1.5">Periode
          <select value={periode} onChange={(e) => setPeriode(e.target.value)} className="rounded border border-slate-300 px-2 py-1">
            <option value="">Terbaru (otomatis)</option>
            <option value="tw1">Q1 (Maret)</option>
            <option value="tw2">Q2 (Juni)</option>
            <option value="tw3">Q3 (September)</option>
            <option value="audit">Tahunan (Desember)</option>
          </select>
        </label>
        <label className="flex items-center gap-1.5">Tahun
          <input value={tahun} onChange={(e) => setTahun(e.target.value.replace(/\D/g, '').slice(0, 4))} inputMode="numeric" placeholder="otomatis"
            className="w-24 rounded border border-slate-300 px-2 py-1" />
        </label>
        <label className="flex items-center gap-1.5"><input type="checkbox" checked={kering} onChange={(e) => setKering(e.target.checked)} /> Simulasi (cek saja, tanpa simpan)</label>
        <label className="flex items-center gap-1.5"><input type="checkbox" checked={ulang} onChange={(e) => setUlang(e.target.checked)} /> Unduh ulang walau sudah ada</label>
        <label className="flex items-center gap-1.5"><input type="checkbox" checked={tanpaImpor} onChange={(e) => setTanpaImpor(e.target.checked)} /> Unduh saja, jangan impor</label>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <Button disabled={sedang} onClick={() => mulai.mutate()}>
          <Download className="h-4 w-4" /> {mulai.isPending ? 'Memulai…' : semua ? 'Unduh semua emiten aktif' : 'Unduh & impor'}
        </Button>
        {sibuk && <Badge warna="kuning">Masih ada proses berjalan — tunggu selesai</Badge>}
        {semua && !sibuk && <span className="text-xs text-amber-700">Tanpa kode = semua emiten aktif; bisa makan waktu lama karena ada jeda antar permintaan.</span>}
      </div>
      {mulai.error != null && <div className="mt-3"><ErrorBox error={mulai.error} /></div>}
      <p className="mt-3 text-xs text-slate-500">
        IDX dilindungi Cloudflare, jadi proses ini membuka jendela Chrome di komputer ini (cara yang sama dengan <code>sync_profiles</code>).
        Bila muncul captcha, selesaikan di jendela itu dalam 3 menit; jangan menutupnya sampai proses selesai. Bila IDX tetap menolak atau
        Chrome tidak bisa dibuka, unduh file Excel-nya sendiri dari situs IDX lalu pakai kotak &quot;Unggah berkas&quot; di bawah. Hasilnya tampil di &quot;Proses terakhir&quot;.
      </p>
    </Card>
  )
}
