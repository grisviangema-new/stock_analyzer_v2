import { useMemo, useRef, useState } from 'react'
import { useRingkasanMakro, useSeriMakro, useSimpan } from '@/hooks/useApi'
import LineChart from '@/components/LineChart'
import Sparkline from '@/components/Sparkline'
import AngkaInput from '@/components/AngkaInput'
import { Badge, Button, Card, Empty, ErrorBox, Muat } from '@/components/ui'
import { angka, bulanTahun, hariIniIso, tanggal } from '@/lib/format'
import { href } from '@/lib/router'
import { ApiError } from '@/lib/api'
import { angkaBaku, dariApi, hitung } from '@/lib/hitung'
import { sumberManual } from '@/lib/sumberManual'
import type { IndikatorRingkas, NilaiMakro, PerubahanMakro } from '@/lib/types'

export function formatNilai(v: number | null, satuan: string): string {
  if (v === null) return '—'
  if (satuan === '%') return `${angka(v, 2)}%`
  return `${angka(v, Math.abs(v) < 10 ? 4 : 2)}${satuan ? ` ${satuan}` : ''}`
}

/** Yield/suku bunga: selisih dalam poin persen; lainnya: persen perubahan. */
export function formatUbah(p: PerubahanMakro | null | undefined, satuan: string): string {
  if (!p) return '—'
  const x = satuan === '%' ? p.selisih : p.persen
  if (x === null || x === undefined) return '—'
  const tanda = x > 0 ? '▲ +' : x < 0 ? '▼ ' : ''
  return satuan === '%' ? `${tanda}${angka(x, 2)} pt` : `${tanda}${angka(x, 1)}%`
}

function KartuIndikator({ d, dipilih, onPilih }: { d: IndikatorRingkas; dipilih: boolean; onPilih: () => void }) {
  const nilaiSeri = d.seri.map((s) => s.nilai).filter((v): v is number => v !== null && v !== undefined)
  const naik = nilaiSeri.length > 1 ? (nilaiSeri[nilaiSeri.length - 1] === nilaiSeri[0] ? null : nilaiSeri[nilaiSeri.length - 1] > nilaiSeri[0]) : null
  return (
    <button
      onClick={onPilih}
      className={`flex flex-col justify-start rounded-lg border bg-white p-3 text-left shadow-sm transition hover:border-sky-400 ${dipilih ? 'border-sky-500 ring-1 ring-sky-300' : 'border-slate-200'}`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="truncate text-sm font-semibold text-slate-800">{d.nama}</div>
          <div className="text-xs text-slate-400">{d.kode}</div>
        </div>
        {d.ada_data && d.usang && <Badge warna="kuning">Usang</Badge>}
      </div>
      {d.ada_data ? (
        <>
          <div className="mt-1 text-xl font-bold tabular-nums">{formatNilai(d.nilai, d.satuan)}</div>
          <div className="text-xs text-slate-500">per {tanggal(d.tanggal_data)}</div>
          <div className="mt-2"><Sparkline nilai={nilaiSeri} naik={naik} /></div>
          <div className="flex flex-wrap justify-between gap-x-2 text-[10px] text-slate-400">
            <span>{nilaiSeri.length} {d.frekuensi_asli === 'BULANAN' ? 'data bulanan' : 'minggu'} terakhir</span>
            {nilaiSeri.length > 1 && <span>rentang {formatNilai(Math.min(...nilaiSeri), d.satuan)} – {formatNilai(Math.max(...nilaiSeri), d.satuan)}</span>}
          </div>
          <div className="mt-2 grid grid-cols-3 gap-1 border-t border-slate-100 pt-2 text-[11px]">
            {([['4w', '1 bulan'], ['13w', '3 bulan'], ['52w', '1 tahun']] as const).map(([k, l]) => {
              const x = d.perubahan[k]
              const v = d.satuan === '%' ? x?.selisih : x?.persen
              const warna = v === null || v === undefined ? 'text-slate-400' : v > 0 ? 'text-emerald-600' : v < 0 ? 'text-rose-600' : 'text-slate-500'
              return (
                <div key={k}>
                  <div className="text-slate-400">{l}</div>
                  <div className={`font-medium tabular-nums ${warna}`}>{v === null || v === undefined ? 'belum cukup data' : formatUbah(x, d.satuan)}</div>
                </div>
              )
            })}
          </div>
        </>
      ) : (
        <div className="mt-3 text-sm text-slate-400">
          {d.sumber === 'MANUAL' ? 'Belum ada nilai. Isi lewat Data Manual.' : 'Belum ada data. Jalankan sinkron_makro.'}
        </div>
      )}
      {d.status_sinkron === 'GAGAL' && <div className="mt-2 text-xs text-rose-600">Sinkron gagal: {d.pesan_sinkron}</div>}
    </button>
  )
}



/** Senin pada minggu yang memuat tanggal (YYYY-MM-DD), sama dengan aturan backend. */
function seninDari(tgl: string): string {
  const d = new Date(`${tgl}T00:00:00`)
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7))
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

/** Input / koreksi nilai manual langsung dari halaman grafik. Satu nilai per minggu: tanggal di minggu yang sudah terisi = mengubah nilai itu. */
function SumberDataManual({ kode }: { kode: string }) {
  const p = sumberManual(kode)
  if (!p) return null
  return (
    <div className="rounded-md border border-slate-200 bg-white p-2.5">
      <div className="text-xs font-semibold text-slate-600">Sumber data untuk isi manual</div>
      {p.saran && <p className="mt-0.5 text-xs text-slate-500">{p.saran}</p>}
      <ul className="mt-1.5 space-y-1 text-sm">
        {p.sumber.map((s) => (
          <li key={s.url}>
            <a href={s.url} target="_blank" rel="noreferrer" className="text-sky-700 hover:underline">{s.nama}</a>
            {s.catatan && <span className="text-xs text-slate-400"> · {s.catatan}</span>}
          </li>
        ))}
      </ul>
    </div>
  )
}

function InputManual({ d, rows }: { d: IndikatorRingkas; rows: NilaiMakro[] }) {
  const { simpan, hapus } = useSimpan('nilai-makro')
  const manual = d.sumber === 'MANUAL'
  const [buka, setBuka] = useState(manual)
  const [tgl, setTgl] = useState(hariIniIso())
  const [nilai, setNilai] = useState('')
  const [catatan, setCatatan] = useState('')
  const [info, setInfo] = useState<string | null>(null)

  const ada = rows.find((r) => r.minggu_mulai === seninDari(tgl)) ?? null
  const h = nilai.trim() === '' ? null : hitung(nilai)
  const bisa = h?.ok === true && tgl !== '' && !simpan.isPending

  function pilihBaris(r: NilaiMakro) {
    setTgl(r.tanggal_data); setNilai(dariApi(r.nilai)); setCatatan(r.catatan); setInfo(null); setBuka(true)
  }
  function kirimNilai() {
    if (h?.ok !== true) return
    setInfo(null)
    simpan.mutate(
      { id: ada?.id, data: { indikator: d.id, tanggal_data: tgl, nilai: angkaBaku(h.nilai), catatan } },
      { onSuccess: () => { setInfo(ada ? 'Nilai minggu itu diperbarui.' : 'Nilai tersimpan.'); setNilai(''); setCatatan('') } },
    )
  }
  const galat = simpan.error instanceof ApiError ? simpan.error : null
  const terbaru = [...rows].reverse().slice(0, 6)

  return (
    <div className="mt-4 rounded-md border border-slate-200 bg-slate-50 p-3">
      <div className="flex items-center justify-between gap-2">
        <div className="text-sm font-semibold text-slate-700">{manual ? 'Input nilai manual' : 'Koreksi / isi nilai manual'}</div>
        {!manual && <Button varian="abu" onClick={() => setBuka(!buka)}>{buka ? 'Tutup' : 'Buka form'}</Button>}
      </div>
      {!manual && !buka && <p className="mt-1 text-xs text-slate-500">Data indikator ini otomatis dari {d.sumber}. Nilai yang Anda isi di sini menggantikan nilai otomatis minggu itu dan tidak ditimpa sinkronisasi berikutnya.</p>}
      {buka && (
        <div className="mt-2 space-y-3">
          <div className="grid gap-3 sm:grid-cols-[11rem_1fr_1fr]">
            <label className="text-xs text-slate-600">Tanggal data
              <input type="date" value={tgl} max={hariIniIso()} onChange={(e) => { setTgl(e.target.value); setInfo(null) }}
                className="mt-1 w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm" />
            </label>
            <label className="text-xs text-slate-600">Nilai{d.satuan ? ` (${d.satuan})` : ''}
              <div className="mt-1"><AngkaInput value={nilai} onChange={setNilai} /></div>
            </label>
            <label className="text-xs text-slate-600">Catatan (opsional)
              <input value={catatan} maxLength={255} onChange={(e) => setCatatan(e.target.value)} placeholder="mis. rilis BPS Okt 2026"
                className="mt-1 w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm" />
            </label>
          </div>
          <SumberDataManual kode={d.kode} />
          {ada && <p className="text-xs text-amber-700">Minggu ini sudah punya nilai ({dariApi(ada.nilai)}). Menyimpan akan <b>mengubahnya</b>.</p>}
          <div className="flex flex-wrap items-center gap-2">
            <Button disabled={!bisa} onClick={kirimNilai}>{simpan.isPending ? 'Menyimpan…' : ada ? 'Perbarui nilai' : 'Simpan nilai'}</Button>
            {info && <span className="text-xs text-emerald-700">{info}</span>}
          </div>
          {simpan.isError && <ErrorBox error={simpan.error} />}
          {galat && Object.entries(galat.fields).map(([k, v]) => <p key={k} className="text-xs text-rose-600">{k}: {v.join(' ')}</p>)}
        </div>
      )}
      {terbaru.length > 0 && (
        <div className="mt-3">
          <div className="mb-1 text-xs text-slate-500">Nilai terbaru (klik “Ubah” untuk mengisi form)</div>
          <table className="w-full text-sm">
            <tbody>
              {terbaru.map((r) => (
                <tr key={r.id} className="border-t border-slate-200">
                  <td className="py-1 pr-2 text-slate-600">{tanggal(r.tanggal_data)}</td>
                  <td className="py-1 pr-2 text-right font-medium tabular-nums">{formatNilai(Number(r.nilai), d.satuan)}</td>
                  <td className="py-1 pr-2 text-xs text-slate-400">{r.sumber_tipe === 'MANUAL' ? 'manual' : 'otomatis'}</td>
                  <td className="py-1 text-right">
                    <button className="text-sky-700 hover:underline" onClick={() => pilihBaris(r)}>Ubah</button>
                    {r.sumber_tipe === 'MANUAL' && (
                      <button className="ml-3 text-rose-600 hover:underline" disabled={hapus.isPending}
                        onClick={() => { if (window.confirm(`Hapus nilai ${tanggal(r.tanggal_data)}?`)) hapus.mutate(r.id) }}>Hapus</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {hapus.isError && <ErrorBox error={hapus.error} />}
        </div>
      )}
    </div>
  )
}

function Detail({ d }: { d: IndikatorRingkas }) {
  const q = useSeriMakro(d.kode, 104)
  return (
    <Card judul={`${d.nama} (${d.kode}) — 2 tahun terakhir, per minggu`}>
      <Muat q={q} kosong="Belum ada data mingguan.">
        {(rows) => (
          <LineChart
            tanpaNol tinggi={260}
            label={rows.map((r) => bulanTahun(r.minggu_mulai))}
            labelDetail={rows.map((r) => `Minggu ${tanggal(r.minggu_mulai)}`)}
            format={(n) => angka(n, Math.abs(n) < 10 ? 2 : Math.abs(n) < 1000 ? 1 : 0)}
            seri={[{ nama: d.satuan ? `${d.kode} (${d.satuan})` : d.kode, warna: '#0284c7', data: rows.map((r) => r.nilai) }]}
          />
        )}
      </Muat>
      <InputManual d={d} rows={q.data ?? []} />
      <div className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
        <div><div className="text-xs text-slate-500">Tertinggi 52 minggu</div>{formatNilai(d.tertinggi_52w, d.satuan)}</div>
        <div><div className="text-xs text-slate-500">Terendah 52 minggu</div>{formatNilai(d.terendah_52w, d.satuan)}</div>
        <div>
          <div className="text-xs text-slate-500">Posisi dalam rentang 52 minggu</div>
          {d.posisi_52w_persen === null ? '—' : (
            <>
              <div className="relative mt-1 h-2 rounded-full bg-slate-200">
                <div className="absolute top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-sky-600 shadow" style={{ left: `${Math.max(0, Math.min(100, d.posisi_52w_persen))}%` }} />
              </div>
              <div className="mt-1 flex justify-between text-[10px] text-slate-400"><span>terendah</span><span>{angka(d.posisi_52w_persen, 0)}%</span><span>tertinggi</span></div>
            </>
          )}
        </div>
      </div>
      {d.deskripsi && <p className="mt-3 whitespace-pre-line text-sm text-slate-600">{d.deskripsi}</p>}
      <p className="mt-2 text-xs text-slate-400">
        Sumber: {d.sumber}. Frekuensi data asli: {d.frekuensi_asli.toLowerCase()}.
        {d.terakhir_sinkron && <> Sinkron terakhir {tanggal(d.terakhir_sinkron)} ({d.status_sinkron}).</>}
        {' '}Data mingguan = pengamatan terakhir dalam minggu itu.{' '}
        <a href={href('/data/nilai-makro')} className="text-sky-700 hover:underline">Semua data di Data Manual</a>
      </p>
    </Card>
  )
}

export default function IndikatorMakroPanel() {
  const q = useRingkasanMakro(26)
  const [kategori, setKategori] = useState('')
  const [pilih, setPilih] = useState<string | null>(null)
  const detailRef = useRef<HTMLDivElement>(null)
  function pilihKartu(kode: string) {
    const baru = kode === pilih ? null : kode
    setPilih(baru)
    if (baru) setTimeout(() => detailRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 50)
  }

  const daftar = q.data?.indikator ?? []
  const kategoriAda = useMemo(() => {
    const m = new Map<string, string>()
    daftar.forEach((d) => m.set(d.kategori, d.kategori_display))
    return [...m.entries()]
  }, [daftar])
  const tampil = daftar.filter((d) => !kategori || d.kategori === kategori)
  const grup = useMemo(() => {
    const m = new Map<string, IndikatorRingkas[]>()
    tampil.forEach((d) => m.set(d.kategori_display, [...(m.get(d.kategori_display) ?? []), d]))
    return [...m.entries()]
  }, [tampil])
  const terpilih = daftar.find((d) => d.kode === pilih) ?? null
  const adaUsang = daftar.some((d) => d.ada_data && d.usang)
  const nilaiTerbaru = daftar.map((d) => d.tanggal_data).filter((x): x is string => x !== null).sort().pop()

  return (
    <div className="space-y-4">
      <Muat q={q}>
        {() => daftar.length === 0 ? (
          <Card>
            <Empty teks="Belum ada indikator makro." />
            <p className="text-center text-sm text-slate-500">
              Buka <a href={href('/impor')} className="text-sky-700 underline">Impor Data</a> lalu jalankan “Update data makro” (isi 260 minggu untuk riwayat ±5 tahun).
            </p>
          </Card>
        ) : (
          <>
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <button onClick={() => setKategori('')} className={`rounded-full px-3 py-1 ${kategori === '' ? 'bg-sky-600 text-white' : 'bg-white text-slate-600 ring-1 ring-slate-200'}`}>Semua</button>
              {kategoriAda.map(([k, label]) => (
                <button key={k} onClick={() => setKategori(k)} className={`rounded-full px-3 py-1 ${kategori === k ? 'bg-sky-600 text-white' : 'bg-white text-slate-600 ring-1 ring-slate-200'}`}>{label}</button>
              ))}
              <span className="ml-auto text-xs text-slate-500">
                Data terbaru {tanggal(nilaiTerbaru)} · dibaca dari database, diperbarui lewat <code>sinkron_makro</code>
              </span>
            </div>
            {adaUsang && <div className="rounded-md bg-amber-50 p-2 text-xs text-amber-800">Beberapa indikator ditandai “Usang” karena datanya lebih lama dari batas normal untuk frekuensinya (mingguan/harian 14 hari, bulanan 50 hari). Perbarui lewat <a href={href('/impor')} className="font-medium underline">Impor Data → Update data makro</a>, atau isi manual bila sumbernya manual.</div>}
            {terpilih && <div ref={detailRef} className="scroll-mt-4"><Detail key={terpilih.kode} d={terpilih} /></div>}
            {!terpilih && <p className="text-xs text-slate-500">Klik salah satu kartu untuk melihat grafik 2 tahun terakhir.</p>}
            {grup.map(([nama, items]) => (
              <section key={nama}>
                <h3 className="mb-2 text-sm font-semibold text-slate-600">{nama}</h3>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                  {items.map((d) => (
                    <KartuIndikator key={d.kode} d={d} dipilih={d.kode === pilih} onPilih={() => pilihKartu(d.kode)} />
                  ))}
                </div>
              </section>
            ))}
          </>
        )}
      </Muat>
    </div>
  )
}

