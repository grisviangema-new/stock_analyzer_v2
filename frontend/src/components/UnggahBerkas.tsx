import { useMemo, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { FileUp, RefreshCw, UploadCloud, X } from 'lucide-react'
import { get, kirim } from '@/lib/api'
import { Badge, Button, Card, ErrorBox } from '@/components/ui'
import type { BerkasImporRespons, JenisBerkas, TugasImporRespons } from '@/lib/types'

const ukuran = (b: number) => (b >= 1048576 ? `${(b / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`)
const waktu = (t: number) => new Date(t * 1000).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' })

/** Unggah satu atau beberapa berkas langsung dari browser; berkas disimpan di folder '../file import' dan diimpor tanpa menjalankan skrip. */
export default function UnggahBerkas({ sibuk }: { sibuk: boolean }) {
  const qc = useQueryClient()
  const input = useRef<HTMLInputElement>(null)
  const [kunci, setKunci] = useState('laporan_pdf')
  const [files, setFiles] = useState<File[]>([])
  const [kode, setKode] = useState('')
  const [periode, setPeriode] = useState('Q3')
  const [kering, setKering] = useState(false)
  const [ulang, setUlang] = useState(false)
  const [seret, setSeret] = useState(false)
  const [pesan, setPesan] = useState('')

  const q = useQuery({ queryKey: ['impor-berkas'], queryFn: () => get<BerkasImporRespons>('/impor/berkas/') })
  const jenis: JenisBerkas | undefined = q.data?.jenis.find((j) => j.kunci === kunci) ?? q.data?.jenis[0]
  const ext = useMemo(() => jenis?.ekstensi ?? [], [jenis])

  const tambah = (baru: FileList | File[]) => {
    const ok: File[] = []
    const ditolak: string[] = []
    for (const f of Array.from(baru)) {
      if (ext.some((e) => f.name.toLowerCase().endsWith(e))) ok.push(f)
      else ditolak.push(f.name)
    }
    const q = ok.map((f) => /(?<![A-Za-z0-9])Q([1-4])(?![0-9])/i.exec(f.name)?.[1]).find(Boolean)
    if (jenis?.periode && q) setPeriode(`Q${q}`)
    setFiles((lama) => [...lama, ...ok.filter((f) => !lama.some((l) => l.name === f.name && l.size === f.size))].slice(0, 30))
    setPesan(ditolak.length ? `Dilewati (bukan ${ext.join('/')}): ${ditolak.join(', ')}` : '')
  }

  const sukses = (r: TugasImporRespons & { tersimpan?: string[] }) => {
    qc.setQueryData(['impor-tugas'], r)
    void qc.invalidateQueries({ queryKey: ['impor-berkas'] })
  }
  const unggah = useMutation({
    mutationFn: () => {
      const fd = new FormData()
      fd.append('jenis', kunci)
      files.forEach((f) => fd.append('file', f))
      if (kode.trim()) fd.append('kode', kode.trim())
      if (jenis?.periode) fd.append('periode', periode)
      if (kering) fd.append('kering', '1')
      if (ulang) fd.append('ulang', '1')
      return kirim<TugasImporRespons & { tersimpan: string[] }>('post', '/impor/unggah/', fd)
    },
    onSuccess: (r) => {
      sukses(r)
      setPesan(`${r.tersimpan.length} berkas tersimpan di folder impor dan sedang diproses. Lihat hasilnya di bawah.`)
      setFiles([])
    },
  })
  const impor = useMutation({
    mutationFn: (nama: string) =>
      kirim<TugasImporRespons>('post', '/impor/berkas/', { jenis: kunci, nama, kode: kode.trim() || undefined, periode, ulang: ulang ? 1 : 0, kering: kering ? 1 : 0 }),
    onSuccess: (r) => { sukses(r); setPesan('Impor ulang dimulai. Lihat hasilnya di bawah.') },
  })
  const galat = unggah.error ?? impor.error
  const sedang = unggah.isPending || impor.isPending || sibuk

  return (
    <Card judul="Unggah berkas (tanpa menjalankan skrip)">
      <p className="mb-3 text-sm text-slate-600">
        Pilih jenis berkas, seret atau pilih filenya, lalu tekan <b>Unggah &amp; impor</b>. Berkas disimpan di folder <code className="rounded bg-slate-100 px-1">../file import/…</code> yang sama
        dengan yang dibaca skrip, lalu hanya berkas itu yang diimpor. Boleh beberapa berkas sekaligus (maks. 30).
      </p>
      <div className="flex flex-wrap gap-1.5">
        {(q.data?.jenis ?? []).map((j) => (
          <button key={j.kunci} onClick={() => { setKunci(j.kunci); setFiles([]); setPesan('') }}
            className={`rounded-full border px-3 py-1 text-sm ${j.kunci === (jenis?.kunci ?? '') ? 'border-sky-600 bg-sky-600 font-medium text-white' : 'border-slate-300 bg-white text-slate-600 hover:bg-slate-50'}`}>
            {j.judul}
          </button>
        ))}
      </div>
      {q.isError && <div className="mt-3"><ErrorBox error={q.error} /></div>}
      {jenis && (
        <div className="mt-3 space-y-3">
          <p className="text-xs text-slate-500">{jenis.petunjuk}</p>
          <div
            onDragOver={(e) => { e.preventDefault(); setSeret(true) }} onDragLeave={() => setSeret(false)}
            onDrop={(e) => { e.preventDefault(); setSeret(false); tambah(e.dataTransfer.files) }}
            onClick={() => input.current?.click()}
            className={`flex cursor-pointer flex-col items-center justify-center gap-1 rounded-lg border-2 border-dashed px-4 py-6 text-center text-sm ${seret ? 'border-sky-500 bg-sky-50' : 'border-slate-300 bg-slate-50 hover:bg-slate-100'}`}>
            <UploadCloud className="h-6 w-6 text-slate-400" />
            <span className="text-slate-700">Seret berkas ke sini atau klik untuk memilih</span>
            <span className="text-xs text-slate-400">Format: {ext.join(', ')}</span>
            <input ref={input} type="file" multiple accept={ext.join(',')} className="hidden"
              onChange={(e) => { if (e.target.files) tambah(e.target.files); e.target.value = '' }} />
          </div>
          {files.length > 0 && (
            <ul className="divide-y divide-slate-100 rounded border border-slate-200 text-sm">
              {files.map((f) => (
                <li key={f.name + f.size} className="flex items-center justify-between gap-2 px-3 py-1.5">
                  <span className="min-w-0 flex-1 truncate"><FileUp className="mr-1.5 inline h-4 w-4 text-slate-400" />{f.name}</span>
                  <span className="text-xs text-slate-400">{ukuran(f.size)}</span>
                  <button aria-label={`Buang ${f.name}`} onClick={() => setFiles((l) => l.filter((x) => x !== f))} className="text-slate-400 hover:text-rose-600"><X className="h-4 w-4" /></button>
                </li>
              ))}
            </ul>
          )}
          <div className="flex flex-wrap items-center gap-4 text-sm text-slate-600">
            {jenis.kode && (
              <label className="flex items-center gap-1.5">Kode emiten{jenis.kode === 'opsional' ? ' (opsional)' : ''}
                <input value={kode} onChange={(e) => setKode(e.target.value.toUpperCase())} maxLength={6} placeholder="mis. BBCA" className="w-24 rounded border border-slate-300 px-2 py-1 uppercase" />
              </label>
            )}
            {jenis.periode && (
              <label className="flex items-center gap-1.5">Periode laporan
                <select value={periode} onChange={(e) => setPeriode(e.target.value)} className="rounded border border-slate-300 px-2 py-1">
                  {['Q1', 'Q2', 'Q3', 'Q4'].map((p) => <option key={p}>{p}</option>)}
                </select>
              </label>
            )}
            {jenis.ulang && <label className="flex items-center gap-1.5"><input type="checkbox" checked={ulang} onChange={(e) => setUlang(e.target.checked)} /> Impor ulang walau sudah pernah</label>}
            <label className="flex items-center gap-1.5"><input type="checkbox" checked={kering} onChange={(e) => setKering(e.target.checked)} /> Simulasi (jangan simpan ke database)</label>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Button disabled={files.length === 0 || sedang} onClick={() => unggah.mutate()}>
              <UploadCloud className="h-4 w-4" /> {unggah.isPending ? 'Mengunggah…' : `Unggah & impor${files.length ? ` (${files.length})` : ''}`}
            </Button>
            {sibuk && <Badge warna="kuning">Masih ada proses berjalan — tunggu selesai</Badge>}
            {pesan && <span className="text-xs text-slate-600">{pesan}</span>}
          </div>
          {galat != null && <ErrorBox error={galat} />}

          <div>
            <div className="mb-1 text-sm font-semibold text-slate-700">Berkas yang sudah ada di folder ({jenis.berkas.length})</div>
            {jenis.berkas.length === 0 ? <p className="text-xs text-slate-400">Belum ada berkas.</p> : (
              <ul className="max-h-64 divide-y divide-slate-100 overflow-auto rounded border border-slate-200 text-sm">
                {jenis.berkas.slice(0, 100).map((b) => (
                  <li key={b.nama} className="flex items-center gap-3 px-3 py-1.5">
                    <span className="min-w-0 flex-1 truncate" title={b.nama}>{b.nama}</span>
                    <span className="hidden text-xs text-slate-400 sm:inline">{waktu(b.diubah)}</span>
                    <span className="w-16 text-right text-xs text-slate-400">{ukuran(b.ukuran)}</span>
                    <Button varian="abu" className="!px-2 !py-0.5 text-xs" disabled={sedang} onClick={() => impor.mutate(b.nama)}><RefreshCw className="h-3.5 w-3.5" /> Impor</Button>
                  </li>
                ))}
              </ul>
            )}
            {jenis.berkas.length > 100 && <p className="mt-1 text-xs text-slate-400">Menampilkan 100 berkas terbaru.</p>}
          </div>
        </div>
      )}
    </Card>
  )
}
