import { useState, type ReactNode } from 'react'
import { ArrowDown, ArrowUp, Loader2, RefreshCw } from 'lucide-react'
import { useDaftar, useScreener, useSkema, useTugasImpor } from '@/hooks/useApi'
import { Badge, Button, Card, ErrorBox, Judul, KodeEmiten, Muat } from '@/components/ui'
import { angka, persen, tanggal, unikUrut } from '@/lib/format'
import { href } from '@/lib/router'
import type { KodeKriteria, ScreenerBaris, ScreenerRespons } from '@/lib/types'

const INPUT = 'rounded-md border border-slate-300 bg-white px-2 py-1.5 text-sm'
const kali = (v: number | null) => (v === null ? '—' : `${angka(v, 1)}x`)
const pct = (v: number | null) => (v === null ? '—' : `${v > 0 ? '+' : ''}${angka(v, 1)}%`)

/** 9 kriteria Cheat Sheet: label chip, nama panjang, dan cara menampilkan nilainya di tooltip. */
const KRITERIA: { kode: KodeKriteria; pendek: string; panjang: string; nilai: (v: number | null) => string }[] = [
  { kode: 'pertumbuhan_laba', pendek: 'Laba', panjang: 'Pendapatan & laba bersih tumbuh, laba positif', nilai: (v) => `laba YoY ${pct(v)}` },
  { kode: 'kas_tumbuh', pendek: 'Kas', panjang: 'Kas tumbuh', nilai: (v) => `kas YoY ${pct(v)}` },
  { kode: 'ekuitas_tumbuh', pendek: 'Ekuitas', panjang: 'Ekuitas tumbuh', nilai: (v) => `ekuitas YoY ${pct(v)}` },
  { kode: 'npm', pendek: 'NPM', panjang: 'Net Profit Margin > 10%', nilai: (v) => `NPM ${persen(v, 1)}` },
  { kode: 'per', pendek: 'PER', panjang: 'PER < 10x', nilai: (v) => `PER ${kali(v)}` },
  { kode: 'pbv', pendek: 'PBV', panjang: 'PBV < 2x', nilai: (v) => `PBV ${kali(v)}` },
  { kode: 'pcf', pendek: 'PCF', panjang: 'PCF < 10x', nilai: (v) => `PCF ${kali(v)}` },
  { kode: 'der', pendek: 'DER', panjang: 'DER < 1x (tidak berlaku untuk bank, konstruksi, investment)', nilai: (v) => `DER ${kali(v)}` },
  { kode: 'roe', pendek: 'ROE', panjang: 'ROE > 15%', nilai: (v) => `ROE ${persen(v, 1)}` },
]
interface Klas { id: number; sektor: string }

/** Chip kriteria: hijau lulus, merah tidak lulus, abu-abu data kosong / tidak berlaku. Tooltip = nilai aktual vs syarat. */
function Chip({ k, lulus, nilai }: { k: (typeof KRITERIA)[number]; lulus: boolean | null; nilai: number | null }) {
  const kelas = lulus === null ? 'bg-slate-100 text-slate-400 line-through decoration-slate-300'
    : lulus ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-700'
  const status = lulus === null ? 'data kosong / tidak berlaku' : lulus ? 'lulus' : 'tidak lulus'
  return (
    <span className={`rounded px-1 py-px text-[10px] font-medium leading-4 ${kelas}`} title={`${k.panjang}\n${k.nilai(nilai)} — ${status}`}>
      {k.pendek}
    </span>
  )
}

const WARNA_LABEL: Record<string, string> = {
  Turnaround: 'text-emerald-600', 'Rugi menyempit': 'text-amber-600', 'Rugi melebar': 'text-rose-600', 'Tetap rugi': 'text-rose-600',
}

/** Sel pertumbuhan: persen berwarna, atau label bila basis rugi / mata uang beda. */
function Tumbuh({ v, label, info }: { v: number | null; label: string | null; info?: string }) {
  if (v === null && label) {
    return <span className={`whitespace-nowrap text-xs font-medium ${WARNA_LABEL[label] ?? 'text-slate-400'}`} title={info ?? label}>{label}</span>
  }
  const warna = v === null ? 'text-slate-400' : v > 0 ? 'text-emerald-600' : v < 0 ? 'text-rose-600' : ''
  return <span className={`tabular-nums ${warna}`} title={[label, info].filter(Boolean).join('\n') || undefined}>{pct(v)}</span>
}

function infoYoy(b: ScreenerBaris, jenis: 'laba' | 'pendapatan') {
  const [p, q] = b.periode_acuan.split(' ')
  const faktor = { Q1: '×4', Q2: '×2', Q3: '×4/3' }[q] ?? ''
  const dasar = b.dianualisasi
    ? `${jenis === 'laba' ? 'Laba' : 'Pendapatan'} ${b.periode_acuan} dianualisasi (${faktor}) dibanding FY ${Number(p) - 1}.`
    : `FY ${p} dibanding FY ${Number(p) - 1}.`
  const ytdV = jenis === 'laba' ? b.laba_ytd_persen : b.pendapatan_ytd_persen
  const ytdL = jenis === 'laba' ? b.laba_ytd_label : b.pendapatan_ytd_label
  const ytd = !b.dianualisasi ? '' : `\nYTD vs YTD (${q} tahun lalu, tanpa anualisasi): ${ytdV !== null ? pct(ytdV) : ytdL ?? 'tidak tersedia'}`
  return `${dasar} Dalam mata uang laporan (${b.mata_uang}).${ytd}`
}

const infoCagr = (b: ScreenerBaris, n: 3 | 5, jenis: string) =>
  b.cagr_fy_akhir ? `CAGR ${jenis} ${n} tahun: FY ${b.cagr_fy_akhir - n} → FY ${b.cagr_fy_akhir} (${b.mata_uang})` : undefined

const TD = 'px-2 py-1.5 text-right tabular-nums'
const GARIS = 'border-l border-slate-100'

function Baris({ b, hariTerbaru }: { b: ScreenerBaris; hariTerbaru: number | null }) {
  const mos = b.mos_rata_persen
  // tandai hanya emiten yang harganya tertinggal > 7 hari dari harga terbaru di database
  const usang = b.hari_harga === null || (hariTerbaru !== null && b.hari_harga - hariTerbaru > 7)
  return (
    <tr className="group border-b border-slate-100 hover:bg-slate-50">
      <td className="sticky left-0 z-10 bg-white px-2 py-1.5 group-hover:bg-slate-50">
        <div className="flex items-center gap-2">
          <KodeEmiten k={b.emiten} />
          <Badge warna={b.jumlah_lulus >= 7 ? 'hijau' : b.jumlah_lulus >= 5 ? 'kuning' : 'abu'}>{b.jumlah_lulus}/{b.jumlah_dinilai}</Badge>
        </div>
        <div className="max-w-[17rem] truncate text-xs text-slate-500" title={b.nama}>{b.nama}</div>
        <div className="mt-0.5 flex gap-0.5">
          {KRITERIA.map((k) => <Chip key={k.kode} k={k} lulus={b.kriteria[k.kode]} nilai={b.nilai_kriteria?.[k.kode] ?? null} />)}
        </div>
      </td>
      <td className={TD} title={b.tanggal_harga ? `Harga per ${tanggal(b.tanggal_harga)}` : 'Belum ada harga'}>
        {angka(b.harga, 0)}
        {usang && <div className="text-[10px] text-amber-600">{b.hari_harga === null ? 'tanpa harga' : `${b.hari_harga} hr lalu`}</div>}
      </td>
      <td className={`${TD} ${GARIS}`}>{kali(b.per)}</td>
      <td className={TD}>{kali(b.pbv)}</td>
      <td className={`${TD} ${b.peg !== null && b.peg !== undefined && b.peg < 1 ? 'font-semibold text-emerald-600' : ''}`} title={b.peg_label ?? undefined}>{angka(b.peg, 2)}</td>
      <td className={`${TD} ${mos === null ? '' : mos >= 30 ? 'font-semibold text-emerald-600' : mos < 0 ? 'text-rose-600' : ''}`}>{mos === null ? '—' : persen(mos, 1)}</td>
      <td className={`${TD} ${GARIS}`}>{persen(b.roe_persen, 1)}</td>
      <td className={TD}>{persen(b.npm_persen, 1)}</td>
      <td className={TD}>{kali(b.der)}</td>
      <td className={`${TD} ${GARIS}`}><Tumbuh v={b.laba_yoy_persen} label={b.laba_yoy_label} info={infoYoy(b, 'laba')} /></td>
      <td className={TD}><Tumbuh v={b.pendapatan_yoy_persen} label={b.pendapatan_yoy_label} info={infoYoy(b, 'pendapatan')} /></td>
      <td className={`${TD} ${GARIS}`}><Tumbuh v={b.cagr_laba_3_persen} label={b.cagr_laba_3_persen === null ? '—' : null} info={b.cagr_laba_3_label ?? infoCagr(b, 3, 'laba')} /></td>
      <td className={TD}><Tumbuh v={b.cagr_laba_5_persen} label={b.cagr_laba_5_persen === null ? '—' : null} info={b.cagr_laba_5_label ?? infoCagr(b, 5, 'laba')} /></td>
      <td className={TD}><Tumbuh v={b.cagr_pendapatan_3_persen} label={b.cagr_pendapatan_3_persen === null ? '—' : null} info={b.cagr_pendapatan_3_label ?? infoCagr(b, 3, 'pendapatan')} /></td>
      <td className={TD}><Tumbuh v={b.cagr_pendapatan_5_persen} label={b.cagr_pendapatan_5_persen === null ? '—' : null} info={b.cagr_pendapatan_5_label ?? infoCagr(b, 5, 'pendapatan')} /></td>
      <td className={`px-2 py-1.5 text-xs ${GARIS} ${b.laporan_lama ? 'text-amber-600' : 'text-slate-500'}`} title={b.laporan_lama ? 'Laporan acuan berakhir lebih dari setahun lalu' : undefined}>
        <div className="whitespace-nowrap">{b.periode_acuan}</div>
        <div className="flex gap-1">
          {b.dianualisasi && <span className="rounded bg-sky-100 px-1 text-[10px] text-sky-700" title="Laba rugi & arus kas dianualisasi">ann.</span>}
          {b.mata_uang !== 'IDR' && <span className="rounded bg-slate-100 px-1 text-[10px] text-slate-600">{b.mata_uang}</span>}
        </div>
      </td>
    </tr>
  )
}

interface Urut { urut: { k: string; asc: boolean }; onUrut: (k: string) => void }

/** Tombol judul kolom untuk mengurutkan (klik lagi = balik arah). */
function TombolUrut({ k, children, urut, onUrut, title }: Urut & { k: string; children: ReactNode; title?: string }) {
  const aktif = urut.k === k
  const Panah = urut.asc ? ArrowUp : ArrowDown
  return (
    <button type="button" onClick={() => onUrut(k)} title={title}
      className={`inline-flex items-center gap-0.5 font-medium hover:text-slate-800 ${aktif ? 'text-sky-700' : ''}`}>
      {children}{aktif && <Panah className="h-3 w-3" />}
    </button>
  )
}

function Th({ k, children, kiri, garis, title, ...u }: Urut & { k?: string; children: ReactNode; kiri?: boolean; garis?: boolean; title?: string }) {
  return (
    <th className={`whitespace-nowrap px-2 py-1.5 font-medium ${kiri ? 'text-left' : 'text-right'} ${garis ? GARIS : ''}`}>
      {k ? <TombolUrut k={k} title={title} {...u}>{children}</TombolUrut> : children}
    </th>
  )
}

/** Umur (hari) harga terbaru di hasil screener. */
function hariTerbaru(d: ScreenerRespons): number | null {
  const h = d.data.map((b) => b.hari_harga).filter((x): x is number => x !== null)
  return h.length ? Math.min(...h) : null
}

/** Status kesegaran data + tombol perbarui harga (menjalankan sinkron_harga di latar). */
function StatusData({ d }: { d: ScreenerRespons }) {
  const { q, mulai } = useTugasImpor()
  const job = q.data?.job
  const berjalan = mulai.isPending || job?.status === 'berjalan'
  const hargaJalan = berjalan && job?.langkah.some((l) => l.kunci === 'harga')
  const umur = hariTerbaru(d)
  return (
    <div className="mb-3 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-md border border-slate-200 bg-white px-3 py-2 text-sm">
      <span>
        Harga terakhir: <b>{tanggal(d.harga_terbaru)}</b>
        {umur !== null && <span className={umur > 7 ? 'text-amber-600' : 'text-slate-500'}> ({umur === 0 ? 'hari ini' : `${umur} hari lalu`})</span>}
      </span>
      {d.jumlah_harga_usang > 0 && <span className="text-amber-600">{d.jumlah_harga_usang} emiten harganya tertinggal lebih dari 7 hari</span>}
      {d.jumlah_laporan_lama > 0 && <span className="text-amber-600">{d.jumlah_laporan_lama} emiten laporannya lebih dari setahun</span>}
      <div className="ml-auto flex items-center gap-2">
        {berjalan && (
          <span className="flex items-center gap-1 text-xs text-slate-500">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            {hargaJalan ? 'Memperbarui harga…' : 'Ada proses impor berjalan…'} <a className="text-sky-700 hover:underline" href={href('/impor')}>lihat log</a>
          </span>
        )}
        {!berjalan && job?.status === 'ada_galat' && job.langkah.some((l) => l.kunci === 'harga') && (
          <span className="text-xs text-rose-600">Sinkron harga gagal, <a className="underline" href={href('/impor')}>lihat log</a></span>
        )}
        <Button varian="abu" disabled={berjalan}
          title="Unduh harga terbaru (Yahoo Finance) untuk emiten yang harganya lebih dari 3 hari. Screener dimuat ulang otomatis setelah selesai."
          onClick={() => mulai.mutate({ tugas: ['harga'], kering: false, minggu: 8, riwayat_tahun: 5 })}>
          <RefreshCw className="h-4 w-4" /> Perbarui harga
        </Button>
      </div>
      {mulai.error != null && <div className="w-full"><ErrorBox error={mulai.error} /></div>}
    </div>
  )
}

const ASC_DEFAULT = new Set(['emiten', 'per', 'pbv', 'pcf', 'der', 'peg'])

export default function ScreenerPage() {
  const skema = useSkema('emiten')
  const klas = useDaftar<Klas>('klasifikasi', { dipakai: true })
  const [kelompok, setKelompok] = useState('')
  const [sektor, setSektor] = useState('')
  const [q, setQ] = useState('')
  const [minLulus, setMinLulus] = useState('7')
  const [mosMin, setMosMin] = useState('')
  const [cagrMin, setCagrMin] = useState('')
  const [cagrTahun, setCagrTahun] = useState('3')
  const [wajib, setWajib] = useState<KodeKriteria[]>([])
  const [urut, setUrut] = useState({ k: 'jumlah_lulus', asc: false })
  const [params, setParams] = useState<Record<string, string>>({ min_lulus: '7', urut: 'jumlah_lulus', arah: 'desc' })
  const hasil = useScreener(params, true)
  const kelompokOpsi = skema.data?.kelompok_usaha?.choices ?? []
  const sektorOpsi = unikUrut((klas.data ?? []).map((k) => k.sektor))

  function susun(u = urut) {
    const p: Record<string, string> = { min_lulus: minLulus, urut: u.k, arah: u.asc ? 'asc' : 'desc' }
    if (kelompok) p.kelompok_usaha = kelompok
    if (sektor) p.sektor = sektor
    if (q.trim()) p.q = q.trim()
    if (mosMin.trim()) p.mos_min = mosMin.replace(',', '.')
    if (cagrMin.trim()) { p.cagr_laba_min = cagrMin.replace(',', '.'); p.cagr_tahun = cagrTahun }
    if (wajib.length) p.wajib = wajib.join(',')
    setParams(p)
  }
  function gantiUrut(k: string) {
    const u = { k, asc: urut.k === k ? !urut.asc : ASC_DEFAULT.has(k) }
    setUrut(u)
    susun(u)
  }
  const th = { urut, onUrut: gantiUrut }

  return (
    <div>
      <Judul sub="Saring emiten berdasarkan pertumbuhan, profitabilitas, dan valuasi (metode Cheat Sheet).">Screener saham</Judul>
      <Card className="mb-4">
        <form className="flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); susun() }}>
          <label className="text-sm">Cari kode / nama<br />
            <input className={`${INPUT} w-36`} value={q} onChange={(e) => setQ(e.target.value)} placeholder="BBCA" />
          </label>
          <label className="text-sm">Sektor<br />
            <select className={INPUT} value={sektor} onChange={(e) => setSektor(e.target.value)}>
              <option value="">Semua</option>
              {sektorOpsi.map((x) => <option key={x} value={x}>{x}</option>)}
            </select>
          </label>
          <label className="text-sm">Kelompok usaha<br />
            <select className={INPUT} value={kelompok} onChange={(e) => setKelompok(e.target.value)}>
              <option value="">Semua</option>
              {kelompokOpsi.map((c) => <option key={String(c.value)} value={String(c.value)}>{c.display_name}</option>)}
            </select>
          </label>
          <label className="text-sm">Minimal lulus<br />
            <select className={INPUT} value={minLulus} onChange={(e) => setMinLulus(e.target.value)}>
              {[0, 3, 4, 5, 6, 7, 8, 9].map((n) => <option key={n} value={n}>{n === 0 ? 'Semua' : `≥ ${n} dari 9`}</option>)}
            </select>
          </label>
          <label className="text-sm">MOS minimal (%)<br />
            <input className={`${INPUT} w-24`} value={mosMin} onChange={(e) => setMosMin(e.target.value)} placeholder="30" inputMode="decimal" />
          </label>
          <label className="text-sm">CAGR laba minimal (%)<br />
            <span className="flex gap-1">
              <input className={`${INPUT} w-20`} value={cagrMin} onChange={(e) => setCagrMin(e.target.value)} placeholder="10" inputMode="decimal" />
              <select className={INPUT} value={cagrTahun} onChange={(e) => setCagrTahun(e.target.value)} aria-label="Periode CAGR">
                <option value="3">3 th</option><option value="5">5 th</option>
              </select>
            </span>
          </label>
          <Button type="submit">Cari</Button>
        </form>
        <fieldset className="mt-3">
          <legend className="text-xs text-slate-500">Kriteria yang wajib lulus:</legend>
          <div className="mt-1 flex flex-wrap gap-x-4 gap-y-1">
            {KRITERIA.map((k) => (
              <label key={k.kode} className="flex items-center gap-1 text-sm" title={k.panjang}>
                <input
                  type="checkbox" checked={wajib.includes(k.kode)}
                  onChange={(e) => setWajib(e.target.checked ? [...wajib, k.kode] : wajib.filter((x) => x !== k.kode))}
                />
                {k.panjang.replace(/ \(.*\)/, '')}
              </label>
            ))}
          </div>
        </fieldset>
        <details className="mt-2 text-xs text-slate-500">
          <summary className="cursor-pointer select-none">Cara membaca</summary>
          <ul className="mt-1 list-disc space-y-0.5 pl-5">
            <li>Chip di bawah nama emiten = 9 kriteria Cheat Sheet: hijau lulus, merah tidak lulus, abu-abu dicoret = data kosong atau tidak berlaku. Arahkan kursor untuk melihat nilai aktualnya.</li>
            <li>PER/PBV/ROE memakai laporan terbaru; bila belum Q4, laba rugi dianualisasi (Q1×4, Q2×2, Q3×4/3) dan ditandai <b>ann.</b></li>
            <li><b>YoY</b> membandingkan laba/pendapatan (anualisasi) dengan FY tahun lalu dalam mata uang laporan, jadi perubahan kurs tidak ikut terhitung. Bila tahun lalu rugi, persentase tidak bermakna sehingga ditampilkan <i>Turnaround</i>, <i>Rugi menyempit</i>, atau <i>Rugi melebar</i>. Tooltip menampilkan juga YTD vs YTD.</li>
            <li><b>CAGR</b> 3 dan 5 tahun dihitung dari laporan FY penuh hingga FY lengkap terakhir; kosong bila data kurang, nilai awal/akhir negatif, atau mata uang laporan berganti.</li>
            <li>MOS = rata-rata Margin of Safety dari metode nilai wajar yang cocok (tab “Nilai wajar” di halaman emiten). Klik judul kolom untuk mengurutkan.</li>
          </ul>
        </details>
      </Card>

      <Muat q={hasil} kosong="Tidak ada emiten yang cocok.">
        {(d) => (
          <>
            <StatusData d={d} />
            <Card judul={`${d.jumlah_cocok} emiten cocok dari ${d.jumlah_dianalisis} dianalisis${d.ditampilkan < d.jumlah_cocok ? ` (menampilkan ${d.ditampilkan})` : ''}`}>
              {d.data.length === 0 ? (
                <p className="py-6 text-center text-sm text-slate-400">
                  Tidak ada emiten yang memenuhi syarat. Turunkan “minimal lulus” atau jalankan <code>import_cheatsheet</code> bila data keuangan masih kosong.
                </p>
              ) : (
                <div className="-mx-4 -mb-4 max-h-[75vh] overflow-auto">
                  <table className="min-w-full text-sm">
                    <thead className="sticky top-0 z-20 bg-white text-xs text-slate-500 shadow-[0_1px_0_rgb(var(--c-slate-200))]">
                      <tr className="text-[11px] uppercase tracking-wide text-slate-400">
                        <th className="sticky left-0 z-30 bg-white" colSpan={2} />
                        <th className={`px-2 pt-1.5 text-center font-medium ${GARIS}`} colSpan={4}>Valuasi</th>
                        <th className={`px-2 pt-1.5 text-center font-medium ${GARIS}`} colSpan={3}>Kualitas</th>
                        <th className={`px-2 pt-1.5 text-center font-medium ${GARIS}`} colSpan={2}>YoY</th>
                        <th className={`px-2 pt-1.5 text-center font-medium ${GARIS}`} colSpan={2}>CAGR laba</th>
                        <th className="px-2 pt-1.5 text-center font-medium" colSpan={2}>CAGR pendapatan</th>
                        <th className={GARIS} />
                      </tr>
                      <tr>
                        <th className="sticky left-0 z-30 bg-white px-2 py-1.5 text-left font-medium">
                          <TombolUrut k="emiten" {...th}>Emiten</TombolUrut>{' · '}
                          <TombolUrut k="jumlah_lulus" {...th} title="Jumlah kriteria lulus">Lulus</TombolUrut>
                        </th>
                        <Th k="harga" {...th}>Harga</Th>
                        <Th k="per" garis {...th}>PER</Th>
                        <Th k="pbv" {...th}>PBV</Th>
                        <Th k="peg" {...th} title="PER / pertumbuhan laba (%). < 1 murah terhadap growth">PEG</Th>
                        <Th k="mos_rata_persen" {...th} title="Rata-rata Margin of Safety">MOS</Th>
                        <Th k="roe_persen" garis {...th}>ROE</Th>
                        <Th k="npm_persen" {...th}>NPM</Th>
                        <Th k="der" {...th}>DER</Th>
                        <Th k="laba_yoy_persen" garis {...th}>Laba</Th>
                        <Th k="pendapatan_yoy_persen" {...th}>Pendapatan</Th>
                        <Th k="cagr_laba_3_persen" garis {...th}>3 th</Th>
                        <Th k="cagr_laba_5_persen" {...th}>5 th</Th>
                        <Th k="cagr_pendapatan_3_persen" {...th}>3 th</Th>
                        <Th k="cagr_pendapatan_5_persen" {...th}>5 th</Th>
                        <Th kiri garis {...th}>Laporan</Th>
                      </tr>
                    </thead>
                    <tbody>{d.data.map((b) => <Baris key={b.emiten} b={b} hariTerbaru={hariTerbaru(d)} />)}</tbody>
                  </table>
                </div>
              )}
            </Card>
          </>
        )}
      </Muat>
    </div>
  )
}
