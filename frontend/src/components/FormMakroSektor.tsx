import { useMemo, useState, type ReactNode } from 'react'
import { X } from 'lucide-react'
import { useDaftar, useSimpan, useSkema } from '@/hooks/useApi'
import { ApiError } from '@/lib/api'
import { hariIniIso, unikUrut } from '@/lib/format'
import type { Emiten, KlasifikasiDetail, Makro, Sektor } from '@/lib/types'
import { Button, ErrorBox } from './ui'

const INPUT = 'w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-sky-500 focus:outline-none'
type Opsi = { value: string; label: string }

// ------------------------------------------------------------------ potongan formulir

function Isian({ label, wajib, bantuan, galat, lebar, children }: {
  label: string; wajib?: boolean; bantuan?: string; galat?: string[]; lebar?: boolean; children: ReactNode
}) {
  return (
    // div, bukan <label>: label yang membungkus tombol akan "mengklik" tombol pertama saat teksnya diklik
    <div className={`block text-sm ${lebar ? 'md:col-span-2' : ''}`}>
      <span className="mb-1 block font-medium text-slate-700">{label}{wajib && <span className="text-rose-600"> *</span>}</span>
      {children}
      {bantuan && <span className="mt-0.5 block text-xs text-slate-400">{bantuan}</span>}
      {galat && <span className="mt-0.5 block text-xs text-rose-600">{galat.join(' ')}</span>}
    </div>
  )
}

/** Pilihan sedikit (2–5) sebagai deretan tombol: sekali klik, langsung terbaca. */
function Segmen({ opsi, nilai, onUbah, warna }: {
  opsi: Opsi[]; nilai: string; onUbah: (v: string) => void; warna?: (v: string) => string
}) {
  return (
    <div className="flex flex-wrap gap-1">
      {opsi.map((o) => {
        const aktif = o.value === nilai
        return (
          <button key={o.value} type="button" onClick={() => onUbah(o.value)}
            className={`rounded-md border px-2.5 py-1 text-xs ${aktif ? (warna?.(o.value) ?? 'border-sky-600 bg-sky-600 text-white') : 'border-slate-300 bg-white text-slate-600 hover:bg-slate-50'}`}>
            {o.label}
          </button>
        )
      })}
    </div>
  )
}

function Chip({ children, onHapus, warna = 'bg-slate-100 text-slate-700' }: { children: ReactNode; onHapus: () => void; warna?: string }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs ${warna}`}>
      {children}
      <button type="button" onClick={onHapus} aria-label="Hapus" className="opacity-60 hover:opacity-100"><X className="h-3 w-3" /></button>
    </span>
  )
}

/** Emiten diisi dengan mengetik kode (pisah koma/spasi, Enter), bukan memilih dari daftar 1.000 baris. */
function PilihEmiten({ nilai, onUbah }: { nilai: number[]; onUbah: (v: number[]) => void }) {
  const q = useDaftar<Emiten>('emiten')
  const [teks, setTeks] = useState('')
  const [salah, setSalah] = useState<string[]>([])
  const peta = useMemo(() => new Map((q.data ?? []).map((e) => [e.emiten, e])), [q.data])
  const perId = useMemo(() => new Map((q.data ?? []).map((e) => [e.id, e])), [q.data])
  const tambah = () => {
    const kode = teks.toUpperCase().split(/[\s,;]+/).filter(Boolean)
    const ids = kode.map((k) => peta.get(k)?.id).filter((x): x is number => x !== undefined)
    setSalah(kode.filter((k) => !peta.has(k)))
    onUbah([...new Set([...nilai, ...ids])])
    setTeks('')
  }
  return (
    <div className="space-y-1.5">
      <div className="flex gap-2">
        <input value={teks} onChange={(e) => setTeks(e.target.value)} placeholder="Ketik kode, mis. ADRO, PTBA lalu Enter"
          onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); tambah() } }} className={`${INPUT} uppercase placeholder:normal-case`} />
        <Button type="button" varian="abu" onClick={tambah} disabled={!teks.trim()}>Tambah</Button>
      </div>
      {salah.length > 0 && <p className="text-xs text-rose-600">Kode tidak dikenal: {salah.join(', ')}</p>}
      {nilai.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {nilai.map((id) => (
            <Chip key={id} onHapus={() => onUbah(nilai.filter((x) => x !== id))}>
              <b>{perId.get(id)?.emiten ?? `#${id}`}</b>
            </Chip>
          ))}
        </div>
      )}
    </div>
  )
}

/** Ringkas klasifikasi terpilih per "sektor" atau "sektor › sub-sektor" (satu sektor bisa berisi puluhan klasifikasi).
 *  Sektor yang semua sub-sektornya terpilih cukup tampil sebagai satu label. */
export function kelompokSektor(nilai: number[], perId: Map<number, KlasifikasiDetail>, opsi: KlasifikasiDetail[]): [string, number[]][] {
  const dipilih = new Set(nilai)
  const utuh = new Set(unikUrut(opsi.map((k) => k.sektor)).filter((sk) => opsi.filter((k) => k.sektor === sk).every((k) => dipilih.has(k.id))))
  const m = new Map<string, number[]>()
  for (const id of nilai) {
    const k = perId.get(id)
    const kunci = !k ? `#${id}` : utuh.has(k.sektor) || !k.subsektor || k.subsektor === k.sektor ? k.sektor : `${k.sektor} › ${k.subsektor}`
    m.set(kunci, [...(m.get(kunci) ?? []), id])
  }
  return [...m.entries()]
}

/** Pilihan sektor: klasifikasi yang dipakai emiten; bila belum ada emiten berklasifikasi, pakai semua klasifikasi.
 *  Nama sektor/sub-sektor diseragamkan ke IDX-IC Indonesia oleh migrasi 0020 (perintah rapikan_klasifikasi). */
export function useOpsiSektor() {
  const dipakai = useDaftar<KlasifikasiDetail>('klasifikasi', { dipakai: true })
  const semua = useDaftar<KlasifikasiDetail>('klasifikasi')
  const perId = useMemo(() => new Map((semua.data ?? []).map((k) => [k.id, k])), [semua.data])
  // "DELISTING" bukan sektor (penanda emiten yang sudah keluar bursa), jadi tidak ditawarkan
  const opsi = (dipakai.data?.length ? dipakai.data : (semua.data ?? [])).filter((k) => !k.sektor.toUpperCase().includes('DELISTING'))
  return { opsi, perId, memuat: dipakai.isLoading || semua.isLoading }
}

/** Sektor dipilih per sektor / sub-sektor IDX (bukan dari ratusan baris klasifikasi); tersimpan sebagai klasifikasi di bawahnya.
 *  Memilih dari daftar langsung menambahkannya (tanpa tombol Tambah), supaya pilihan tidak hilang saat langsung Simpan. */
function PilihSektor({ nilai, onUbah, warnaChip }: { nilai: number[]; onUbah: (v: number[]) => void; warnaChip?: string }) {
  const { opsi, perId, memuat } = useOpsiSektor()
  const dipilih = new Set(nilai)
  const sektorOpsi = unikUrut(opsi.map((k) => k.sektor))
  const anggota = (sektor: string, sub?: string) => opsi.filter((k) => k.sektor === sektor && (sub === undefined || k.subsektor === sub)).map((k) => k.id)
  const sudah = (ids: number[]) => ids.length > 0 && ids.every((id) => dipilih.has(id))
  const grup = useMemo(() => kelompokSektor(nilai, perId, opsi), [nilai, perId, opsi])
  const pilih = (v: string) => {
    if (!v) return
    const [sektor, sub] = JSON.parse(v) as [string, string | undefined]
    onUbah([...new Set([...nilai, ...anggota(sektor, sub)])])
  }
  return (
    <div className="space-y-1.5">
      <select className={INPUT} value="" onChange={(e) => pilih(e.target.value)} disabled={memuat || sektorOpsi.length === 0}>
        <option value="">{memuat ? 'Memuat sektor…' : sektorOpsi.length ? '+ Pilih sektor / sub-sektor…' : 'Belum ada data klasifikasi sektor'}</option>
        {sektorOpsi.map((sk) => {
          const subs = unikUrut(opsi.filter((k) => k.sektor === sk).map((k) => k.subsektor))
          return (
            <optgroup key={sk} label={sk}>
              <option value={JSON.stringify([sk])} disabled={sudah(anggota(sk))}>{sk}{subs.length > 1 ? ' (semua sub-sektor)' : ''}</option>
              {subs.length > 1 && subs.map((sub) => (
                <option key={sub} value={JSON.stringify([sk, sub])} disabled={sudah(anggota(sk, sub))}>&nbsp;&nbsp;{sub}</option>
              ))}
            </optgroup>
          )
        })}
      </select>
      {grup.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {grup.map(([label, ids]) => (
            <Chip key={label} warna={warnaChip} onHapus={() => onUbah(nilai.filter((x) => !ids.includes(x)))}>{label}</Chip>
          ))}
        </div>
      )}
    </div>
  )
}

function opsiDari(skema: ReturnType<typeof useSkema>['data'], nama: string): Opsi[] {
  return (skema?.[nama]?.choices ?? []).map((c) => ({ value: String(c.value), label: c.display_name }))
}

const ringkasLabel = (o: Opsi[]) => o.map((x) => ({ ...x, label: x.label.replace(/\s*\(.*\)$/, '') }))

function Tombol({ simpan, onBatal }: { simpan: { isPending: boolean; error: unknown }; onBatal: () => void }) {
  return (
    <>
      {simpan.error != null && <ErrorBox error={simpan.error} />}
      <div className="flex gap-2">
        <Button type="submit" disabled={simpan.isPending}>{simpan.isPending ? 'Menyimpan…' : 'Simpan'}</Button>
        <Button type="button" varian="abu" onClick={onBatal}>Batal</Button>
      </div>
    </>
  )
}

// ------------------------------------------------------------------ peristiwa makro

const WARNA_DAMPAK: Record<string, string> = {
  LOW: 'border-slate-500 bg-slate-500 text-white', MEDIUM: 'border-amber-500 bg-amber-500 text-white', HIGH: 'border-rose-600 bg-rose-600 text-white',
}

/** Formulir peristiwa makro yang ringkas: inti di atas, dampak berlapis opsional, sektor & emiten dipilih dengan cepat. */
export function FormPeristiwaMakro({ rekaman, onSelesai, onBatal }: { rekaman?: Makro | null; onSelesai: () => void; onBatal: () => void }) {
  const skema = useSkema('makro')
  const { simpan } = useSimpan('makro')
  const r = rekaman
  const [d, setD] = useState({
    judul_peristiwa: r?.judul_peristiwa ?? '', tanggal_peristiwa: r?.tanggal_peristiwa ?? hariIniIso(),
    kategori: r?.kategori ?? 'MONETER', tingkat_dampak: r?.tingkat_dampak ?? 'MEDIUM', horizon_waktu: r?.horizon_waktu ?? 'MEDIUM',
    status: r?.status ?? 'AKTIF', narasi_utama: r?.narasi_utama ?? '',
    dampak_level_1: r?.dampak_level_1 ?? '', dampak_level_2: r?.dampak_level_2 ?? '', dampak_level_3: r?.dampak_level_3 ?? '',
    url_sumber: r?.url_sumber ?? '',
  })
  const [untung, setUntung] = useState<number[]>(r?.sektor_diuntungkan ?? [])
  const [rugi, setRugi] = useState<number[]>(r?.sektor_dirugikan ?? [])
  const [emiten, setEmiten] = useState<number[]>(r?.emiten_terkait ?? [])
  const [berlapis, setBerlapis] = useState(Boolean(r?.dampak_level_1 || r?.dampak_level_2 || r?.dampak_level_3))
  const set = (k: keyof typeof d) => (v: string) => setD((x) => ({ ...x, [k]: v }))
  const galat = simpan.error instanceof ApiError ? simpan.error.fields : {}
  const s = skema.data

  const kirimForm = () => simpan.mutate(
    { id: r?.id, data: { ...d, url_sumber: d.url_sumber.trim() || null, sektor_diuntungkan: untung, sektor_dirugikan: rugi, emiten_terkait: emiten } },
    { onSuccess: onSelesai },
  )

  return (
    <form onSubmit={(e) => { e.preventDefault(); kirimForm() }} className="space-y-4">
      <div className="grid gap-3 md:grid-cols-[1fr_11rem]">
        <Isian label="Peristiwa" wajib galat={galat.judul_peristiwa}>
          <input className={INPUT} value={d.judul_peristiwa} onChange={(e) => set('judul_peristiwa')(e.target.value)} placeholder="mis. BI menurunkan suku bunga 25 bps" required />
        </Isian>
        <Isian label="Tanggal" galat={galat.tanggal_peristiwa}>
          <input type="date" className={INPUT} value={d.tanggal_peristiwa} onChange={(e) => set('tanggal_peristiwa')(e.target.value)} />
        </Isian>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        <Isian label="Kategori"><Segmen opsi={ringkasLabel(opsiDari(s, 'kategori'))} nilai={d.kategori} onUbah={set('kategori')} /></Isian>
        <Isian label="Tingkat dampak"><Segmen opsi={opsiDari(s, 'tingkat_dampak')} nilai={d.tingkat_dampak} onUbah={set('tingkat_dampak')} warna={(v) => WARNA_DAMPAK[v]} /></Isian>
        <Isian label="Horizon waktu"><Segmen opsi={ringkasLabel(opsiDari(s, 'horizon_waktu'))} nilai={d.horizon_waktu} onUbah={set('horizon_waktu')} /></Isian>
        <Isian label="Status"><Segmen opsi={ringkasLabel(opsiDari(s, 'status'))} nilai={d.status} onUbah={set('status')} /></Isian>
      </div>
      <Isian label="Apa yang terjadi & kenapa penting" wajib galat={galat.narasi_utama}>
        <textarea rows={4} className={INPUT} value={d.narasi_utama} onChange={(e) => set('narasi_utama')(e.target.value)} required
          placeholder="Ringkas saja: fakta utama, angka penting, dan alasan pasar peduli." />
      </Isian>
      <div>
        <button type="button" onClick={() => setBerlapis(!berlapis)} className="text-sm font-medium text-sky-700 hover:underline">
          {berlapis ? '− Sembunyikan' : '+ Tambah'} rantai dampak (global → Indonesia → bisnis) <span className="font-normal text-slate-400">opsional</span>
        </button>
        {berlapis && (
          <div className="mt-2 grid gap-3 md:grid-cols-3">
            <Isian label="1. Global / makro" galat={galat.dampak_level_1}>
              <textarea rows={3} className={INPUT} value={d.dampak_level_1} onChange={(e) => set('dampak_level_1')(e.target.value)} />
            </Isian>
            <Isian label="2. Pasar Indonesia" galat={galat.dampak_level_2}>
              <textarea rows={3} className={INPUT} value={d.dampak_level_2} onChange={(e) => set('dampak_level_2')(e.target.value)} />
            </Isian>
            <Isian label="3. Bisnis / sektor riil" galat={galat.dampak_level_3}>
              <textarea rows={3} className={INPUT} value={d.dampak_level_3} onChange={(e) => set('dampak_level_3')(e.target.value)} />
            </Isian>
          </div>
        )}
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        <Isian label="Sektor diuntungkan"><PilihSektor nilai={untung} onUbah={setUntung} warnaChip="bg-emerald-100 text-emerald-800" /></Isian>
        <Isian label="Sektor dirugikan"><PilihSektor nilai={rugi} onUbah={setRugi} warnaChip="bg-rose-100 text-rose-800" /></Isian>
        <Isian label="Emiten terkait"><PilihEmiten nilai={emiten} onUbah={setEmiten} /></Isian>
        <Isian label="Sumber (URL)" galat={galat.url_sumber}>
          <input type="url" className={INPUT} value={d.url_sumber} onChange={(e) => set('url_sumber')(e.target.value)} placeholder="https://…" />
        </Isian>
      </div>
      <Tombol simpan={simpan} onBatal={onBatal} />
    </form>
  )
}

// ------------------------------------------------------------------ analisis sektor

const WARNA_OUTLOOK: Record<string, string> = {
  OVERWEIGHT: 'border-emerald-600 bg-emerald-600 text-white', NEUTRAL: 'border-slate-500 bg-slate-500 text-white', UNDERWEIGHT: 'border-rose-600 bg-rose-600 text-white',
}

export function FormAnalisisSektor({ rekaman, onSelesai, onBatal }: { rekaman?: Sektor | null; onSelesai: () => void; onBatal: () => void }) {
  const skema = useSkema('sektor')
  const makro = useDaftar<Makro>('makro', { ordering: '-tanggal_peristiwa' })
  const { simpan } = useSimpan('sektor')
  const r = rekaman
  const [d, setD] = useState({
    nama_sektor: r?.nama_sektor ?? '', tanggal_analisis: r?.tanggal_analisis ?? hariIniIso(),
    fase_siklus: r?.fase_siklus ?? 'MID', outlook: r?.outlook ?? 'NEUTRAL',
    katalis_positif: r?.katalis_positif ?? '', katalis_negatif: r?.katalis_negatif ?? '', kesimpulan: r?.kesimpulan ?? '',
  })
  const [klas, setKlas] = useState<number[]>(r?.klasifikasi_idx ?? [])
  const [picks, setPicks] = useState<number[]>(r?.top_picks ?? [])
  const [peristiwa, setPeristiwa] = useState<number[]>(r?.peristiwa_makro ?? [])
  const set = (k: keyof typeof d) => (v: string) => setD((x) => ({ ...x, [k]: v }))
  const galat = simpan.error instanceof ApiError ? simpan.error.fields : {}
  const s = skema.data
  // peristiwa aktif + yang sudah terpilih (walau sudah selesai)
  const daftarMakro = (makro.data ?? []).filter((m) => m.status === 'AKTIF' || peristiwa.includes(m.id))

  const kirimForm = () => simpan.mutate(
    { id: r?.id, data: { ...d, klasifikasi_idx: klas, top_picks: picks, peristiwa_makro: peristiwa } },
    { onSuccess: onSelesai },
  )

  return (
    <form onSubmit={(e) => { e.preventDefault(); kirimForm() }} className="space-y-4">
      <div className="grid gap-3 md:grid-cols-[1fr_11rem]">
        <Isian label="Sektor / tema" wajib galat={galat.nama_sektor}>
          <input className={INPUT} value={d.nama_sektor} onChange={(e) => set('nama_sektor')(e.target.value)} placeholder="mis. Batubara, Perbankan, Hilirisasi nikel" required />
        </Isian>
        <Isian label="Tanggal" galat={galat.tanggal_analisis}>
          <input type="date" className={INPUT} value={d.tanggal_analisis} onChange={(e) => set('tanggal_analisis')(e.target.value)} />
        </Isian>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        <Isian label="Fase siklus"><Segmen opsi={ringkasLabel(opsiDari(s, 'fase_siklus'))} nilai={d.fase_siklus} onUbah={set('fase_siklus')} /></Isian>
        <Isian label="Outlook"><Segmen opsi={opsiDari(s, 'outlook')} nilai={d.outlook} onUbah={set('outlook')} warna={(v) => WARNA_OUTLOOK[v]} /></Isian>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        <Isian label="Pendorong (tailwinds)" galat={galat.katalis_positif}>
          <textarea rows={4} className={INPUT} value={d.katalis_positif} onChange={(e) => set('katalis_positif')(e.target.value)} placeholder="Satu poin per baris" />
        </Isian>
        <Isian label="Penghambat (headwinds)" galat={galat.katalis_negatif}>
          <textarea rows={4} className={INPUT} value={d.katalis_negatif} onChange={(e) => set('katalis_negatif')(e.target.value)} placeholder="Satu poin per baris" />
        </Isian>
      </div>
      <Isian label="Kesimpulan" wajib galat={galat.kesimpulan}>
        <textarea rows={3} className={INPUT} value={d.kesimpulan} onChange={(e) => set('kesimpulan')(e.target.value)} required />
      </Isian>
      <div className="grid gap-3 md:grid-cols-2">
        <Isian label="Klasifikasi IDX terkait" bantuan="Opsional; menghubungkan analisis ke emiten di sektor itu."><PilihSektor nilai={klas} onUbah={setKlas} /></Isian>
        <Isian label="Saham pilihan (top picks)"><PilihEmiten nilai={picks} onUbah={setPicks} /></Isian>
      </div>
      {daftarMakro.length > 0 && (
        <Isian label="Peristiwa makro terkait" lebar>
          <div className="flex flex-wrap gap-x-4 gap-y-1">
            {daftarMakro.map((m) => (
              <label key={m.id} className="inline-flex items-center gap-1.5 text-sm text-slate-700">
                <input type="checkbox" checked={peristiwa.includes(m.id)}
                  onChange={(e) => setPeristiwa((p) => (e.target.checked ? [...p, m.id] : p.filter((x) => x !== m.id)))} />
                {m.judul_peristiwa}
              </label>
            ))}
          </div>
        </Isian>
      )}
      <Tombol simpan={simpan} onBatal={onBatal} />
    </form>
  )
}
