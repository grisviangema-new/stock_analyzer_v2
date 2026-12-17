import { useMemo, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Download, ExternalLink, FileText, Pencil, RefreshCw, Search, Trash2, UploadCloud, X } from 'lucide-react'
import { get, getList, kirim, unggah, ApiError, type Params } from '@/lib/api'
import { tanggal, unikUrut } from '@/lib/format'
import type { DokumenRiset } from '@/lib/types'
import { Badge, Button, Card, Empty, ErrorBox, Spinner } from './ui'
import { useOpsiSektor } from './FormMakroSektor'

const SARING = 'rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-sky-500 focus:outline-none'
const INPUT = 'w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-sky-500 focus:outline-none'
const EKSTENSI = '.pdf,.xlsx,.xlsm,.xls,.csv,.docx,.doc,.pptx,.ppt,.txt,.md,.png,.jpg,.jpeg,.webp'
const KATEGORI: [string, string][] = [
  ['riset_sekuritas', 'Riset sekuritas / analis'],
  ['public_expose', 'Public expose / presentasi'],
  ['paparan_manajemen', 'Paparan / wawancara manajemen'],
  ['berita', 'Berita / artikel'],
  ['regulasi', 'Regulasi / kebijakan'],
  ['data_industri', 'Data industri / asosiasi'],
  ['model_sendiri', 'Model / perhitungan sendiri'],
  ['catatan_analisis', 'Catatan analisis'],
  ['lainnya', 'Lainnya'],
]
const ukuran = (b: number) => (b >= 1048576 ? `${(b / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`)
const urlBerkas = (id: number, unduh = false) => `/api/dokumen-riset/${id}/berkas/${unduh ? '?unduh=1' : ''}`

type Cakupan = DokumenRiset['cakupan']

/** Formulir tambah / ubah. Mode emiten: cakupan tetap emiten. Mode makro: pilih makro atau sektor. */
function FormDokumen({ awal, emitenId, modeEmiten, onSelesai }: {
  awal?: DokumenRiset; emitenId?: number; modeEmiten: boolean; onSelesai: () => void
}) {
  const qc = useQueryClient()
  const input = useRef<HTMLInputElement>(null)
  const { opsi, memuat } = useOpsiSektor()
  const sektorOpsi = useMemo(() => unikUrut(opsi.map((k) => k.sektor)), [opsi])
  const [berkas, setBerkas] = useState<File | null>(null)
  const [seret, setSeret] = useState(false)
  const [kemajuan, setKemajuan] = useState<number | null>(null)
  const [f, setF] = useState({
    judul: awal?.judul ?? '', kategori: awal?.kategori ?? 'riset_sekuritas', sumber: awal?.sumber ?? '',
    tanggal_dokumen: awal?.tanggal_dokumen ?? '', catatan: awal?.catatan ?? '', tag: awal?.tag ?? '',
    cakupan: (awal?.cakupan ?? (modeEmiten ? 'emiten' : 'makro')) as Cakupan, sektor: awal?.sektor ?? '',
  })
  const ubah = (k: keyof typeof f, v: string) => setF((x) => ({ ...x, [k]: v }))

  const pilihBerkas = (file: File | undefined) => {
    if (!file) return
    setBerkas(file)
    if (!f.judul.trim()) ubah('judul', file.name.replace(/\.[^.]+$/, '').replace(/[_]+/g, ' '))
  }

  const simpan = useMutation({
    mutationFn: () => {
      const fd = new FormData()
      for (const [k, v] of Object.entries(f)) fd.append(k, v)
      if (f.cakupan === 'emiten' && emitenId) fd.append('emiten', String(emitenId))
      if (berkas) fd.append('berkas', berkas)
      setKemajuan(berkas ? 0 : null)
      return awal ? unggah<DokumenRiset>('patch', `/dokumen-riset/${awal.id}/`, fd, setKemajuan)
        : unggah<DokumenRiset>('post', '/dokumen-riset/', fd, setKemajuan)
    },
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ['dokumen-riset'] }); onSelesai() },
    onSettled: () => setKemajuan(null),
  })
  const galat = simpan.error instanceof ApiError ? simpan.error.fields : {}
  const pesanGalat = (k: string) => galat[k]?.length ? <p className="mt-0.5 text-xs text-rose-600">{galat[k].join(' ')}</p> : null

  return (
    <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); simpan.mutate() }}>
      <div
        onDragOver={(e) => { e.preventDefault(); setSeret(true) }} onDragLeave={() => setSeret(false)}
        onDrop={(e) => { e.preventDefault(); setSeret(false); pilihBerkas(e.dataTransfer.files[0]) }}
        onClick={() => input.current?.click()}
        className={`cursor-pointer rounded-lg border-2 border-dashed p-4 text-center text-sm ${seret ? 'border-sky-500 bg-sky-50' : 'border-slate-300 hover:bg-slate-50'}`}>
        <UploadCloud className="mx-auto mb-1 h-6 w-6 text-slate-400" />
        {berkas ? <span><b>{berkas.name}</b> ({ukuran(berkas.size)})</span>
          : awal?.ada_berkas ? <span>Berkas sekarang: <b>{awal.nama_berkas}</b>. Klik atau seret berkas lain untuk mengganti.</span>
            : <span>Klik atau seret berkas ke sini (PDF, Excel, Word, PowerPoint, gambar, CSV/TXT). Boleh juga tanpa berkas, cukup catatan.</span>}
        <input ref={input} type="file" accept={EKSTENSI} className="hidden" onChange={(e) => { pilihBerkas(e.target.files?.[0]); e.target.value = '' }} />
      </div>
      {pesanGalat('berkas')}

      <div className="grid gap-3 md:grid-cols-2">
        <label className="block text-sm md:col-span-2">
          <span className="mb-1 block font-medium text-slate-700">Judul <span className="text-rose-600">*</span></span>
          <input className={INPUT} value={f.judul} onChange={(e) => ubah('judul', e.target.value)} required maxLength={300} />
          {pesanGalat('judul')}
        </label>
        {!modeEmiten && (
          <>
            <label className="block text-sm">
              <span className="mb-1 block font-medium text-slate-700">Untuk</span>
              <select className={INPUT} value={f.cakupan} onChange={(e) => ubah('cakupan', e.target.value)}>
                <option value="makro">Makro / umum</option>
                <option value="sektor">Sektor tertentu</option>
              </select>
            </label>
            <label className="block text-sm">
              <span className="mb-1 block font-medium text-slate-700">Sektor{f.cakupan === 'sektor' && <span className="text-rose-600"> *</span>}</span>
              <select className={INPUT} value={f.sektor} onChange={(e) => ubah('sektor', e.target.value)} disabled={f.cakupan !== 'sektor'}>
                <option value="">{memuat ? 'Memuat sektor…' : '- pilih sektor -'}</option>
                {[...new Set([...sektorOpsi, ...(f.sektor ? [f.sektor] : [])])].map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
              {pesanGalat('sektor')}
            </label>
          </>
        )}
        <label className="block text-sm">
          <span className="mb-1 block font-medium text-slate-700">Kategori</span>
          <select className={INPUT} value={f.kategori} onChange={(e) => ubah('kategori', e.target.value)}>
            {KATEGORI.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </label>
        <label className="block text-sm">
          <span className="mb-1 block font-medium text-slate-700">Tanggal dokumen</span>
          <input type="date" className={INPUT} value={f.tanggal_dokumen ?? ''} onChange={(e) => ubah('tanggal_dokumen', e.target.value)} />
        </label>
        <label className="block text-sm">
          <span className="mb-1 block font-medium text-slate-700">Sumber / penerbit</span>
          <input className={INPUT} value={f.sumber} onChange={(e) => ubah('sumber', e.target.value)} placeholder="mis. Mandiri Sekuritas, Kontan" maxLength={200} />
        </label>
        <label className="block text-sm">
          <span className="mb-1 block font-medium text-slate-700">Tag</span>
          <input className={INPUT} value={f.tag} onChange={(e) => ubah('tag', e.target.value)} placeholder="dipisah koma, mis. capex, dividen" maxLength={300} />
        </label>
        <label className="block text-sm md:col-span-2">
          <span className="mb-1 block font-medium text-slate-700">Catatan / kesimpulan analisis Anda</span>
          <textarea className={`${INPUT} min-h-[7rem]`} value={f.catatan} onChange={(e) => ubah('catatan', e.target.value)}
            placeholder="Poin penting dari dokumen, asumsi yang Anda pakai, dampak ke valuasi, hal yang perlu dipantau…" />
        </label>
      </div>
      {galat.non_field_errors && <p className="text-sm text-rose-600">{galat.non_field_errors.join(' ')}</p>}
      {galat.emiten && <p className="text-sm text-rose-600">{galat.emiten.join(' ')}</p>}
      {simpan.isError && !Object.keys(galat).length && <ErrorBox error={simpan.error} />}
      <div className="flex items-center gap-2">
        <Button type="submit" disabled={simpan.isPending || !f.judul.trim()}>
          {simpan.isPending ? (kemajuan !== null && kemajuan < 100 ? `Mengunggah ${kemajuan}%…` : 'Menyimpan…') : awal ? 'Simpan perubahan' : 'Simpan dokumen'}
        </Button>
        <Button type="button" varian="abu" onClick={onSelesai}>Batal</Button>
      </div>
    </form>
  )
}

function IsiDokumen({ d }: { d: DokumenRiset }) {
  const [lihatTeks, setLihatTeks] = useState(false)
  const qc = useQueryClient()
  const detail = useQuery({
    queryKey: ['dokumen-riset', 'detail', d.id, d.updated_at],
    queryFn: () => get<DokumenRiset & { teks: string }>(`/dokumen-riset/${d.id}/`),
    enabled: lihatTeks,
  })
  const bacaUlang = useMutation({
    mutationFn: () => kirim('post', `/dokumen-riset/${d.id}/baca-ulang/`),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['dokumen-riset'] }),
  })
  return (
    <div className="space-y-3 border-t border-slate-100 bg-slate-50/60 p-3 text-sm">
      {d.catatan ? <p className="whitespace-pre-wrap text-slate-800">{d.catatan}</p> : <p className="text-slate-400">Belum ada catatan.</p>}
      {d.ada_berkas && (
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
            <span>Teks berkas: {d.status_teks_display}{d.keterangan_teks ? ` (${d.keterangan_teks})` : ''}</span>
            {d.panjang_teks > 0 && (
              <button className="text-sky-700 hover:underline" onClick={() => setLihatTeks((x) => !x)}>
                {lihatTeks ? 'sembunyikan teks' : `lihat teks (${d.panjang_teks.toLocaleString('id-ID')} karakter)`}
              </button>
            )}
            {d.status_teks !== 'menunggu' && (
              <button className="inline-flex items-center gap-1 text-sky-700 hover:underline" onClick={() => bacaUlang.mutate()} disabled={bacaUlang.isPending}>
                <RefreshCw className="h-3 w-3" /> baca ulang
              </button>
            )}
          </div>
          {lihatTeks && (detail.isPending ? <Spinner />
            : <pre className="max-h-[28rem] overflow-auto whitespace-pre-wrap rounded bg-white p-3 font-mono text-[11px] leading-snug text-slate-800">{detail.data?.teks}</pre>)}
        </div>
      )}
    </div>
  )
}

/** Dokumen riset yang diunggah sendiri. `kode`+`emitenId` = mode emiten; tanpa itu = dokumen makro & sektor. */
export default function DokumenRisetPanel({ kode, emitenId }: { kode?: string; emitenId?: number }) {
  const modeEmiten = Boolean(kode)
  const qc = useQueryClient()
  const [form, setForm] = useState<'baru' | DokumenRiset | null>(null)
  const [buka, setBuka] = useState<number | null>(null)
  const [kata, setKata] = useState('')
  const [cari, setCari] = useState('')
  const [semua, setSemua] = useState(false)
  const [kategori, setKategori] = useState('')
  const [saring, setSaring] = useState('')   // mode makro: '' semua | 'makro' | nama sektor

  const params: Params = useMemo(() => {
    const p: Params = { search: cari, kategori }
    if (semua && cari) return p
    if (modeEmiten) p.emiten_kode = kode
    else if (saring === 'makro') p.cakupan = 'makro'
    else if (saring) { p.cakupan = 'sektor'; p.sektor = saring }
    else p.tanpa_emiten = true
    return p
  }, [cari, kategori, semua, modeEmiten, kode, saring])

  const q = useQuery({
    queryKey: ['dokumen-riset', params],
    queryFn: () => getList<DokumenRiset>('/dokumen-riset/', params),
    refetchInterval: (query) => (query.state.data?.some((d) => d.status_teks === 'menunggu') ? 3000 : false),
  })
  const sektorAda = useQuery({
    queryKey: ['dokumen-riset', 'sektor'],
    queryFn: () => getList<DokumenRiset>('/dokumen-riset/', { cakupan: 'sektor' }),
    enabled: !modeEmiten,
  })
  const daftarSektor = unikUrut((sektorAda.data ?? []).map((d) => d.sektor))

  const hapus = useMutation({
    mutationFn: (id: number) => kirim('delete', `/dokumen-riset/${id}/`),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['dokumen-riset'] }),
  })

  const data = q.data ?? []
  return (
    <div className="space-y-4">
      <Card judul={modeEmiten ? `Dokumen saya untuk ${kode}` : 'Dokumen riset makro & sektor'}
        aksi={!form && <Button onClick={() => setForm('baru')}><UploadCloud className="h-4 w-4" /> Unggah dokumen</Button>}>
        {form ? (
          <FormDokumen key={form === 'baru' ? 'baru' : form.id} awal={form === 'baru' ? undefined : form} emitenId={emitenId}
            modeEmiten={modeEmiten} onSelesai={() => setForm(null)} />
        ) : (
          <p className="text-sm text-slate-600">
            Simpan bahan analisis yang tidak bisa diimpor otomatis: riset sekuritas, materi public expose, model Excel sendiri, artikel, regulasi,
            beserta kesimpulan Anda. Isi berkas dibaca otomatis (PDF pindaian dan gambar lewat OCR) sehingga bisa dicari.
            Berkas disimpan di folder <code>dokumen riset</code> di sebelah folder <code>file import</code>.
          </p>
        )}
      </Card>

      <Card>
        <form className="mb-3 flex flex-wrap items-center gap-2" onSubmit={(e) => { e.preventDefault(); setCari(kata.trim()) }}>
          <div className="relative min-w-[14rem] flex-1">
            <Search className="pointer-events-none absolute left-2 top-2 h-4 w-4 text-slate-400" />
            <input className={`${INPUT} pl-8`} value={kata} onChange={(e) => setKata(e.target.value)} placeholder="Cari judul, catatan, atau isi berkas…" />
          </div>
          <Button type="submit" varian="abu">Cari</Button>
          {cari && <Button type="button" varian="abu" onClick={() => { setKata(''); setCari('') }}><X className="h-4 w-4" /> Hapus</Button>}
          <select className={SARING} value={kategori} onChange={(e) => setKategori(e.target.value)}>
            <option value="">Semua kategori</option>
            {KATEGORI.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
          {!modeEmiten && (
            <select className={SARING} value={saring} onChange={(e) => setSaring(e.target.value)}>
              <option value="">Makro & semua sektor</option>
              <option value="makro">Makro / umum saja</option>
              {daftarSektor.map((s) => <option key={s} value={s}>Sektor: {s}</option>)}
            </select>
          )}
          <label className="flex items-center gap-1.5 text-xs text-slate-600">
            <input type="checkbox" checked={semua} onChange={(e) => setSemua(e.target.checked)} />
            cari di semua dokumen (semua emiten, sektor, makro)
          </label>
        </form>

        {q.isPending ? <Spinner /> : q.isError ? <ErrorBox error={q.error} /> : data.length === 0 ? (
          <Empty teks={cari ? 'Tidak ada dokumen yang cocok.' : 'Belum ada dokumen. Klik "Unggah dokumen" untuk menambah.'} />
        ) : (
          <ul className="divide-y divide-slate-100 rounded-md border border-slate-200">
            {data.map((d) => (
              <li key={d.id}>
                <div className="flex flex-wrap items-start gap-3 p-3">
                  <FileText className="mt-0.5 h-5 w-5 shrink-0 text-slate-400" />
                  <button className="min-w-0 flex-1 text-left" onClick={() => setBuka(buka === d.id ? null : d.id)}>
                    <div className="font-medium text-slate-800">{d.judul}</div>
                    <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
                      {d.emiten_kode && (!modeEmiten || d.emiten_kode !== kode) && <Badge warna="biru">{d.emiten_kode}</Badge>}
                      {d.cakupan === 'sektor' && <Badge warna="kuning">Sektor: {d.sektor}</Badge>}
                      {d.cakupan === 'makro' && <Badge>Makro</Badge>}
                      <Badge>{d.kategori_display}</Badge>
                      {d.tanggal_dokumen && <span>{tanggal(d.tanggal_dokumen)}</span>}
                      {d.sumber && <span>· {d.sumber}</span>}
                      {d.ada_berkas && <span>· {d.nama_berkas} ({ukuran(d.ukuran)})</span>}
                      {d.status_teks === 'menunggu' && <span className="text-amber-700">· sedang membaca teks…</span>}
                      {d.tag && d.tag.split(',').map((t) => t.trim()).filter(Boolean).map((t) => <span key={t} className="rounded bg-slate-100 px-1">#{t}</span>)}
                    </div>
                    {d.cuplikan && <p className="mt-1 text-xs text-slate-600">{d.cuplikan}</p>}
                  </button>
                  <div className="flex shrink-0 items-center gap-1">
                    {d.ada_berkas && (
                      <>
                        <a href={urlBerkas(d.id)} target="_blank" rel="noreferrer" title="Buka berkas" className="rounded p-1.5 text-slate-500 hover:bg-slate-100"><ExternalLink className="h-4 w-4" /></a>
                        <a href={urlBerkas(d.id, true)} title="Unduh berkas" className="rounded p-1.5 text-slate-500 hover:bg-slate-100"><Download className="h-4 w-4" /></a>
                      </>
                    )}
                    <button title="Ubah" className="rounded p-1.5 text-slate-500 hover:bg-slate-100" onClick={() => { setForm(d); window.scrollTo({ top: 0, behavior: 'smooth' }) }}><Pencil className="h-4 w-4" /></button>
                    <button title="Hapus" className="rounded p-1.5 text-rose-500 hover:bg-rose-50" disabled={hapus.isPending}
                      onClick={() => { if (window.confirm(`Hapus "${d.judul}" beserta berkasnya?`)) hapus.mutate(d.id) }}><Trash2 className="h-4 w-4" /></button>
                  </div>
                </div>
                {buka === d.id && <IsiDokumen d={d} />}
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  )
}
