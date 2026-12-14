import { useEffect, useMemo, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useDaftar, useDetail } from '@/hooks/useApi'
import { get, kirim } from '@/lib/api'
import { Badge, Card, Empty, Muat, Spinner } from '@/components/ui'
import { angka } from '@/lib/format'
import type { CatatanLaporan, CatatanLaporanDetail, DokumenPdf, HalamanDokumen, TemuanAI } from '@/lib/types'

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

/** Temuan AI/sorotan per nomor catatan (sumber berformat 'Catatan 39 · Judul'). */
function useTemuanPerCatatan(dokId: number) {
  const q = useDaftar<TemuanAI>('temuan-ai', { dokumen: dokId })
  return useMemo(() => {
    const m = new Map<number, TemuanAI[]>()
    for (const t of q.data ?? []) {
      const n = /^Catatan (\d+) ·/.exec(t.sumber)?.[1]
      if (n) m.set(Number(n), [...(m.get(Number(n)) ?? []), t])
    }
    return m
  }, [q.data])
}

function KotakTemuan({ items }: { items: TemuanAI[] }) {
  if (items.length === 0) return null
  return (
    <div className="rounded border border-amber-200 bg-amber-50/60 p-2.5 text-xs">
      <div className="mb-1 font-semibold text-amber-800">Rangkuman & sorotan AI</div>
      <ul className="space-y-1.5">
        {items.map((t) => (
          <li key={t.id}>
            <span className="text-slate-800">{t.pernyataan}</span>
            <span className="ml-1.5 text-slate-400">({t.topik_display} · hlm {t.halaman}{t.model === 'kode' ? ' · dihitung program' : ''})</span>
            <div className="border-l-2 border-amber-300 pl-2 italic text-slate-500">“{t.kutipan}”</div>
          </li>
        ))}
      </ul>
    </div>
  )
}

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

function DetailCatatan({ id, temuan = [] }: { id: number; temuan?: TemuanAI[] }) {
  const q = useDetail('catatan-laporan', id)
  const d = q.data as unknown as CatatanLaporanDetail | undefined
  if (q.isPending) return <Spinner />
  if (!d) return <Empty teks="Gagal memuat catatan." />
  const baris = d.baris_angka ?? []
  return (
    <div className="space-y-3 border-t border-slate-100 bg-white p-3">
      <KotakTemuan items={temuan} />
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
  const temuan = useTemuanPerCatatan(dok.id)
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
                    {buka !== c.id && (() => {
                      const r = temuan.get(c.nomor)?.find((t) => t.topik === 'ringkasan')
                      if (r) return <span className="mt-0.5 block truncate text-xs text-slate-600"><span className="mr-1 text-amber-500">★</span>{r.pernyataan}</span>
                      return c.cuplikan ? <span className="mt-0.5 block truncate text-xs text-slate-500">{c.cuplikan}</span> : null
                    })()}
                  </span>
                  <span className="flex shrink-0 flex-col items-end gap-1">
                    {(temuan.get(c.nomor)?.some((t) => t.topik !== 'ringkasan') ?? false) && <Badge warna="kuning">★ sorotan</Badge>}
                    {c.kategori && <Badge warna={c.penting ? 'biru' : 'abu'}>{LABEL_KATEGORI(c.kategori)}</Badge>}
                    <span className="text-xs text-slate-400">hlm {c.halaman_awal}{c.halaman_akhir !== c.halaman_awal ? `–${c.halaman_akhir}` : ''}{c.jumlah_baris_angka ? ` · ${c.jumlah_baris_angka} baris angka` : ''}</span>
                  </span>
                </button>
                {buka === c.id && <DetailCatatan id={c.id} temuan={temuan.get(c.nomor) ?? []} />}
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
                    <span className="min-w-0 flex-1 truncate text-xs text-slate-600">{h.cuplikan || <i className="text-amber-700">(halaman gambar tanpa teks — pasang OCR lalu impor ulang dengan --ulang)</i>}</span>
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

interface StatusAnalisis { status: 'kosong' | 'berjalan' | 'selesai' | 'gagal'; log: string; galat?: string }

/** Tombol menjalankan analisis AI lokal (Ollama) untuk dokumen terpilih; memantau progres lewat log. */
function TombolAnalisis({ dok }: { dok: DokumenPdf }) {
  const qc = useQueryClient()
  const [ulang, setUlang] = useState(dok.jumlah_temuan > 0)
  const [galat, setGalat] = useState('')
  const st = useQuery({
    queryKey: ['status-analisis', dok.id],
    queryFn: () => get<StatusAnalisis>(`/dokumen-pdf/${dok.id}/status-analisis/`),
    refetchInterval: (q) => (q.state.data?.status === 'berjalan' ? 2000 : false),
  })
  const berjalan = st.data?.status === 'berjalan'
  const mulai = async () => {
    setGalat('')
    try {
      await kirim('post', `/dokumen-pdf/${dok.id}/analisis/`, { ulang })
      void st.refetch()
    } catch (e) {
      setGalat(e instanceof Error ? e.message : 'Gagal memulai analisis.')
    }
  }
  const selesai = st.data?.status === 'selesai' || st.data?.status === 'gagal'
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
          {berjalan ? 'Menganalisis…' : 'Jalankan analisis AI'}
        </button>
        <label className="flex items-center gap-1 text-xs text-slate-600">
          <input type="checkbox" checked={ulang} onChange={(e) => setUlang(e.target.checked)} /> Ganti hasil lama
        </label>
        {berjalan && <span className="text-xs text-slate-500">Bisa beberapa menit; Ollama harus berjalan. Halaman boleh ditinggal.</span>}
        {selesai && st.data?.status === 'selesai' && <Badge warna="hijau">Selesai</Badge>}
        {selesai && st.data?.status === 'gagal' && <Badge warna="merah">Gagal</Badge>}
      </div>
      {galat && <p className="mt-2 text-xs text-rose-600">{galat}</p>}
      {st.data?.log ? (
        <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap rounded bg-white p-2 font-mono text-[11px] text-slate-700">{st.data.log}</pre>
      ) : null}
    </div>
  )
}

const URUTAN_SOROTAN = ['Perubahan angka signifikan', 'Pelanggan utama (>=10% pendapatan)', 'Perubahan kebijakan & metode pencatatan']
const SOROTAN = new Set(URUTAN_SOROTAN)
const nomorCatatan = (t: TemuanAI) => Number(/Catatan (\d+)/.exec(t.sumber)?.[1] ?? 9999)

function TemuanPanel({ dok }: { dok: DokumenPdf }) {
  const q = useDaftar<TemuanAI>('temuan-ai', { dokumen: dok.id })
  const [cari, setCari] = useState('')
  const [tersalin, setTersalin] = useState(false)
  const kelompok = useMemo(() => {
    const m = new Map<string, TemuanAI[]>()
    const kata = cari.trim().toLowerCase()
    for (const t of (q.data ?? []).filter((x) => !kata || `${x.pernyataan} ${x.kutipan} ${x.sumber}`.toLowerCase().includes(kata))) m.set(t.topik_display, [...(m.get(t.topik_display) ?? []), t])
    const rank = (j: string) => (SOROTAN.has(j) ? URUTAN_SOROTAN.indexOf(j) : j === 'Rangkuman per catatan' ? 99 : 10)
    return Array.from(m.entries())
      .map(([j, items]): [string, TemuanAI[]] => [j, items.some((t) => /Catatan \d+/.test(t.sumber)) ? [...items].sort((a, b) => nomorCatatan(a) - nomorCatatan(b)) : items])
      .sort((a, b) => rank(a[0]) - rank(b[0]))
  }, [q.data, cari])
  const salin = async () => {
    const teks = kelompok.map(([j, items]) => `## ${j}\n` + items.map((t) => `- ${t.pernyataan} (hlm ${t.halaman}${t.sumber ? `, ${t.sumber}` : ''})`).join('\n')).join('\n\n')
    try { await navigator.clipboard.writeText(`# Temuan ${dok.emiten_kode} ${namaDok(dok)}\n\n${teks}`); setTersalin(true); setTimeout(() => setTersalin(false), 2000) } catch { /* clipboard tidak tersedia */ }
  }
  return (
    <div className="space-y-3">
      <TombolAnalisis dok={dok} />
      <p className="text-xs text-slate-500">
        Temuan AI lokal. Setiap temuan hanya tampil bila kutipannya ada <b>harfiah</b> di dokumen dan semua angkanya ada di teks sumber
        (diperiksa oleh program, bukan oleh model). <b>Sorotan</b> (perubahan angka, pelanggan utama) dihitung langsung dari tabel catatan tanpa AI;
        pada perubahan angka, bandingkan kolom pertama dengan kedua sesuai judul kolom di dokumen. Jalankan <code className="rounded bg-slate-100 px-1">python manage.py analisis_ai --kode {dok.emiten_kode}</code> untuk membuat/menyegarkan.
      </p>
      {(q.data?.length ?? 0) > 0 && (
        <div className="flex flex-wrap items-center gap-2 text-sm">
          <input value={cari} onChange={(e) => setCari(e.target.value)} placeholder="Cari di temuan…" className="w-64 rounded border border-slate-300 px-2 py-1" />
          <button onClick={() => void salin()} className="rounded border border-slate-300 px-2 py-1 text-xs text-slate-600 hover:bg-slate-50">{tersalin ? 'Tersalin ✓' : 'Salin sebagai teks'}</button>
          <span className="text-xs text-slate-400">{kelompok.reduce((n, [, i]) => n + i.length, 0)} dari {q.data?.length} temuan</span>
        </div>
      )}
      <Muat q={q} kosong="Belum ada temuan AI untuk dokumen ini.">
        {() => (
          <div className="space-y-4">
            {kelompok.map(([judul, items]) => (
              <details key={judul} open={SOROTAN.has(judul) || Boolean(cari.trim())}>
                <summary className="mb-1 cursor-pointer select-none text-sm font-semibold text-slate-700">
                  {SOROTAN.has(judul) && <span className="mr-1 text-amber-500">★</span>}{judul} <span className="font-normal text-slate-400">({items.length})</span>
                </summary>
                <ul className="space-y-2">
                  {items.map((t) => (
                    <li key={t.id} className="rounded border border-slate-200 p-2.5 text-sm">
                      <div className="text-slate-800">{t.pernyataan}</div>
                      <blockquote className="mt-1 border-l-2 border-sky-300 pl-2 text-xs italic text-slate-500">“{t.kutipan}”</blockquote>
                      <div className="mt-1 flex flex-wrap items-center gap-1.5 text-xs text-slate-400">
                        <Badge warna={t.model === 'kode' ? 'biru' : 'hijau'}>{t.model === 'kode' ? 'Dihitung program' : 'Terverifikasi'}</Badge>
                        <span>hlm {t.halaman}</span>
                        {t.sumber && <span>· {t.sumber}</span>}
                        {t.angka.length > 0 && <span>· angka: {t.angka.join(', ')}</span>}
                      </div>
                    </li>
                  ))}
                </ul>
              </details>
            ))}
          </div>
        )}
      </Muat>
    </div>
  )
}

type Bagian = 'catatan' | 'halaman' | 'ai'

/** Dokumen PDF emiten: catatan atas laporan keuangan, halaman laporan tahunan, surat penjelasan, dan temuan AI lokal yang terverifikasi. */
export default function CatatanPdfPanel({ kode }: { kode: string }) {
  const q = useDaftar<DokumenPdf>('dokumen-pdf', { emiten_kode: kode })
  const [pilih, setPilih] = useState<number | null>(null)
  const [bagian, setBagian] = useState<Bagian | null>(null)
  const docs = useMemo(() => [...(q.data ?? [])].sort((a, b) => (b.tahun ?? 0) - (a.tahun ?? 0) || String(b.tanggal_periode ?? '').localeCompare(String(a.tanggal_periode ?? '')) || a.jenis.localeCompare(b.jenis)), [q.data])
  const dok = docs.find((d) => d.id === pilih) ?? docs[0]
  const bagianAktif: Bagian = bagian ?? (dok?.jenis === 'laporan_keuangan' ? 'catatan' : 'halaman')
  return (
    <Card judul="Catatan laporan keuangan, laporan tahunan & dokumen PDF">
      <Muat q={q} kosong="Belum ada PDF yang diimpor untuk emiten ini. Letakkan PDF di folder 'file import/file lk pdf' atau 'file import/file annual report/KODE', lalu jalankan Impor Data.">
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
            <div className="flex gap-1.5 border-b border-slate-200 text-sm">
              {([
                ...(dok.jenis === 'laporan_keuangan' ? [['catatan', 'Catatan']] : []),
                ['halaman', dok.jenis === 'laporan_keuangan' ? 'Semua halaman' : 'Halaman'],
                ['ai', `Temuan AI (${dok.jumlah_temuan})`],
              ] as [Bagian, string][]).map(([id, label]) => (
                <button key={id} onClick={() => setBagian(id)}
                  className={`-mb-px border-b-2 px-3 py-1.5 ${bagianAktif === id ? 'border-sky-600 font-medium text-sky-700' : 'border-transparent text-slate-500 hover:text-slate-700'}`}>
                  {label}
                </button>
              ))}
            </div>
            {bagianAktif === 'catatan' && dok.jenis === 'laporan_keuangan' && <DaftarCatatan dok={dok} />}
            {bagianAktif === 'halaman' && <DaftarHalaman dok={dok} />}
            {bagianAktif === 'ai' && <TemuanPanel dok={dok} />}
          </div>
        )}
      </Muat>
    </Card>
  )
}
