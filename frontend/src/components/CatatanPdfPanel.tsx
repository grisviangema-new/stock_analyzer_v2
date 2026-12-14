import { useEffect, useMemo, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { UploadCloud } from 'lucide-react'
import { useDaftar, useDetail, useTugasImpor } from '@/hooks/useApi'
import { get, kirim } from '@/lib/api'
import { Badge, Button, Card, Empty, ErrorBox, Muat, Spinner } from '@/components/ui'
import { angka } from '@/lib/format'
import type { CatatanLaporan, CatatanLaporanDetail, DokumenPdf, HalamanDokumen, TugasImporRespons } from '@/lib/types'

const NAMA_BAB: Record<string, string> = {
  pembukaan: 'Pembukaan', ikhtisar_kinerja: 'Ikhtisar kinerja', laporan_manajemen: 'Laporan manajemen', profil_perusahaan: 'Profil perusahaan',
  analisis_manajemen: 'Analisis & pembahasan manajemen', tata_kelola: 'Tata kelola', keberlanjutan: 'Keberlanjutan', laporan_keuangan: 'Laporan keuangan',
}
const LABEL_KATEGORI = (k: string) => k.replace(/_/g, ' ')
const namaDok = (d: DokumenPdf) =>
  d.jenis === 'annual_report' ? `Laporan tahunan ${d.tahun ?? ''}`
    : d.jenis === 'surat' ? `Surat: ${d.judul.slice(0, 60)}`
      : `Laporan keuangan ${d.periode || ''} ${d.tahun ?? ''}`.trim()

type Bahasa = 'id' | 'en' | 'asli'

function IsiTeks({ teks, teksId, teksEn }: { teks: string; teksId: string; teksEn: string }) {
  const adaDua = Boolean(teksId && teksEn)
  const [b, setB] = useState<Bahasa>(adaDua ? 'id' : 'asli')
  const isi = b === 'id' ? teksId : b === 'en' ? teksEn : teks
  return (
    <div>
      <div className="mb-2 flex gap-1.5 text-xs">
        {adaDua && (['id', 'en'] as const).map((x) => (
          <button key={x} onClick={() => setB(x)} className={`rounded border px-2 py-0.5 ${b === x ? 'border-sky-600 bg-sky-600 text-white' : 'border-slate-300 text-slate-600'}`}>
            {x === 'id' ? 'Indonesia' : 'English'}
          </button>
        ))}
        <button onClick={() => setB('asli')} className={`rounded border px-2 py-0.5 ${b === 'asli' ? 'border-sky-600 bg-sky-600 text-white' : 'border-slate-300 text-slate-600'}`}>
          Tampilan asli (tabel)
        </button>
      </div>
      <pre className="max-h-[28rem] overflow-auto whitespace-pre rounded bg-slate-50 p-3 font-mono text-[11px] leading-snug text-slate-800">{isi}</pre>
    </div>
  )
}

function DetailCatatan({ id }: { id: number }) {
  const q = useDetail('catatan-laporan', id)
  const d = q.data as unknown as CatatanLaporanDetail | undefined
  if (q.isPending) return <Spinner />
  if (!d) return <Empty teks="Gagal memuat catatan." />
  const baris = d.baris_angka ?? []
  return (
    <div className="space-y-3 border-t border-slate-100 bg-white p-3">
      {baris.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead><tr className="text-left text-slate-500"><th className="py-1 pr-3">Pos</th><th className="pr-3">English</th><th className="text-right">Nilai (angka seperti tertulis di laporan)</th></tr></thead>
            <tbody>
              {baris.map((r, i) => (
                <tr key={i} className="border-t border-slate-100 align-top">
                  <td className="py-1 pr-3">{r.grup && <span className="text-slate-400">{r.grup} › </span>}{r.label}</td>
                  <td className="pr-3 text-slate-500">{r.label_en}</td>
                  <td className="whitespace-nowrap text-right tabular-nums">{r.nilai.map((v) => angka(v, Number.isInteger(v) ? 0 : 2)).join('  |  ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <IsiTeks teks={d.teks} teksId={d.teks_id} teksEn={d.teks_en} />
    </div>
  )
}

function DaftarCatatan({ dok }: { dok: DokumenPdf }) {
  const [kat, setKat] = useState('')
  const [penting, setPenting] = useState(true)
  const [cari, setCari] = useState('')
  const [buka, setBuka] = useState<number | null>(null)
  const q = useDaftar<CatatanLaporan>('catatan-laporan', { dokumen: dok.id, penting: penting ? true : undefined, kategori: kat || undefined, search: cari || undefined })
  const semua = useDaftar<CatatanLaporan>('catatan-laporan', { dokumen: dok.id })
  const kategori = useMemo(() => Array.from(new Set((semua.data ?? []).map((c) => c.kategori).filter(Boolean))).sort(), [semua.data])
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <input value={cari} onChange={(e) => setCari(e.target.value)} placeholder="Cari kata di seluruh catatan…" className="w-64 rounded border border-slate-300 px-2 py-1" />
        <select value={kat} onChange={(e) => setKat(e.target.value)} className="rounded border border-slate-300 px-2 py-1">
          <option value="">Semua kategori</option>
          {kategori.map((k) => <option key={k} value={k}>{LABEL_KATEGORI(k)}</option>)}
        </select>
        <label className="flex items-center gap-1 text-slate-600"><input type="checkbox" checked={penting} onChange={(e) => setPenting(e.target.checked)} /> Catatan penting saja</label>
        <span className="text-xs text-slate-400">{q.data?.length ?? 0} dari {semua.data?.length ?? 0} catatan</span>
      </div>
      <Muat q={q} kosong="Tidak ada catatan yang cocok.">
        {(rows) => (
          <div className="divide-y divide-slate-100 rounded border border-slate-200">
            {rows.map((c) => (
              <div key={c.id}>
                <button onClick={() => setBuka(buka === c.id ? null : c.id)} className="flex w-full items-start gap-3 px-3 py-2 text-left hover:bg-slate-50">
                  <span className="w-8 shrink-0 text-right tabular-nums text-slate-400">{c.nomor}</span>
                  <span className="min-w-0 flex-1">
                    <span className="block text-sm font-medium text-slate-800">{c.judul_id}</span>
                    {c.judul_en && <span className="block text-xs text-slate-400">{c.judul_en}</span>}
                    {buka !== c.id && c.cuplikan && <span className="mt-0.5 block truncate text-xs text-slate-500">{c.cuplikan}</span>}
                  </span>
                  <span className="flex shrink-0 flex-col items-end gap-1">
                    {c.kategori && <Badge warna={c.penting ? 'biru' : 'abu'}>{LABEL_KATEGORI(c.kategori)}</Badge>}
                    <span className="text-xs text-slate-400">hlm {c.halaman_awal}{c.halaman_akhir !== c.halaman_awal ? `–${c.halaman_akhir}` : ''}{c.jumlah_baris_angka ? ` · ${c.jumlah_baris_angka} baris angka` : ''}</span>
                  </span>
                </button>
                {buka === c.id && <DetailCatatan id={c.id} />}
              </div>
            ))}
          </div>
        )}
      </Muat>
    </div>
  )
}

function DaftarHalaman({ dok }: { dok: DokumenPdf }) {
  const [cari, setCari] = useState('')
  const [bab, setBab] = useState('')
  const [buka, setBuka] = useState<number | null>(null)
  const aktif = cari.trim().length === 0 || cari.trim().length >= 3
  const q = useDaftar<HalamanDokumen>('halaman-dokumen', { dokumen: dok.id, search: cari.trim() || undefined, bab: bab || undefined }, aktif)
  const detail = useDetail('halaman-dokumen', buka)
  const d = detail.data as unknown as HalamanDokumen | undefined
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <input value={cari} onChange={(e) => setCari(e.target.value)} placeholder="Cari di seluruh halaman (min. 3 huruf); kosong = semua halaman" className="w-72 rounded border border-slate-300 px-2 py-1" />
        <select value={bab} onChange={(e) => setBab(e.target.value)} className="rounded border border-slate-300 px-2 py-1">
          <option value="">Semua bab</option>
          {Object.entries(NAMA_BAB).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <span className="text-xs text-slate-400">{dok.jumlah_halaman} halaman tersimpan</span>
      </div>
      {!aktif ? <Empty teks="Ketik minimal 3 huruf untuk mencari." /> : (
        <Muat q={q} kosong="Tidak ada halaman yang cocok.">
          {(rows) => (
            <div className="divide-y divide-slate-100 rounded border border-slate-200">
              {rows.slice(0, 60).map((h) => (
                <div key={h.id}>
                  <button onClick={() => setBuka(buka === h.id ? null : h.id)} className="flex w-full items-start gap-3 px-3 py-2 text-left hover:bg-slate-50">
                    <span className="w-10 shrink-0 text-right tabular-nums text-slate-400">{h.nomor}</span>
                    <span className="min-w-0 flex-1 truncate text-xs text-slate-600">{h.cuplikan || <i className="text-amber-700">(halaman gambar tanpa teks — tekan “Baca ulang dengan OCR” di atas)</i>}</span>
                    {h.bab && <Badge>{NAMA_BAB[h.bab] ?? h.bab}</Badge>}
                  </button>
                  {buka === h.id && (
                    <div className="border-t border-slate-100 p-3">
                      {d && d.id === h.id ? <IsiTeks teks={d.teks} teksId={d.teks_id} teksEn={d.teks_en} /> : <Spinner />}
                    </div>
                  )}
                </div>
              ))}
              {rows.length > 60 && <div className="px-3 py-2 text-xs text-slate-400">Menampilkan 60 dari {rows.length} halaman; persempit pencarian.</div>}
            </div>
          )}
        </Muat>
      )}
    </div>
  )
}

interface StatusOcr { status: 'kosong' | 'berjalan' | 'selesai' | 'gagal'; log: string; galat?: string }

/** Tombol membaca ulang dokumen terpilih dengan OCR (halaman hasil pindai / gambar); memantau progres lewat log. */
function TombolOcr({ dok }: { dok: DokumenPdf }) {
  const qc = useQueryClient()
  const [semua, setSemua] = useState(false)
  const [galat, setGalat] = useState('')
  const st = useQuery({
    queryKey: ['status-ocr', dok.id],
    queryFn: () => get<StatusOcr>(`/dokumen-pdf/${dok.id}/status-ocr/`),
    refetchInterval: (q) => (q.state.data?.status === 'berjalan' ? 2000 : false),
  })
  const berjalan = st.data?.status === 'berjalan'
  const mulai = async () => {
    setGalat('')
    try {
      await kirim('post', `/dokumen-pdf/${dok.id}/ocr/`, { semua })
      void st.refetch()
    } catch (e) {
      setGalat(e instanceof Error ? e.message : 'Gagal memulai OCR.')
    }
  }
  const sebelumnya = useRef<string | undefined>(undefined)
  useEffect(() => {
    if (sebelumnya.current === 'berjalan' && st.data && st.data.status !== 'berjalan') void qc.invalidateQueries()
    sebelumnya.current = st.data?.status
  }, [st.data, qc])
  return (
    <div className="rounded border border-slate-200 bg-slate-50 p-3 text-sm">
      <div className="flex flex-wrap items-center gap-3">
        <button onClick={mulai} disabled={berjalan}
          className="rounded bg-sky-600 px-3 py-1.5 font-medium text-white hover:bg-sky-700 disabled:opacity-50">
          {berjalan ? 'Membaca dengan OCR…' : 'Baca ulang dengan OCR'}
        </button>
        <label className="flex items-center gap-1 text-xs text-slate-600">
          <input type="checkbox" checked={semua} onChange={(e) => setSemua(e.target.checked)} /> Semua halaman (untuk PDF hasil pindai / teks acak)
        </label>
        {berjalan && <span className="text-xs text-slate-500">Bisa beberapa menit untuk dokumen tebal. Halaman boleh ditinggal.</span>}
        {st.data?.status === 'selesai' && <Badge warna="hijau">Selesai</Badge>}
        {st.data?.status === 'gagal' && <Badge warna="merah">Gagal</Badge>}
      </div>
      <p className="mt-1.5 text-xs text-slate-500">
        Tanpa centang, hanya halaman gambar (tanpa teks) yang dibaca OCR. File aslinya dicari di folder <code className="rounded bg-white px-1">../file import</code>.
      </p>
      {galat && <p className="mt-2 text-xs text-rose-600">{galat}</p>}
      {st.data?.log ? (
        <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap rounded bg-white p-2 font-mono text-[11px] text-slate-700">{st.data.log}</pre>
      ) : null}
    </div>
  )
}

type JenisUnggah = 'laporan_pdf' | 'annual_report'

/** Unggah PDF langsung dari tab ini: disimpan ke folder impor yang sama lalu diimpor; daftar dokumen segar sendiri setelah selesai. */
function UnggahPdf({ kode }: { kode: string }) {
  const qc = useQueryClient()
  const { q: tugas } = useTugasImpor()
  const input = useRef<HTMLInputElement>(null)
  const [jenis, setJenis] = useState<JenisUnggah>('laporan_pdf')
  const [pesan, setPesan] = useState('')
  const job = tugas.data?.job
  const berjalan = job?.status === 'berjalan'
  const unggah = useMutation({
    mutationFn: ({ files, j }: { files: File[]; j: JenisUnggah }) => {
      const fd = new FormData()
      fd.append('jenis', j)
      files.forEach((f) => fd.append('file', f))
      fd.append('kode', kode)
      return kirim<TugasImporRespons & { tersimpan: string[] }>('post', '/impor/unggah/', fd)
    },
    onSuccess: (r) => {
      qc.setQueryData(['impor-tugas'], r)
      setPesan(`${r.tersimpan.length} berkas diunggah, sedang diimpor…`)
    },
  })
  const pilihBerkas = (j: JenisUnggah) => { setJenis(j); setPesan(''); input.current?.click() }
  const logAkhir = job?.log ? job.log.trim().split('\n').slice(-3).join('\n') : ''
  return (
    <div className="rounded border border-dashed border-slate-300 bg-slate-50 p-3 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <Button className="!py-1" disabled={unggah.isPending || berjalan} onClick={() => pilihBerkas('laporan_pdf')}>
          <UploadCloud className="h-4 w-4" /> Unggah PDF laporan keuangan
        </Button>
        <Button varian="abu" className="!py-1" disabled={unggah.isPending || berjalan} onClick={() => pilihBerkas('annual_report')}>
          <UploadCloud className="h-4 w-4" /> Unggah laporan tahunan
        </Button>
        <input ref={input} type="file" accept=".pdf" multiple className="hidden"
          onChange={(e) => {
            const files = Array.from(e.target.files ?? []).filter((f) => f.name.toLowerCase().endsWith('.pdf'))
            e.target.value = ''
            if (files.length) unggah.mutate({ files, j: jenis })
          }} />
        {unggah.isPending && <span className="text-xs text-slate-500">Mengunggah…</span>}
        {berjalan && <Badge warna="kuning">Sedang mengimpor…</Badge>}
        {!berjalan && pesan && job?.status === 'selesai' && <Badge warna="hijau">Impor selesai</Badge>}
        {!berjalan && pesan && job?.status === 'ada_galat' && <Badge warna="merah">Impor ada galat</Badge>}
      </div>
      <p className="mt-1 text-xs text-slate-500">Berkas disimpan sebagai milik {kode}; PDF hasil pindai dibaca otomatis dengan OCR. Bisa beberapa berkas sekaligus.</p>
      {pesan && <p className="mt-1 text-xs text-slate-600">{pesan}</p>}
      {pesan && logAkhir && <pre className="mt-1 max-h-24 overflow-auto whitespace-pre-wrap rounded bg-white p-2 font-mono text-[11px] text-slate-600">{logAkhir}</pre>}
      {unggah.error != null && <div className="mt-2"><ErrorBox error={unggah.error} /></div>}
    </div>
  )
}

type Bagian = 'catatan' | 'halaman'

/** Dokumen PDF emiten: catatan atas laporan keuangan, halaman laporan tahunan, dan surat penjelasan. Halaman hasil pindai dibaca dengan OCR. */
export default function CatatanPdfPanel({ kode }: { kode: string }) {
  const q = useDaftar<DokumenPdf>('dokumen-pdf', { emiten_kode: kode })
  const [pilih, setPilih] = useState<number | null>(null)
  const [bagian, setBagian] = useState<Bagian | null>(null)
  const docs = useMemo(() => [...(q.data ?? [])].sort((a, b) => (b.tahun ?? 0) - (a.tahun ?? 0) || String(b.tanggal_periode ?? '').localeCompare(String(a.tanggal_periode ?? '')) || a.jenis.localeCompare(b.jenis)), [q.data])
  const dok = docs.find((d) => d.id === pilih) ?? docs[0]
  const bagianAktif: Bagian = bagian ?? (dok?.jenis === 'laporan_keuangan' ? 'catatan' : 'halaman')
  return (
    <Card judul="Catatan laporan keuangan, laporan tahunan & dokumen PDF">
      <div className="mb-4"><UnggahPdf kode={kode} /></div>
      <Muat q={q} kosong="Belum ada PDF yang diimpor untuk emiten ini. Unggah lewat tombol di atas.">
        {() => dok && (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-1.5">
              {docs.map((d) => (
                <button key={d.id} onClick={() => { setPilih(d.id); setBagian(null) }}
                  className={`rounded-full border px-3 py-1 text-sm ${d.id === dok.id ? 'border-sky-600 bg-sky-600 font-medium text-white' : 'border-slate-300 bg-white text-slate-600 hover:bg-slate-50'}`}>
                  {namaDok(d)}
                </button>
              ))}
            </div>
            <p className="text-xs text-slate-500">
              {dok.nama_berkas} · {dok.jumlah_halaman} halaman{dok.jenis === 'laporan_keuangan' ? ` · ${dok.jumlah_catatan} catatan` : ''}{dok.tanggal_periode ? ` · periode ${dok.tanggal_periode}` : ''}
            </p>
            <TombolOcr key={dok.id} dok={dok} />
            <div className="flex gap-1.5 border-b border-slate-200 text-sm">
              {([
                ...(dok.jenis === 'laporan_keuangan' ? [['catatan', 'Catatan']] : []),
                ['halaman', dok.jenis === 'laporan_keuangan' ? 'Semua halaman' : 'Halaman'],
              ] as [Bagian, string][]).map(([id, label]) => (
                <button key={id} onClick={() => setBagian(id)}
                  className={`-mb-px border-b-2 px-3 py-1.5 ${bagianAktif === id ? 'border-sky-600 font-medium text-sky-700' : 'border-transparent text-slate-500 hover:text-slate-700'}`}>
                  {label}
                </button>
              ))}
            </div>
            {bagianAktif === 'catatan' && dok.jenis === 'laporan_keuangan' && <DaftarCatatan dok={dok} />}
            {bagianAktif === 'halaman' && <DaftarHalaman dok={dok} />}
          </div>
        )}
      </Muat>
    </Card>
  )
}
