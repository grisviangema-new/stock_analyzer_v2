import { useEffect, useMemo, useState, type ChangeEvent } from 'react'
import { ApiError, type FieldSchema } from '@/lib/api'
import { judulField } from '@/lib/format'
import { labelOpsi, MULTI, RELASI } from '@/lib/resources'
import { useDaftar, useDetail, useSimpan, useSkema } from '@/hooks/useApi'
import { angkaBaku, dariApi, hitung } from '@/lib/hitung'
import AngkaInput from './AngkaInput'
import { Button, ErrorBox, Spinner } from './ui'

type Rekaman = Record<string, unknown>
type Isi = string | boolean | number[] | File | null

const INPUT = 'w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-sky-500 focus:outline-none'
const TIPE_ANGKA = new Set(['integer', 'decimal', 'float'])
const TIPE_FILE = new Set(['file upload', 'image upload'])

function PilihRelasi({ target, nilai, multi, onUbah, emitenKode }: {
  target: string; nilai: Isi; multi: boolean; onUbah: (v: Isi) => void; emitenKode?: string
}) {
  // Dibuka dari halaman satu emiten: pilihan dibatasi ke data emiten itu saja (laporan, aset, dst); pilihan 'emiten' = emiten itu.
  const q = useDaftar<Rekaman>(target, emitenKode && target !== 'emiten' ? { emiten_kode: emitenKode } : undefined)
  const rows = (q.data ?? []).filter((o) => !(emitenKode && target === 'emiten') || String(o.emiten ?? '').toUpperCase() === emitenKode.toUpperCase())
  const opsi = rows.map((o) => ({ id: Number(o.id), label: labelOpsi(o) }))
  const tunggal = !multi && opsi.length === 1 && Boolean(emitenKode) && target === 'emiten' ? opsi[0].id : null
  const kosong = nilai === null || nilai === '' || nilai === undefined
  useEffect(() => {
    if (tunggal !== null && kosong) onUbah(String(tunggal))
  }, [tunggal, kosong]) // eslint-disable-line react-hooks/exhaustive-deps
  if (q.isPending) return <Spinner teks="Memuat pilihan…" />
  if (q.error) return <ErrorBox error={q.error} />
  if (multi) {
    const dipilih = Array.isArray(nilai) ? nilai : []
    return (
      <select
        multiple
        className={`${INPUT} h-32`}
        value={dipilih.map(String)}
        onChange={(e: ChangeEvent<HTMLSelectElement>) =>
          onUbah(Array.from(e.target.selectedOptions).map((o) => Number(o.value)))}
      >
        {opsi.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}
      </select>
    )
  }
  return (
    <select className={INPUT} value={typeof nilai === 'string' ? nilai : ''} onChange={(e) => onUbah(e.target.value)}>
      <option value="">— pilih —</option>
      {opsi.map((o) => <option key={o.id} value={o.id}>{o.label}</option>)}
    </select>
  )
}

/** Cadangan bila backend tidak mengirim skema (OPTIONS kosong): tebak jenis isian dari data yang ada. */
const LEWAT = new Set(['id', 'created_at', 'updated_at', 'last_update', 'tipe_laporan', 'adalah_keuangan'])
function turunkanSkema(rek: Rekaman | null): Record<string, FieldSchema> {
  const out: Record<string, FieldSchema> = {}
  if (!rek) return out
  for (const [k, v] of Object.entries(rek)) {
    if (LEWAT.has(k) || k.endsWith('_display') || k.endsWith('_detail')) continue
    if (Array.isArray(v)) { if (MULTI.has(k)) out[k] = { type: 'field', label: judulField(k) }; continue }
    if (v !== null && typeof v === 'object') continue
    if (typeof v === 'string' && /\.(png|jpe?g|gif|webp|pdf)$/i.test(v)) continue // berkas: tidak diubah dari sini
    let type = 'string'
    let max_length: number | undefined = 255
    if (typeof v === 'boolean') { type = 'boolean'; max_length = undefined }
    else if (typeof v === 'number') { type = Number.isInteger(v) ? 'integer' : 'decimal'; max_length = undefined }
    else if (typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v)) { type = 'date'; max_length = undefined }
    else if (typeof v === 'string' && /^\d{4}-\d{2}-\d{2}T/.test(v)) { type = 'datetime'; max_length = undefined }
    else if (typeof v === 'string' && (v.length > 100 || v.includes('\n'))) max_length = undefined
    out[k] = { type, max_length, label: judulField(k), required: false }
  }
  return out
}

function awalNilai(nama: string, f: FieldSchema, rek: Rekaman | null): Isi {
  const v = rek ? rek[nama] : undefined
  if (f.type === 'boolean') return v === undefined ? false : Boolean(v)
  if (TIPE_FILE.has(f.type)) return null
  if (MULTI.has(nama)) return Array.isArray(v) ? v.map(Number) : []
  if (v === null || v === undefined) return ''
  if (f.type === 'datetime' && typeof v === 'string') return v.slice(0, 16)
  if (typeof v === 'object') return JSON.stringify(v, null, 2)
  if (f.type === 'decimal' || f.type === 'float') return dariApi(String(v))
  return String(v)
}

export default function ResourceForm({ kunci, idData, onSelesai, onBatal, awal, emitenKode }: {
  kunci: string; idData: string | number | null; onSelesai: () => void; onBatal: () => void
  /** kode emiten yang sedang dibuka: pilihan relasi (laporan, aset, emiten) hanya menampilkan data emiten itu */
  emitenKode?: string
  /** nilai awal untuk formulir tambah (mis. emiten yang sedang dibuka) */
  awal?: Record<string, string>
}) {
  const skema = useSkema(kunci)
  const detail = useDetail(kunci, idData)
  const rekaman: Rekaman | null = detail.data ?? null
  const { simpan } = useSimpan(kunci)
  const [isi, setIsi] = useState<Record<string, Isi>>({})
  const [galatLokal, setGalatLokal] = useState<Record<string, string>>({})
  const edit = idData !== null
  const relasi = RELASI[kunci] ?? {}

  const adaSkema = Object.keys(skema.data ?? {}).length > 0
  const fields = useMemo(() => {
    const sumber = adaSkema ? (skema.data ?? {}) : turunkanSkema(detail.data ?? null)
    return Object.entries(sumber).filter(([, f]) => !f.read_only)
  }, [skema.data, adaSkema, detail.data])

  if (skema.isPending || (edit && detail.isPending)) return <Spinner />
  if (skema.error) return <ErrorBox error={skema.error} />
  if (detail.error) return <ErrorBox error={detail.error} />
  if (!adaSkema && !edit) {
    return (
      <div className="space-y-3">
        <ErrorBox error={new Error('Backend tidak mengirim skema formulir (permintaan OPTIONS ke /api/' + kunci + '/ kosong), jadi formulir tambah belum bisa dibuat.')} />
        <Button type="button" varian="abu" onClick={onBatal}>Kembali</Button>
      </div>
    )
  }

  const nilai = (nama: string, f: FieldSchema): Isi =>
    (nama in isi ? isi[nama] : !edit && awal && nama in awal ? awal[nama] : awalNilai(nama, f, rekaman))
  const set = (nama: string, v: Isi) => setIsi((s) => ({ ...s, [nama]: v }))

  function kirimForm() {
    const galat: Record<string, string> = {}
    const data: Rekaman = {}
    let adaFile = false
    for (const [nama, f] of fields) {
      if (edit && !(nama in isi)) continue // ubah: hanya kirim isian yang diubah (aman dari menimpa data lain)
      const v = nilai(nama, f)
      if (TIPE_FILE.has(f.type)) {
        if (v instanceof File) { data[nama] = v; adaFile = true }
        continue
      }
      if (f.type === 'boolean') { data[nama] = Boolean(v); continue }
      if (Array.isArray(v)) { data[nama] = v; continue }
      const teks = typeof v === 'string' ? v.trim() : ''
      if (teks === '') {
        if (!edit) continue // buat baru: kosong = tidak dikirim (pakai default backend)
        if (f.type === 'string' && !f.required) data[nama] = ''
        else if (!f.required) data[nama] = null
        continue
      }
      if (nama in relasi) data[nama] = Number(teks)
      else if (TIPE_ANGKA.has(f.type)) {
        const h = hitung(teks)
        if (!h.ok) galat[nama] = h.pesan
        else if (f.type === 'integer' && !Number.isInteger(h.nilai)) galat[nama] = 'Harus bilangan bulat.'
        else data[nama] = f.type === 'decimal' ? angkaBaku(h.nilai) : h.nilai
      }
      else if (f.type === 'field') {
        try { data[nama] = JSON.parse(teks) } catch { galat[nama] = 'Format JSON tidak valid.' }
      } else data[nama] = teks
    }
    setGalatLokal(galat)
    if (Object.keys(galat).length > 0) return
    if (edit && Object.keys(data).length === 0) { onSelesai(); return }
    let body: unknown = data
    if (adaFile) {
      const fd = new FormData()
      for (const [k, v] of Object.entries(data)) {
        if (v === null) continue
        if (Array.isArray(v)) v.forEach((x) => fd.append(k, String(x)))
        else if (v instanceof File) fd.append(k, v)
        else fd.append(k, typeof v === 'object' ? JSON.stringify(v) : String(v))
      }
      body = fd
    }
    simpan.mutate({ id: edit ? (idData as string | number) : undefined, data: body }, { onSuccess: onSelesai })
  }

  const galatServer = simpan.error instanceof ApiError ? simpan.error.fields : {}

  return (
    <form
      onSubmit={(e) => { e.preventDefault(); kirimForm() }}
      className="space-y-3"
    >
      {!adaSkema && (
        <p className="rounded-md bg-amber-50 p-2 text-xs text-amber-800">
          Skema formulir dari backend tidak diterima, jadi jenis isian ditebak dari data yang ada (pilihan dropdown bisa tampil sebagai teks biasa).
        </p>
      )}
      {fields.length === 0 && <p className="text-sm text-slate-500">Tidak ada isian yang bisa diubah.</p>}
      <div className="grid gap-3 md:grid-cols-2">
        {fields.map(([nama, f]) => {
          const v = nilai(nama, f)
          const pesan = galatLokal[nama] ?? galatServer[nama]?.join(' ')
          const label = f.label ?? judulField(nama)
          let input
          if (nama in relasi) {
            input = <PilihRelasi target={relasi[nama]} nilai={v} multi={MULTI.has(nama)} onUbah={(x) => set(nama, x)} emitenKode={emitenKode} />
          } else if (f.type === 'boolean') {
            input = <input type="checkbox" checked={v === true} onChange={(e) => set(nama, e.target.checked)} />
          } else if (f.type === 'choice' && f.choices) {
            input = (
              <select className={INPUT} value={typeof v === 'string' ? v : ''} onChange={(e) => set(nama, e.target.value)}>
                <option value="">— pilih —</option>
                {f.choices.map((c) => <option key={String(c.value)} value={String(c.value)}>{c.display_name}</option>)}
              </select>
            )
          } else if (TIPE_FILE.has(f.type)) {
            input = <input type="file" className="text-sm" onChange={(e) => set(nama, e.target.files?.[0] ?? null)} />
          } else if (f.type === 'date') {
            input = <input type="date" className={INPUT} value={typeof v === 'string' ? v : ''} onChange={(e) => set(nama, e.target.value)} />
          } else if (f.type === 'datetime') {
            input = <input type="datetime-local" className={INPUT} value={typeof v === 'string' ? v : ''} onChange={(e) => set(nama, e.target.value)} />
          } else if (TIPE_ANGKA.has(f.type)) {
            input = <AngkaInput value={typeof v === 'string' ? v : ''} bulat={f.type === 'integer'} onChange={(x) => set(nama, x)} />
          } else if (f.type === 'field' || (f.type === 'string' && !f.max_length)) {
            input = <textarea rows={3} className={`${INPUT} font-mono`} value={typeof v === 'string' ? v : ''} onChange={(e) => set(nama, e.target.value)} />
          } else {
            input = <input type="text" maxLength={f.max_length} className={INPUT} value={typeof v === 'string' ? v : ''} onChange={(e) => set(nama, e.target.value)} />
          }
          const lebar = f.type === 'field' || (f.type === 'string' && !f.max_length) ? 'md:col-span-2' : ''
          return (
            <label key={nama} className={`block text-sm ${lebar}`}>
              <span className="mb-1 block font-medium text-slate-700">
                {label}{f.required && <span className="text-rose-600"> *</span>}
              </span>
              {input}
              {f.help_text && <span className="mt-0.5 block text-xs text-slate-400">{f.help_text}</span>}
              {pesan && <span className="mt-0.5 block text-xs text-rose-600">{pesan}</span>}
            </label>
          )
        })}
      </div>
      {simpan.error && <ErrorBox error={simpan.error} />}
      <div className="flex gap-2">
        <Button type="submit" disabled={simpan.isPending}>{simpan.isPending ? 'Menyimpan…' : 'Simpan'}</Button>
        <Button type="button" varian="abu" onClick={onBatal}>Batal</Button>
      </div>
    </form>
  )
}
