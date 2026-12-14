import { useEffect, useState, type ReactNode } from 'react'
import { Pencil, Plus, StickyNote, Trash2 } from 'lucide-react'
import { useDaftar, useSimpan } from '@/hooks/useApi'
import { Badge, Button, Card, ErrorBox, Muat, SubTabs } from '@/components/ui'
import ResourceForm from '@/components/ResourceForm'
import { angka, tanggal } from '@/lib/format'
import type { AnakPerusahaanItem, BoardMemberItem } from '@/lib/types'

type Sub = 'direksi' | 'anak'
const SUB: { id: Sub; label: string }[] = [
  { id: 'direksi', label: 'Direksi & komisaris' },
  { id: 'anak', label: 'Anak perusahaan' },
]
const URUT_POSISI = ['CEO', 'CFO', 'COO', 'DIR', 'PRESCOM', 'COM', 'INDCOM']
const DIREKSI = new Set(['CEO', 'CFO', 'COO', 'DIR'])

const IKON = 'rounded p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800 disabled:opacity-50'

/** Kotak catatan/analisis pribadi untuk satu baris (direksi atau anak perusahaan); disimpan lewat PATCH. */
function Catatan({ kunci, id, nilai }: { kunci: string; id: number; nilai: string }) {
  const { simpan } = useSimpan(kunci)
  const [v, setV] = useState(nilai)
  useEffect(() => setV(nilai), [nilai])
  const berubah = v !== nilai
  return (
    <div className="mt-1.5">
      <textarea value={v} onChange={(e) => setV(e.target.value)} rows={2} placeholder="Catatan & analisis Anda: track record, kredibilitas, risiko, hubungan afiliasi…"
        className="w-full rounded border border-slate-300 px-2 py-1 text-sm" />
      <div className="mt-1 flex items-center gap-2">
        <Button varian="abu" className="!px-2 !py-0.5 !text-xs" disabled={!berubah || simpan.isPending}
          onClick={() => simpan.mutate({ id, data: { catatan_analisis: v } })}>
          {simpan.isPending ? 'Menyimpan…' : 'Simpan catatan'}
        </Button>
        {simpan.isSuccess && !berubah && <span className="text-xs text-emerald-700">Tersimpan.</span>}
      </div>
      {simpan.error && <div className="mt-1"><ErrorBox error={simpan.error} /></div>}
    </div>
  )
}

/** Satu baris ringkas; catatan terlipat (klik ikon catatan untuk membuka/menulis). */
function Baris({ kunci, id, catatan, onUbah, onHapus, menghapus, children, detail }: {
  kunci: string; id: number; catatan: string; onUbah: () => void; onHapus: () => void; menghapus: boolean
  children: ReactNode; detail?: ReactNode
}) {
  const [buka, setBuka] = useState(false)
  return (
    <li className="py-1.5">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0 flex-1">{children}</div>
        <div className="flex shrink-0 items-center">
          <button type="button" title={catatan ? 'Lihat / ubah catatan' : 'Tulis catatan'} onClick={() => setBuka(!buka)}
            className={`${IKON} relative`}>
            <StickyNote className="h-4 w-4" />
            {catatan && <span className="absolute right-0.5 top-0.5 h-2 w-2 rounded-full bg-sky-500" />}
          </button>
          <button type="button" title="Ubah data" onClick={onUbah} className={IKON}><Pencil className="h-4 w-4" /></button>
          <button type="button" title="Hapus" disabled={menghapus} onClick={onHapus} className={`${IKON} hover:!text-rose-600`}><Trash2 className="h-4 w-4" /></button>
        </div>
      </div>
      {!buka && catatan && (
        <p className="mt-0.5 line-clamp-1 cursor-pointer text-xs italic text-slate-500" onClick={() => setBuka(true)}>{catatan}</p>
      )}
      {buka && (
        <div className="mt-1">
          {detail}
          <Catatan kunci={kunci} id={id} nilai={catatan} />
        </div>
      )}
    </li>
  )
}

function Daftar<T extends { id: number; catatan_analisis: string }>({ kunci, kode, emitenId, namaBaru, urut, kartu, detail }: {
  kunci: string; kode: string; emitenId: number; namaBaru: string
  urut: (a: T, b: T) => number; kartu: (r: T) => ReactNode; detail?: (r: T) => ReactNode
}) {
  const q = useDaftar<T>(kunci, { emiten_kode: kode })
  const { hapus } = useSimpan(kunci)
  const [mode, setMode] = useState<'daftar' | 'baru' | number>('daftar')
  if (mode !== 'daftar') {
    return (
      <ResourceForm kunci={kunci} idData={mode === 'baru' ? null : mode} awal={{ emiten: String(emitenId) }} emitenKode={kode}
        onSelesai={() => setMode('daftar')} onBatal={() => setMode('daftar')} />
    )
  }
  return (
    <div>
      <Muat q={q} kosong="Belum ada data. Jalankan sync_profiles atau tambahkan manual.">
        {(rows) => (
          <ul className="divide-y divide-slate-100">
            {[...rows].sort(urut).map((r) => (
              <Baris key={r.id} kunci={kunci} id={r.id} catatan={r.catatan_analisis ?? ''} menghapus={hapus.isPending}
                onUbah={() => setMode(r.id)} detail={detail?.(r)}
                onHapus={() => { if (window.confirm('Hapus data ini beserta catatannya?')) hapus.mutate(r.id) }}>
                {kartu(r)}
              </Baris>
            ))}
          </ul>
        )}
      </Muat>
      <div className="mt-2"><Button varian="abu" className="!px-2 !py-1 !text-xs" onClick={() => setMode('baru')}><Plus className="h-3.5 w-3.5" /> {namaBaru}</Button></div>
      {hapus.error && <ErrorBox error={hapus.error} />}
    </div>
  )
}

const urutDireksi = (a: BoardMemberItem, b: BoardMemberItem) =>
  Number(b.is_aktif) - Number(a.is_aktif) || URUT_POSISI.indexOf(a.posisi) - URUT_POSISI.indexOf(b.posisi) || a.nama.localeCompare(b.nama)

function KartuDireksi(r: BoardMemberItem) {
  return (
    <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
      <span className="text-sm font-semibold text-slate-800">{r.nama}</span>
      <Badge warna={DIREKSI.has(r.posisi) ? 'biru' : 'kuning'}>{r.posisi_display}</Badge>
      {!r.is_aktif && <Badge warna="merah">Tidak menjabat</Badge>}
      {r.mulai_menjabat && <span className="text-xs text-slate-500">sejak {tanggal(r.mulai_menjabat)}</span>}
    </div>
  )
}
const DetailDireksi = (r: BoardMemberItem) =>
  r.latar_belakang_dan_pengalaman ? <p className="mb-1 whitespace-pre-line text-xs text-slate-600">{r.latar_belakang_dan_pengalaman}</p> : null

const urutAnak = (a: AnakPerusahaanItem, b: AnakPerusahaanItem) =>
  Number(b.persentase_kepemilikan) - Number(a.persentase_kepemilikan) || a.nama.localeCompare(b.nama)

function KartuAnak(r: AnakPerusahaanItem) {
  return (
    <div>
      <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
        <span className="text-sm font-semibold text-slate-800">{r.nama}</span>
        <Badge>{r.jenis_display}</Badge>
        <Badge warna="hijau">{angka(r.persentase_kepemilikan, 2)}%</Badge>
      </div>
      <div className="text-xs text-slate-500">
        {[r.bidang_usaha, r.lokasi, `aset ${angka(r.jumlah_aset, 2)} ${r.satuan} ${r.mata_uang}`,
          `${r.status_operasi}${r.tahun_komersil ? ` (${r.tahun_komersil})` : ''}`].filter(Boolean).join(' · ')}
      </div>
    </div>
  )
}

export default function KorporasiPanel({ kode, emitenId }: { kode: string; emitenId: number }) {
  const [sub, setSub] = useState<Sub>('direksi')
  return (
    <Card judul="Direksi, komisaris & anak perusahaan">
      <SubTabs tabs={SUB} aktif={sub} onPilih={setSub} />
      <div className="mt-2">
        {sub === 'direksi' && (
          <Daftar<BoardMemberItem> kunci="direksi-komisaris" kode={kode} emitenId={emitenId} namaBaru="Tambah pengurus" urut={urutDireksi} kartu={KartuDireksi} detail={DetailDireksi} />
        )}
        {sub === 'anak' && (
          <Daftar<AnakPerusahaanItem> kunci="anak-perusahaan" kode={kode} emitenId={emitenId} namaBaru="Tambah anak perusahaan" urut={urutAnak} kartu={KartuAnak} />
        )}
      </div>
    </Card>
  )
}
