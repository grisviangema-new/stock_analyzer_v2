import { useState } from 'react'
import { useSegmen } from '@/hooks/useApi'
import { Badge, Card, Empty, Muat, Petunjuk, SubTabs } from '@/components/ui'
import GrafikKeuangan, { PALET } from '@/components/GrafikKeuangan'
import { angka, persen, uang } from '@/lib/format'
import RincianEditor, { keEditorRincian } from '@/components/RincianEditor'
import PdfCatatan from '@/components/CatatanSegmenPdf'
import EksposurKursPdf from '@/components/EksposurKursPdf'
import PendapatanPdf from '@/components/PendapatanPdf'
import type { BlokKontribusi, PangsaMataUang, SegmenRespons, Sensitivitas } from '@/lib/types'

type Id = 'kurs' | 'kontribusi' | 'margin'
const TAB: { id: Id; label: string }[] = [
  { id: 'kurs', label: 'Eksposur kurs' },
  { id: 'kontribusi', label: 'Kontribusi segmen' },
  { id: 'margin', label: 'Margin per segmen' },
]

const NAMA_ITEM: Record<string, string> = { PENJUALAN: 'Pendapatan', COGS: 'Beban pokok', ASET: 'Aset', LIABILITAS: 'Liabilitas' }
const NAMA_KAT: Record<string, string> = {
  PRODUK: 'produk / segmen', GEOGRAFI: 'wilayah / negara', PELANGGAN: 'tipe pelanggan', MATA_UANG: 'mata uang', LAINNYA: 'lainnya',
}
const POSISI = {
  MENDAPAT_MANFAAT: { teks: 'Diuntungkan rupiah melemah', warna: 'hijau', kotak: 'border-emerald-200 bg-emerald-50 text-emerald-900' },
  TERPAPAR: { teks: 'Dirugikan rupiah melemah', warna: 'merah', kotak: 'border-rose-200 bg-rose-50 text-rose-900' },
  NETRAL: { teks: 'Relatif netral terhadap kurs', warna: 'abu', kotak: 'border-slate-200 bg-slate-50 text-slate-800' },
} as const
const LABEL_KONSENTRASI = { TINGGI: 'merah', SEDANG: 'kuning', RENDAH: 'hijau' } as const

const warnaMu = (kode: string, urutan: number) => (kode === 'USD' ? PALET[0] : kode === 'IDR' ? PALET[1] : PALET[(urutan + 2) % PALET.length])

function BatangTumpuk({ judul, data }: {
  judul: string
  data?: PangsaMataUang
}) {
  if (!data) {
    return (
      <div>
        <div className="mb-1 text-sm font-medium text-slate-700">{judul}</div>
        <div className="rounded bg-slate-50 px-3 py-2 text-xs text-slate-400">Belum ada rincian per mata uang. <button type="button" className="underline" onClick={keEditorRincian}>Isi di bawah</button>.</div>
      </div>
    )
  }
  const entri = Object.entries(data.persen)
  return (
    <div>
      <div className="mb-1 flex items-baseline justify-between text-sm">
        <span className="font-medium text-slate-700">{judul}</span>
        {data.cakupan_persen !== null && (
          <span className={`text-xs ${data.cakupan_persen < 80 ? 'text-amber-600' : 'text-slate-400'}`}>
            rincian mencakup {angka(data.cakupan_persen, 0)}% dari angka laporan
          </span>
        )}
      </div>
      <div className="flex h-7 w-full overflow-hidden rounded bg-slate-100">
        {entri.map(([kode, p], i) => (
          <div key={kode} style={{ width: `${p}%`, background: warnaMu(kode, i) }} title={`${kode}: ${angka(p, 1)}%`}
            className="flex items-center justify-center text-xs font-semibold text-[#fff]">
            {p >= 8 ? `${kode} ${angka(p, 0)}%` : ''}
          </div>
        ))}
      </div>
      <div className="mt-1 flex flex-wrap gap-x-4 gap-y-0.5 text-xs text-slate-600">
        {entri.map(([kode, p], i) => (
          <span key={kode} className="inline-flex items-center gap-1">
            <span className="inline-block h-2.5 w-2.5 rounded-sm" style={{ background: warnaMu(kode, i) }} />{kode} {angka(p, 1)}%
          </span>
        ))}
        {data.tidak_diketahui_persen > 0.5 && <span className="text-slate-400">tanpa keterangan mata uang {angka(data.tidak_diketahui_persen, 1)}%</span>}
      </div>
    </div>
  )
}

function TabelSensitivitas({ s, mu }: { s: Sensitivitas; mu: string }) {
  const baris: { nama: string; ambil: (x: Sensitivitas['skenario'][number]) => number | null; tebal?: boolean; tanda?: boolean }[] = [
    { nama: 'Perubahan pendapatan', ambil: (x) => x.delta_pendapatan, tanda: true },
    { nama: 'Perubahan biaya (beban pokok + operasional)', ambil: (x) => -x.delta_biaya, tanda: true },
    { nama: 'Perubahan beban bunga', ambil: (x) => -x.delta_bunga, tanda: true },
    { nama: 'Perubahan laba sebelum pajak', ambil: (x) => x.delta_laba_sebelum_pajak, tebal: true, tanda: true },
    { nama: '… dalam % laba sebelum pajak', ambil: (x) => x.delta_laba_persen },
    { nama: 'Selisih kurs utang belum terealisasi (non-kas)', ambil: (x) => -x.revaluasi_utang, tanda: true },
  ]
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-xs uppercase text-slate-500">
            <th className="px-2 py-1 text-left">Bila rupiah melemah</th>
            {s.skenario.map((x) => <th key={x.rupiah_melemah_persen} className="px-2 py-1 text-right">{x.rupiah_melemah_persen}%</th>)}
          </tr>
        </thead>
        <tbody>
          {baris.map((b) => (
            <tr key={b.nama} className={`border-t border-slate-100 ${b.tebal ? 'font-semibold' : ''}`}>
              <td className="px-2 py-1.5">{b.nama}</td>
              {s.skenario.map((x) => {
                const v = b.ambil(x)
                const warna = v === null || v === 0 ? '' : v > 0 ? 'text-emerald-700' : 'text-rose-600'
                return (
                  <td key={x.rupiah_melemah_persen} className={`px-2 py-1.5 text-right tabular-nums ${b.tanda ? warna : ''}`}>
                    {v === null ? '—' : b.nama.startsWith('…') ? persen(v, 1) : `${v > 0 ? '+' : ''}${uang(v, 1, mu)}`}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Kurs({ d }: { d: SegmenRespons }) {
  const e = d.eksposur
  const s = e?.sensitivitas ?? null
  const mu = d.periode?.mata_uang ?? 'IDR'
  const info = s ? POSISI[s.posisi] : null
  const r = d.riwayat ?? []
  const adaTren = r.filter((x) => x.pendapatan_usd_persen !== null).length >= 2
  return (
    <div className="space-y-4">
      {s && info ? (
        <div className={`rounded-lg border px-4 py-3 ${info.kotak}`}>
          <div className="flex items-center gap-2 font-semibold"><Badge warna={info.warna}>{info.teks}</Badge></div>
          <p className="mt-1 text-sm">{e?.kesimpulan}</p>
        </div>
      ) : (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          Belum bisa menghitung eksposur kurs: rincian <b>Pendapatan</b> per mata uang belum diisi. Di{' '}
          <button type="button" className="underline" onClick={keEditorRincian}>Isi / ubah rincian laporan</button> (di bawah) tambahkan baris dengan
          pos “Penjualan/Pendapatan”, kategori “Berdasarkan Mata Uang”, nama “USD” atau “IDR”, dan nominalnya.
        </div>
      )}

      <p className="rounded border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
        Di bawah ini adalah <b>estimasi kasar</b> dari rincian Excel/isian manual (biaya diperkirakan dari komposisi utang usaha, bukan biaya sebenarnya).
        Bila bertentangan dengan angka perusahaan di atas, utamakan angka perusahaan.
      </p>
      <Card judul={`Pembagian mata uang — ${d.periode?.label ?? ''}`}>
        <div className="space-y-4">
          {e?.pangsa.PENJUALAN || !e?.proksi.PENJUALAN
            ? <BatangTumpuk judul="Pendapatan" data={e?.pangsa.PENJUALAN} />
            : <BatangTumpuk judul="Pendapatan (proksi: piutang usaha per mata uang)" data={e.proksi.PENJUALAN} />}
          {e?.pangsa.COGS || !e?.proksi.COGS
            ? <BatangTumpuk judul="Biaya (beban pokok)" data={e?.pangsa.COGS} />
            : <BatangTumpuk judul="Biaya (proksi: utang usaha per mata uang)" data={e.proksi.COGS} />}
          <BatangTumpuk judul="Liabilitas / utang" data={e?.pangsa.LIABILITAS} />
          <BatangTumpuk judul="Aset" data={e?.pangsa.ASET} />
        </div>
      </Card>

      {s && (
        <Card judul="Simulasi: dampak rupiah melemah terhadap laba">
          <p className="mb-2 text-xs text-slate-500">
            Periode {d.periode?.label} ({mu}). Angka periode berjalan (kumulatif), bukan disetahunkan.
            {d.kurs && <> Kurs USD/IDR terakhir {angka(d.kurs.nilai, 0)}.</>}
          </p>
          <TabelSensitivitas s={s} mu={mu} />
          <ul className="mt-3 list-disc space-y-0.5 pl-5 text-xs text-slate-500">
            {s.catatan.map((c) => <li key={c} className="text-amber-700">{c}</li>)}
            <li>{s.asumsi}</li>
          </ul>
        </Card>
      )}

      {adaTren && (
        <Card judul="Perkembangan pangsa dolar (USD) antar periode">
          <GrafikKeuangan
            label={r.map((x) => x.label)}
            jenis="garis" mode="persen"
            seri={[
              { kunci: 'p', nama: 'Pendapatan dalam USD', warna: PALET[0], data: r.map((x) => x.pendapatan_usd_persen) },
              { kunci: 'b', nama: 'Biaya dalam USD', warna: PALET[1], data: r.map((x) => x.biaya_usd_persen) },
              { kunci: 'u', nama: 'Utang dalam USD', warna: PALET[2], data: r.map((x) => x.utang_usd_persen) },
            ]}
          />
        </Card>
      )}
    </div>
  )
}

function BlokKartu({ b, mu }: { b: BlokKontribusi; mu: string }) {
  const k = b.konsentrasi
  const maks = Math.max(...b.segmen.map((x) => x.persen ?? 0), 1)
  return (
    <Card
      judul={`${NAMA_ITEM[b.item] ?? b.item} menurut ${NAMA_KAT[b.kategori] ?? b.kategori}`}
      aksi={k.label && <Badge warna={LABEL_KONSENTRASI[k.label]}>konsentrasi {k.label.toLowerCase()}</Badge>}
    >
      <div className="mb-2 text-xs text-slate-500">
        Total rincian {uang(b.total, 1, mu)}
        {b.cakupan_persen !== null && <> ({angka(b.cakupan_persen, 0)}% dari angka laporan)</>}
        {k.top1_persen !== null && <> · terbesar {angka(k.top1_persen, 1)}%, tiga terbesar {angka(k.top3_persen, 1)}%</>}
      </div>
      <div className="space-y-2">
        {b.segmen.map((x, i) => (
          <div key={x.nama}>
            <div className="flex items-baseline justify-between gap-2 text-sm">
              <span className="font-medium text-slate-800">{x.nama}</span>
              <span className="tabular-nums text-slate-600">
                {uang(x.nominal, 1, mu)} · <b>{x.persen === null ? '—' : `${angka(x.persen, 1)}%`}</b>
                {x.selisih_pangsa_pp !== null && (
                  <span className={`ml-2 text-xs ${x.selisih_pangsa_pp >= 0 ? 'text-emerald-700' : 'text-rose-600'}`}>
                    {x.selisih_pangsa_pp >= 0 ? '▲' : '▼'} {angka(Math.abs(x.selisih_pangsa_pp), 1)} pp
                  </span>
                )}
              </span>
            </div>
            <div className="mt-0.5 h-2 w-full rounded bg-slate-100">
              <div className="h-2 rounded" style={{ width: `${((x.persen ?? 0) / maks) * 100}%`, background: PALET[i % PALET.length] }} />
            </div>
            {(x.kuantitas !== null || x.pertumbuhan_persen !== null) && (
              <div className="mt-0.5 text-xs text-slate-500">
                {x.kuantitas !== null && <>Volume {angka(x.kuantitas, 1)} {x.satuan ?? ''}{x.harga_rata_rata !== null && <> · harga rata-rata {angka(x.harga_rata_rata, 2)}</>}</>}
                {x.pertumbuhan_persen !== null && <>{x.kuantitas !== null && ' · '}nominal {persen(x.pertumbuhan_persen, 1)} vs periode pembanding</>}
              </div>
            )}
          </div>
        ))}
      </div>
    </Card>
  )
}

function Kontribusi({ d }: { d: SegmenRespons }) {
  const mu = d.periode?.mata_uang ?? 'IDR'
  const n = d.negara_terbesar
  return (
    <div className="space-y-4">
      {n && (
        <div className="rounded-lg border border-sky-200 bg-sky-50 px-4 py-3 text-sm text-sky-900">
          Kontributor penjualan terbesar: <b>{n.nama}</b> ({angka(n.persen, 1)}% dari rincian wilayah).
          {d.periode?.pembanding && <> Tanda ▲▼ membandingkan pangsa dengan {d.periode.pembanding}.</>}
        </div>
      )}
      {d.kontribusi.length === 0 ? <Empty teks="Belum ada rincian segmen bernominal." /> : d.kontribusi.map((b) => <BlokKartu key={`${b.item}-${b.kategori}`} b={b} mu={mu} />)}
    </div>
  )
}

function Margin({ d }: { d: SegmenRespons }) {
  const mu = d.periode?.mata_uang ?? 'IDR'
  if (d.margin_segmen.length === 0) {
    return <Empty teks="Margin per segmen butuh baris Pendapatan dan Beban pokok dengan nama segmen dan kategori yang sama." />
  }
  return (
    <div className="space-y-4">
      {d.margin_segmen.map((m) => (
        <Card key={m.kategori} judul={`Margin laba kotor menurut ${NAMA_KAT[m.kategori] ?? m.kategori}`}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-xs uppercase text-slate-500">
                  <th className="px-2 py-1 text-left">Segmen</th>
                  <th className="px-2 py-1 text-right">Pendapatan</th>
                  <th className="px-2 py-1 text-right">Beban pokok</th>
                  <th className="px-2 py-1 text-right">Laba kotor</th>
                  <th className="px-2 py-1 text-right">Margin</th>
                </tr>
              </thead>
              <tbody>
                {m.segmen.map((x) => (
                  <tr key={x.nama} className="border-t border-slate-100">
                    <td className="px-2 py-1.5 font-medium">{x.nama}</td>
                    <td className="px-2 py-1.5 text-right tabular-nums">{uang(x.penjualan, 1, mu)}</td>
                    <td className="px-2 py-1.5 text-right tabular-nums">{uang(x.cogs, 1, mu)}</td>
                    <td className="px-2 py-1.5 text-right tabular-nums">{uang(x.laba_kotor, 1, mu)}</td>
                    <td className={`px-2 py-1.5 text-right font-semibold tabular-nums ${x.margin_persen !== null && x.margin_persen < 0 ? 'text-rose-600' : ''}`}>
                      {x.margin_persen === null ? '—' : persen(x.margin_persen, 1)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      ))}
    </div>
  )
}

export default function SegmenPanel({ kode }: { kode: string }) {
  const [laporan, setLaporan] = useState<number | null>(null)
  const [tab, setTab] = useState<Id>('kurs')
  const q = useSegmen(kode, laporan)
  return (
    <Muat q={q}>
      {(d) => {
        if (!d.tersedia) {
          return (
            <div className="space-y-3">
              <Card judul="Segmen & eksposur kurs">
                <p className="text-sm text-slate-600">{d.pesan}</p>
                <p className="mt-2 text-sm">
                  <a className="text-sky-700 underline" href="#/impor">Impor file Excel IDX</a>
                  {' · '}
                  <button type="button" className="text-sky-700 underline" onClick={keEditorRincian}>Isi manual di bawah</button>
                </p>
              </Card>
              <EksposurKursPdf k={d.catatan_pdf?.kurs_pdf} periode={d.catatan_pdf?.periode} galat={d.catatan_pdf?.galat_kurs_pdf} />
              <PendapatanPdf p={d.catatan_pdf?.pendapatan_pdf} periode={d.catatan_pdf?.periode} />
              <PdfCatatan p={d.catatan_pdf} kosongBreakdown />
              <RincianEditor kode={kode} />
            </div>
          )
        }
        return (
          <div className="space-y-3">
            <Petunjuk>
              Rincian ini dibaca dari catatan atas laporan keuangan (produk, domestik/ekspor, pelanggan, utang per mata uang) dan dari
              baris yang Anda isi di kotak “Isi / ubah rincian laporan” di bawah. Hasilnya <b>indikasi</b>, bukan angka resmi per mata uang.
            </Petunjuk>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <SubTabs tabs={TAB} aktif={tab} onPilih={setTab} />
              <label className="text-xs text-slate-600">Periode{' '}
                <select className="rounded border border-slate-300 px-2 py-1 text-sm" value={d.periode?.id ?? ''}
                  onChange={(e) => setLaporan(Number(e.target.value))}>
                  {d.periode_tersedia.map((p) => <option key={p.id} value={p.id}>{p.label} ({p.mata_uang})</option>)}
                </select>
              </label>
            </div>
            {tab === 'kurs' && <EksposurKursPdf k={d.catatan_pdf?.kurs_pdf} periode={d.catatan_pdf?.periode} galat={d.catatan_pdf?.galat_kurs_pdf} />}
            {tab === 'kurs' && <Kurs d={d} />}
            {tab === 'kontribusi' && <PendapatanPdf p={d.catatan_pdf?.pendapatan_pdf} periode={d.catatan_pdf?.periode} />}
            {tab === 'kontribusi' && <Kontribusi d={d} />}
            {tab === 'margin' && <Margin d={d} />}
            <PdfCatatan p={d.catatan_pdf} jenis={tab === 'kurs' ? 'mata_uang_asing' : 'segmen'} />
            <RincianEditor key={d.periode?.id} kode={kode} laporanId={d.periode?.id} />
          </div>
        )
      }}
    </Muat>
  )
}
