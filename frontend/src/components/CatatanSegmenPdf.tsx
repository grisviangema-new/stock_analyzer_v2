import { Badge, Card, Empty } from '@/components/ui'
import { PALET } from '@/components/GrafikKeuangan'
import { angka, uang } from '@/lib/format'
import type { CatatanPdfSegmen, PdfMataUangParsed, PdfSegmenParsed } from '@/lib/types'

const NAMA_CATATAN: Record<string, string> = { segmen: 'Segmen operasi', mata_uang_asing: 'Aset & liabilitas dalam mata uang asing' }
const TH = 'px-2 py-1.5 text-right text-xs font-medium text-slate-500'
const TD = 'px-2 py-1.5 text-right tabular-nums'

function TeksAsli({ c }: { c: CatatanPdfSegmen['catatan'][number] }) {
  return (
    <details className="rounded border border-slate-200">
      <summary className="cursor-pointer px-3 py-2 text-xs font-medium text-slate-600">
        Teks asli catatan {c.nomor}
        {c.halaman_awal ? <span className="ml-2 font-normal text-slate-400">hlm {c.halaman_awal}{c.halaman_akhir && c.halaman_akhir !== c.halaman_awal ? `–${c.halaman_akhir}` : ''}</span> : null}
      </summary>
      <pre className="max-h-96 overflow-auto whitespace-pre border-t border-slate-100 bg-slate-50 p-3 text-[11px] leading-snug text-slate-700">{c.teks}</pre>
    </details>
  )
}

function MataUang({ h }: { h: PdfMataUangParsed }) {
  const pel = h.mata_uang_pelapor ?? 'IDR'
  const u = (v: number | null | undefined) => (v === null || v === undefined ? '—' : uang(v, 1, pel))
  const asli = (v: number | null) => (v === null ? '—' : angka(v, 0))
  const ada = (k: 'aset_eq' | 'liab_eq' | 'liab_asli') => h.mata_uang.some((m) => m[k] !== null)
  const t = h.terpapar
  const netoAda = h.mata_uang.some((m) => m.neto_eq !== null && m.neto_eq !== undefined)
  return (
    <div className="space-y-3">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[480px] text-sm">
          <thead>
            <tr className="border-b border-slate-200">
              <th className="px-2 py-1.5 text-left text-xs font-medium text-slate-500">Mata uang</th>
              <th className={TH}>Aset (jumlah asli)</th>
              {ada('liab_asli') && <th className={TH}>Liabilitas (jumlah asli)</th>}
              {ada('aset_eq') && <th className={TH}>Aset (ekuivalen {pel === 'USD' ? 'US$' : 'Rp'})</th>}
              {ada('liab_eq') && <th className={TH}>Liabilitas (ekuivalen)</th>}
              {netoAda && <th className={TH}>Neto (ekuivalen)</th>}
            </tr>
          </thead>
          <tbody>
            {h.mata_uang.map((m) => (
              <tr key={m.kode} className="border-b border-slate-100">
                <td className="px-2 py-1.5 font-medium">{m.kode}</td>
                <td className={TD}>{asli(m.aset_asli)}</td>
                {ada('liab_asli') && <td className={TD}>{asli(m.liab_asli)}</td>}
                {ada('aset_eq') && <td className={TD}>{u(m.aset_eq)}</td>}
                {ada('liab_eq') && <td className={TD}>{u(m.liab_eq)}</td>}
                {netoAda && <td className={`${TD} ${(m.neto_eq ?? 0) < 0 ? 'text-rose-600' : ''}`}>{m.neto_eq === null || m.neto_eq === undefined ? '—' : u(m.neto_eq)}</td>}
              </tr>
            ))}
            <tr className="bg-slate-50 font-semibold">
              <td className="px-2 py-1.5">Total ekuivalen</td>
              <td className={TD} colSpan={1 + (ada('liab_asli') ? 1 : 0)}>
                Aset {u(h.total.aset_eq)}{h.total.liab_eq !== null && <> · Liabilitas {u(h.total.liab_eq)}</>}
              </td>
              <td className={TD} colSpan={(ada('aset_eq') ? 1 : 0) + (ada('liab_eq') ? 1 : 0) + (netoAda ? 1 : 0) || 1}>
                {h.total.neto_eq !== null && <>{h.total.neto_eq >= 0 ? 'Aset' : 'Liabilitas'} bersih {u(Math.abs(h.total.neto_eq))}</>}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      {h.format === 'kolom' && (
        <p className="text-xs text-slate-500">PDF ini hanya memberi ekuivalen total semua mata uang, bukan per mata uang.</p>
      )}
      {h.format === 'kolom_eq' && (
        <p className="text-xs text-slate-500">
          Ekuivalen per mata uang dalam {pel === 'USD' ? 'dolar AS' : 'rupiah'} dibaca dari kolom tabel; neto = aset − liabilitas.
          {h.mata_uang.some((m) => m.kurs_implisit) && ' Kurs implisit = ekuivalen ÷ jumlah asli, untuk memeriksa bahwa angka terbaca benar.'}
        </p>
      )}
      {t && h.sensitivitas && (
        <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm">
          <div className="mb-1 text-xs font-medium text-slate-600">
            Posisi bersih {t.nama}: {t.neto_eq >= 0 ? 'aset' : 'liabilitas'} {u(Math.abs(t.neto_eq))}.
            {' '}Dampak pada nilai posisi ini bila rupiah melemah (sebelum pajak):
          </div>
          <div className="flex flex-wrap gap-x-6 gap-y-1">
            {h.sensitivitas.map((s) => (
              <span key={s.rupiah_melemah_persen} className="tabular-nums">
                {s.rupiah_melemah_persen}%: <b className={s.dampak >= 0 ? 'text-emerald-700' : 'text-rose-600'}>{s.dampak >= 0 ? '+' : '−'}{u(Math.abs(s.dampak))}</b>
              </span>
            ))}
          </div>
          <p className="mt-1 text-xs text-slate-500">
            {pel === 'IDR'
              ? 'Semua mata uang asing dianggap searah dengan dolar terhadap rupiah. Estimasi kasar, bukan angka laporan.'
              : 'Hanya posisi dalam rupiah yang dihitung (laporan dalam dolar). Estimasi kasar, bukan angka laporan.'}
          </p>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
        {h.periode && <span>Posisi {h.periode}.</span>}
        {h.cocok === true && <Badge warna="hijau">jumlah baris cocok dengan total</Badge>}
        {h.cocok === false && <Badge warna="kuning">jumlah baris tidak persis sama dengan total, periksa teks asli</Badge>}
        {h.peringatan.map((x) => <Badge key={x} warna="kuning">{x}</Badge>)}
      </div>
    </div>
  )
}

function Segmen({ h }: { h: PdfSegmenParsed }) {
  const mu = h.mata_uang ?? 'IDR'
  const u = (v: number | null | undefined) => (v === null || v === undefined ? '—' : uang(v, 1, mu))
  const total = h.produk.reduce((a, p) => a + (p.pendapatan ?? 0), 0)
  const ada = (k: 'beban_pokok' | 'aset' | 'liabilitas' | 'laba') => h.produk.some((p) => p[k] !== undefined && p[k] !== null)
  const maks = Math.max(...h.produk.map((p) => p.pendapatan ?? 0), 1)
  const geo = h.geografi.filter((g) => g.pendapatan)
  const totGeo = geo.reduce((a, g) => a + (g.pendapatan ?? 0), 0)
  return (
    <div className="space-y-4">
      {h.produk.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px] text-sm">
            <thead>
              <tr className="border-b border-slate-200">
                <th className="px-2 py-1.5 text-left text-xs font-medium text-slate-500">Segmen</th>
                <th className={TH}>Pendapatan</th>
                <th className={TH}>Porsi</th>
                {ada('beban_pokok') && <th className={TH}>Margin kotor</th>}
                {ada('laba') && <th className={TH}>Laba segmen</th>}
                {ada('aset') && <th className={TH}>Aset</th>}
                {ada('liabilitas') && <th className={TH}>Liabilitas</th>}
              </tr>
            </thead>
            <tbody>
              {h.produk.map((p, i) => {
                const margin = p.pendapatan && p.beban_pokok !== undefined ? ((p.pendapatan - Math.abs(p.beban_pokok)) / p.pendapatan) * 100 : null
                return (
                  <tr key={p.nama} className="border-b border-slate-100 align-top">
                    <td className="px-2 py-1.5">
                      <div className="font-medium">{p.nama}</div>
                      <div className="mt-1 h-1.5 w-full rounded bg-slate-100">
                        <div className="h-1.5 rounded" style={{ width: `${((p.pendapatan ?? 0) / maks) * 100}%`, background: PALET[i % PALET.length] }} />
                      </div>
                    </td>
                    <td className={TD}>{u(p.pendapatan)}</td>
                    <td className={TD}>{total ? `${angka(((p.pendapatan ?? 0) / total) * 100, 1)}%` : '—'}</td>
                    {ada('beban_pokok') && <td className={TD}>{margin === null ? '—' : `${angka(margin, 1)}%`}</td>}
                    {ada('laba') && <td className={`${TD} ${(p.laba ?? 0) < 0 ? 'text-rose-600' : ''}`}>{u(p.laba)}</td>}
                    {ada('aset') && <td className={TD}>{u(p.aset)}</td>}
                    {ada('liabilitas') && <td className={TD}>{u(p.liabilitas)}</td>}
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
      {geo.length > 0 && (
        <div>
          <div className="mb-1 text-xs font-medium text-slate-600">Pendapatan menurut wilayah</div>
          <div className="space-y-1.5">
            {geo.map((g, i) => (
              <div key={g.nama}>
                <div className="flex justify-between gap-2 text-sm">
                  <span className="font-medium">{g.nama}</span>
                  <span className="tabular-nums text-slate-600">{u(g.pendapatan)} · <b>{totGeo ? `${angka(((g.pendapatan ?? 0) / totGeo) * 100, 1)}%` : '—'}</b></span>
                </div>
                <div className="mt-0.5 h-1.5 w-full rounded bg-slate-100">
                  <div className="h-1.5 rounded" style={{ width: `${totGeo ? ((g.pendapatan ?? 0) / totGeo) * 100 : 0}%`, background: PALET[i % PALET.length] }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
        {h.periode && <span>Periode {h.periode}.</span>}
        {h.konsolidasi.pendapatan !== undefined && <span>Pendapatan konsolidasi {u(h.konsolidasi.pendapatan)}.</span>}
        {h.cocok.pendapatan === true && <Badge warna="hijau">jumlah segmen cocok dengan konsolidasi</Badge>}
        {h.cocok.pendapatan === false && <Badge warna="kuning">jumlah segmen berbeda dari konsolidasi, periksa teks asli</Badge>}
        {h.peringatan.map((x) => <Badge key={x} warna="kuning">{x}</Badge>)}
      </div>
    </div>
  )
}

/** Catatan segmen / mata uang asing dari PDF laporan keuangan terbaru: tabel hasil baca program + teks asli sebagai pembanding. */
export default function PdfCatatan({ p, jenis, kosongBreakdown }: {
  p: CatatanPdfSegmen | null | undefined
  jenis?: 'segmen' | 'mata_uang_asing'
  kosongBreakdown?: boolean
}) {
  if (!p) return null
  const daftar = p.catatan.filter((c) => !jenis || c.kategori === jenis)
  const judul = jenis ? NAMA_CATATAN[jenis] : 'Segmen & mata uang asing'
  return (
    <Card
      judul={<>{judul} · dari PDF {p.periode}</>}
      aksi={p.lebih_baru_dari_breakdown ? <Badge warna="kuning">Lebih baru dari Breakdown</Badge> : <Badge warna="hijau">Sama dengan Breakdown</Badge>}
    >
      <p className="mb-3 text-xs text-slate-500">
        {p.lebih_baru_dari_breakdown
          ? 'Dibaca langsung dari catatan PDF; hitungan di atas memakai Breakdown (Excel IDX / isian manual) yang belum memuat periode ini. '
          : 'Pembanding terhadap hitungan di atas. '}
        {kosongBreakdown || !p.lebih_baru_dari_breakdown ? '' : 'Untuk memasukkannya ke hitungan eksposur kurs, impor file Excel IDX periode ini.'}
      </p>
      {daftar.length === 0 ? (
        <Empty teks={jenis === 'mata_uang_asing'
          ? 'PDF ini tidak memuat catatan aset & liabilitas mata uang asing yang terbaca.'
          : 'PDF ini tidak memuat catatan segmen yang terbaca.'} />
      ) : (
        <div className="space-y-4">
          {daftar.map((c) => (
            <div key={c.id} className="space-y-2">
              {!jenis && <div className="text-sm font-medium text-slate-700">Catatan {c.nomor} · {NAMA_CATATAN[c.kategori] ?? c.judul_id}</div>}
              {c.parsed
                ? (c.kategori === 'mata_uang_asing' ? <MataUang h={c.parsed as PdfMataUangParsed} /> : <Segmen h={c.parsed as PdfSegmenParsed} />)
                : <p className="rounded border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                    Format tabel catatan {c.nomor} belum dikenali program, jadi ditampilkan sebagai teks asli di bawah.
                  </p>}
              <TeksAsli c={c} />
            </div>
          ))}
        </div>
      )}
    </Card>
  )
}
