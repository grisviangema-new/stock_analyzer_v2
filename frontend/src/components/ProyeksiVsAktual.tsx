import { useDaftar } from '@/hooks/useApi'
import { Badge, Card } from '@/components/ui'
import { angka, keAngka, persen, uang, warnaTanda } from '@/lib/format'
import { bandingkan, type HasilBanding, type NilaiBanding, type Posisi } from '@/lib/akurasiProyeksi'
import type { SknId } from '@/lib/analisisHitung'
import type { PeriodeKeuangan } from '@/lib/types'

type Rec = Record<string, unknown>
const SKN: { id: SknId; nama: string }[] = [{ id: 'BEAR', nama: 'Bear' }, { id: 'BASE', nama: 'Base' }, { id: 'BULL', nama: 'Bull' }]
const num = (r: Rec, k: string): number | null => keAngka(r[k] as string | number | null | undefined)

const POSISI: Record<Exclude<Posisi, null>, { teks: string; warna: 'hijau' | 'biru' | 'kuning' | 'abu' }> = {
  DALAM: { teks: 'dalam rentang', warna: 'hijau' },
  ATAS: { teks: 'di atas rentang', warna: 'biru' },
  BAWAH: { teks: 'di bawah rentang', warna: 'kuning' },
  TUNGGAL: { teks: 'satu skenario', warna: 'abu' },
}
const NILAI = { AKURAT: { teks: 'akurat', warna: 'hijau' }, CUKUP: { teks: 'cukup dekat', warna: 'kuning' }, MELESET: { teks: 'meleset', warna: 'merah' } } as const

/** Proyeksi satu baris -> angka penuh dalam mata uang tampilan periode dasarnya. */
function dariProyeksi(r: Rec, dasar: PeriodeKeuangan): NilaiBanding {
  const skala = keAngka(dasar.skala) ?? 1
  const faktor = dasar.kurs ? (dasar.mata_uang === 'IDR' ? dasar.kurs : 1 / dasar.kurs) : 1
  const p = (k: string) => { const v = num(r, k); return v === null ? null : v * skala * faktor }
  return { pendapatan: p('asumsi_penjualan'), cogs: p('asumsi_cogs'), labaKotor: p('proyeksi_laba_kotor'), labaBersih: p('asumsi_laba_bersih'), eps: num(r, 'proyeksi_eps') }
}

function dariAktual(a: PeriodeKeuangan, kurs: number | null): NilaiBanding {
  const induk = keAngka(a.laba_rugi.laba_bersih_induk)
  const saham = keAngka(a.neraca.saham)
  const indukIdr = induk === null ? null : a.mata_uang === 'IDR' ? induk : kurs ? induk * kurs : null
  return {
    pendapatan: keAngka(a.laba_rugi.penjualan), cogs: keAngka(a.laba_rugi.cogs), labaKotor: keAngka(a.laba_rugi.laba_kotor),
    labaBersih: keAngka(a.laba_rugi.laba_bersih), eps: indukIdr !== null && saham && saham > 0 ? indukIdr / saham : null,
  }
}

function Tahun({ tahun, rows, semua, kurs }: { tahun: number; rows: Rec[]; semua: PeriodeKeuangan[]; kurs: number | null }) {
  const dasarDari = (r: Rec) => semua.find((p) => p.laporan_id === Number(r.laporan_historis))
  const proy: Partial<Record<SknId, NilaiBanding>> = {}
  let dasar: PeriodeKeuangan | undefined
  let hilang = 0
  for (const s of SKN) {
    const r = rows.find((x) => x.skenario === s.id)
    if (!r) continue
    const d = dasarDari(r)
    if (!d) { hilang++; continue }
    if (!dasar) dasar = d
    proy[s.id] = dariProyeksi(r, d)
  }
  const dalamTahun = semua.filter((p) => p.tahun === tahun).sort((a, b) => b.bulan - a.bulan)
  const aktual = dalamTahun[0] // laporan tahunan bila ada, kalau tidak periode terbaru tahun itu (kumulatif)
  const sama = Boolean(aktual && dasar && aktual.mata_uang === dasar.mata_uang)
  const hasil: HasilBanding | null = aktual && dasar && sama ? bandingkan(proy, dariAktual(aktual, kurs), aktual.bulan) : null
  const mu = aktual?.mata_uang ?? dasar?.mata_uang ?? 'IDR'
  const penuh = aktual?.bulan === 12
  const fmt = (kunci: string, v: number | null | undefined) => (v === null || v === undefined ? '—' : kunci === 'eps' ? angka(v, 1) : uang(v, 1, mu))

  return (
    <Card
      judul={`Proyeksi ${tahun} vs realisasi`}
      aksi={(
        <div className="flex flex-wrap items-center gap-2">
          {!aktual && <Badge>belum ada laporan {tahun}</Badge>}
          {aktual && penuh && <Badge warna="biru">realisasi tahunan {tahun}</Badge>}
          {aktual && !penuh && <Badge warna="kuning">realisasi sementara {aktual.bulan} bulan ({aktual.periode})</Badge>}
          {hasil?.nilai && <Badge warna={NILAI[hasil.nilai].warna}>{NILAI[hasil.nilai].teks} · rata-rata selisih {angka(hasil.rataSelisih, 1)}%</Badge>}
        </div>
      )}
    >
      {aktual && dasar && !sama && (
        <p className="mb-2 rounded bg-amber-50 px-2 py-1.5 text-xs text-amber-800">
          Proyeksi dibuat dalam {dasar.mata_uang} sedangkan laporan {tahun} dalam {aktual.mata_uang}. Ubah “Mata uang tampilan” di atas ke Rupiah atau Dolar AS agar bisa dibandingkan.
        </p>
      )}
      {hilang > 0 && <p className="mb-2 text-xs text-amber-700">{hilang} skenario memakai laporan dasar yang tidak ada di daftar periode, jadi dilewati.</p>}
      <div className="overflow-x-auto">
        <table className="min-w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-left text-xs text-slate-500">
              <th className="px-2 py-1.5 font-medium">Pos</th>
              {SKN.filter((s) => proy[s.id]).map((s) => <th key={s.id} className="px-2 py-1.5 text-right font-medium">{s.nama}{hasil && !penuh ? ` (× ${aktual?.bulan}/12)` : ''}</th>)}
              <th className="px-2 py-1.5 text-right font-medium">Aktual{aktual ? ` ${aktual.label}` : ''}</th>
              <th className="px-2 py-1.5 text-right font-medium">Selisih vs {proy.BASE ? 'Base' : 'rata-rata'}</th>
              <th className="px-2 py-1.5 font-medium">Posisi aktual</th>
            </tr>
          </thead>
          <tbody>
            {(hasil?.baris ?? []).map((b) => (
              <tr key={b.kunci} className="border-b border-slate-50">
                <td className="px-2 py-1.5">{b.nama}</td>
                {SKN.filter((s) => proy[s.id]).map((s) => (
                  <td key={s.id} className={`px-2 py-1.5 text-right tabular-nums ${b.terdekat === s.id ? 'font-semibold text-slate-900' : 'text-slate-600'}`}>
                    {fmt(b.kunci, b.target[s.id])}
                  </td>
                ))}
                <td className="px-2 py-1.5 text-right font-medium tabular-nums">{fmt(b.kunci, b.aktual)}</td>
                <td className={`px-2 py-1.5 text-right tabular-nums ${b.kunci === 'cogs' ? 'text-slate-600' : warnaTanda(b.selisihPersen)}`}>{b.selisihPersen === null ? '—' : persen(b.selisihPersen, 1)}</td>
                <td className="px-2 py-1.5">{b.posisi ? <Badge warna={POSISI[b.posisi].warna}>{POSISI[b.posisi].teks}{b.terdekat && b.posisi !== 'TUNGGAL' ? ` · dekat ${SKN.find((s) => s.id === b.terdekat)?.nama}` : ''}</Badge> : '—'}</td>
              </tr>
            ))}
            {!hasil && (
              <>
                {[['Pendapatan', 'pendapatan'], ['Laba bersih', 'labaBersih'], ['EPS (Rp)', 'eps']].map(([nama, k]) => (
                  <tr key={k} className="border-b border-slate-50">
                    <td className="px-2 py-1.5">{nama}</td>
                    {SKN.filter((s) => proy[s.id]).map((s) => <td key={s.id} className="px-2 py-1.5 text-right tabular-nums text-slate-600">{fmt(k, proy[s.id]?.[k as keyof NilaiBanding])}</td>)}
                    <td className="px-2 py-1.5 text-right text-slate-400">—</td><td className="px-2 py-1.5 text-right text-slate-400">—</td><td />
                  </tr>
                ))}
              </>
            )}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-slate-500">
        Selisih = (aktual − {proy.BASE ? 'Base' : 'rata-rata skenario'}) ÷ |{proy.BASE ? 'Base' : 'rata-rata'}|. Nilai dalam huruf tebal = skenario yang paling dekat dengan aktual.
        Penilaian dari rata-rata selisih mutlak pendapatan, laba kotor, laba bersih, dan EPS: ≤ 10% akurat, ≤ 25% cukup dekat, di atasnya meleset.
        {!penuh && aktual && <> Tahun {tahun} belum selesai, jadi target dikali {aktual.bulan}/12 (anggapan sebaran merata sepanjang tahun; pola musiman tidak diperhitungkan).</>}
        {' '}EPS aktual = laba bersih pemilik induk ÷ saham beredar{mu !== 'IDR' ? ', dikonversi ke Rp dengan kurs tampilan' : ''}.
      </p>
    </Card>
  )
}

/** Proyeksi laba rugi (Data Valuasi & analisis) disandingkan dengan laporan aktual per tahun proyeksi. */
export default function ProyeksiVsAktual({ kode, semua, kurs }: { kode: string; semua: PeriodeKeuangan[]; kurs: number | null }) {
  const q = useDaftar<Rec>('proyeksi', { emiten_kode: kode })
  const rows = q.data ?? []
  if (q.isPending || q.error) return null
  if (rows.length === 0) {
    return (
      <Card judul="Proyeksi vs realisasi">
        <p className="text-sm text-slate-500">Belum ada proyeksi laba rugi untuk {kode}. Buat di tab Valuasi &amp; analisis → Proyeksi laba rugi; hasilnya otomatis disandingkan dengan laporan aktual di sini.</p>
      </Card>
    )
  }
  const tahun = [...new Set(rows.map((r) => num(r, 'tahun_proyeksi')))].filter((t): t is number => t !== null).sort((a, b) => b - a)
  return (
    <div className="space-y-4">
      {tahun.map((t) => <Tahun key={t} tahun={t} rows={rows.filter((r) => num(r, 'tahun_proyeksi') === t)} semua={semua} kurs={kurs} />)}
    </div>
  )
}
