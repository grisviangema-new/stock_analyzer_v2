import { useEffect, useState } from 'react'
import { ArrowLeft, Pencil, Plus, Trash2 } from 'lucide-react'
import { useDaftar, useSimpan, useSkema } from '@/hooks/useApi'
import type { FieldSchema } from '@/lib/api'
import DataTable, { type Kolom } from '@/components/DataTable'
import ResourceForm from '@/components/ResourceForm'
import { Button, Card, ErrorBox, Judul, Muat } from '@/components/ui'
import { angka, judulField, tanggal } from '@/lib/format'
import { labelOpsi, MULTI, RELASI, SUMBER, SUMBER_MAP, type Sumber } from '@/lib/resources'
import { href, queryParam } from '@/lib/router'

type Rekaman = Record<string, unknown>

const ANGKA = new Set(['integer', 'decimal', 'float'])
const TANPA_FILTER_EMITEN = new Set(['klasifikasi', 'kpi-definisi', 'indikator-makro', 'nilai-makro'])
const BATCH = 100

// Peta id -> label untuk kolom relasi (dihitung sekali per daftar data).
const CACHE = new WeakMap<object, Map<number, string>>()
function petaLabel(rows: Rekaman[]): Map<number, string> {
  let m = CACHE.get(rows)
  if (!m) { m = new Map(rows.map((r) => [Number(r.id), labelOpsi(r)])); CACHE.set(rows, m) }
  return m
}

function LabelRelasi({ target, id }: { target: string; id: unknown }) {
  const q = useDaftar<Rekaman>(target)
  if (id === null || id === undefined || id === '') return <>—</>
  if (!q.data) return <span className="text-slate-400">#{String(id)}</span>
  return <b className="font-semibold text-slate-800">{petaLabel(q.data).get(Number(id)) ?? `#${String(id)}`}</b>
}

/** Pilih kolom otomatis: relasi tunggal dulu (identitas baris), lalu isian yang bisa diisi, lalu hasil hitung. */
function kolomOtomatis(kunci: string, baris: Rekaman[], skema: Record<string, FieldSchema>): string[] {
  if (baris.length === 0) return []
  const relasi = RELASI[kunci] ?? {}
  const lewat = new Set(['id', 'created_at', 'updated_at', 'last_update'])
  const contoh = baris[0]
  const identitas = Object.keys(relasi).filter((k) => k in contoh && !MULTI.has(k)).slice(0, 2)
  const nilai = Object.keys(contoh).filter((k) => {
    if (lewat.has(k) || k.endsWith('_display') || k.endsWith('_kode') || k.endsWith('_nama') || k.endsWith('_detail')) return false
    if (k in relasi || k.startsWith('catatan')) return false
    const v = contoh[k]
    if (Array.isArray(v) || (v !== null && typeof v === 'object')) return false
    if (skema[k]?.type === 'string' && !skema[k]?.max_length) return false // teks panjang
    return !(typeof v === 'string' && v.length > 60)
  })
  // isian manual dulu, hasil hitung otomatis (read-only) di belakang
  nilai.sort((a, b) => Number(skema[a]?.read_only === true) - Number(skema[b]?.read_only === true))
  return [...identitas, ...nilai.slice(0, 8)]
}

function Tabel({ sumber }: { sumber: Sumber }) {
  // dibuka dari halaman emiten (#/data/xxx?emiten=KODE): daftar & formulir langsung dibatasi ke emiten itu
  const kodeAwal = queryParam('emiten').trim().toUpperCase()
  const [kode, setKode] = useState(kodeAwal)
  const [kodeCari, setKodeCari] = useState(kodeAwal)
  const [tampilN, setTampilN] = useState(BATCH)
  const [mode, setMode] = useState<'daftar' | 'baru' | { id: string | number }>('daftar')
  const [hapusId, setHapusId] = useState<string | number | null>(null)
  const idDari = (r: Rekaman): string | number => r[sumber.lookup ?? (sumber.kunci === 'emiten' ? 'emiten' : 'id')] as string | number
  const perluKode = sumber.wajibEmiten === true
  const bisaFilter = !TANPA_FILTER_EMITEN.has(sumber.kunci)
  const siap = !perluKode || kodeCari !== ''
  const skema = useSkema(sumber.kunci)
  const q = useDaftar<Rekaman>(sumber.kunci, bisaFilter && kodeCari ? { emiten_kode: kodeCari } : undefined, siap)
  const { hapus } = useSimpan(sumber.kunci)

  useEffect(() => {
    const t = setTimeout(() => { setKodeCari(kode.trim().toUpperCase()); setTampilN(BATCH) }, 350)
    return () => clearTimeout(t)
  }, [kode])

  if (mode !== 'daftar') {
    return (
      <Card judul={mode === 'baru' ? `Tambah — ${sumber.label}` : `Ubah — ${sumber.label}`}>
        <ResourceForm
          kunci={sumber.kunci}
          emitenKode={bisaFilter && kodeCari ? kodeCari : undefined}
          idData={mode === 'baru' ? null : mode.id}
          onSelesai={() => setMode('daftar')}
          onBatal={() => setMode('daftar')}
        />
      </Card>
    )
  }

  const sk = skema.data ?? {}
  const relasi = RELASI[sumber.kunci] ?? {}

  function bangunKolom(rows: Rekaman[]): Kolom<Rekaman>[] {
    const nama = sumber.kolom ?? kolomOtomatis(sumber.kunci, rows, sk)
    const hasil: Kolom<Rekaman>[] = nama.map((k, i) => {
      const f = sk[k]
      const label = f?.label ?? judulField(k)
      const pendek = label.replace(/\s*\(.*\)\s*$/, '')
      const dasar = { kunci: k, judul: pendek, bantuan: label !== pendek ? label : undefined, tetap: i === 0 ? ('kiri' as const) : undefined }
      if (k in relasi && !MULTI.has(k)) {
        return { ...dasar, render: (r: Rekaman) => <LabelRelasi target={relasi[k]} id={r[k]} /> }
      }
      if (f && ANGKA.has(f.type)) {
        return { ...dasar, kanan: true, render: (r: Rekaman) => { const v = r[k] as string | number | null; return angka(v, Math.abs(Number(v)) < 100 ? 4 : 2) } }
      }
      if (f?.type === 'date') return { ...dasar, render: (r: Rekaman) => tanggal(r[k] as string | null) }
      return dasar
    })
    hasil.push({
      kunci: '_aksi', judul: '', tetap: 'kanan',
      render: (r: Rekaman) => {
        const id = idDari(r)
        return (
          <div className="flex justify-end gap-2 whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
            <Button varian="abu" onClick={() => setMode({ id })}><Pencil className="h-3.5 w-3.5" /> Ubah</Button>
            {hapusId === id ? (
              <Button varian="bahaya" disabled={hapus.isPending} onClick={() => hapus.mutate(id, { onSettled: () => setHapusId(null) })}>
                Yakin hapus?
              </Button>
            ) : (
              <Button varian="abu" onClick={() => setHapusId(id)}><Trash2 className="h-3.5 w-3.5" /> Hapus</Button>
            )}
          </div>
        )
      },
    })
    return hasil
  }

  return (
    <Card
      judul={sumber.label}
      aksi={<Button onClick={() => setMode('baru')}><Plus className="h-4 w-4" /> Tambah</Button>}
    >
      {bisaFilter && kodeAwal && (
        <p className="mb-2 flex flex-wrap items-center gap-2 rounded bg-sky-50 px-3 py-1.5 text-xs text-sky-800">
          Dibuka dari halaman emiten <b>{kodeAwal}</b>: hanya data {kodeAwal} yang ditampilkan dan dipilihkan di formulir.
          <a className="underline" href={href(`/emiten/${kodeAwal}`)}>Kembali ke {kodeAwal}</a>
          <a className="underline" href={href(`/data/${sumber.kunci}`)}>Tampilkan semua emiten</a>
        </p>
      )}
      {bisaFilter && (
        <label className="mb-3 block text-sm">
          Kode emiten{perluKode ? ' (wajib)' : ' (opsional, untuk menyaring)'}<br />
          <input
            value={kode} onChange={(e) => setKode(e.target.value)} placeholder="BBCA"
            className="rounded-md border border-slate-300 px-2 py-1.5 text-sm uppercase"
          />
        </label>
      )}
      {hapus.error && <ErrorBox error={hapus.error} />}
      {!siap ? <p className="py-4 text-sm text-slate-400">Isi kode emiten untuk menampilkan data.</p> : (
        <Muat q={q} kosong="Belum ada data.">
          {(rows) => (
            <>
              <DataTable
                kolom={bangunKolom(rows)}
                baris={rows.slice(0, tampilN)}
                onKlik={(r) => setMode({ id: idDari(r) })}
                kunciBaris={(r, i) => String(r.id ?? i)}
              />
              <div className="mt-3 flex items-center justify-between text-xs text-slate-500">
                <span>Menampilkan {Math.min(tampilN, rows.length)} dari {rows.length} data. Klik baris untuk mengubah.</span>
                {rows.length > tampilN && <Button varian="abu" onClick={() => setTampilN(tampilN + BATCH)}>Tampilkan {BATCH} lagi</Button>}
              </div>
            </>
          )}
        </Muat>
      )}
    </Card>
  )
}

export default function DataPage({ resource }: { resource?: string }) {
  if (resource) {
    const sumber = SUMBER_MAP[resource]
    return (
      <div>
        <a href={href('/data')} className="mb-2 inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-700">
          <ArrowLeft className="h-4 w-4" /> Semua data
        </a>
        {sumber ? <Tabel key={`${sumber.kunci}|${queryParam('emiten')}`} sumber={sumber} /> : <ErrorBox error={new Error(`Sumber data "${resource}" tidak dikenal.`)} />}
      </div>
    )
  }
  const grup = [...new Set(SUMBER.map((s) => s.grup))]
  return (
    <div>
      <Judul>Data Manual</Judul>
      <p className="mb-4 text-sm text-slate-500">Pilih jenis data yang ingin diisi atau diubah. Formulir dibuat otomatis dari aturan di backend.</p>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {grup.map((g) => (
          <Card key={g} judul={g}>
            <ul className="space-y-1 text-sm">
              {SUMBER.filter((s) => s.grup === g).map((s) => (
                <li key={s.kunci}><a href={href(`/data/${s.kunci}`)} className="text-sky-700 hover:underline">{s.label}</a></li>
              ))}
            </ul>
          </Card>
        ))}
      </div>
    </div>
  )
}
