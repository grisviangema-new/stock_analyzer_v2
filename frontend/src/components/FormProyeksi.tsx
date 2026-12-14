import { useEffect, useMemo, useState } from 'react'
import { useDaftar, useKeuangan, useSimpan } from '@/hooks/useApi'
import { Button, ErrorBox, Spinner } from '@/components/ui'
import AngkaInput from '@/components/AngkaInput'
import { angka, keAngka, persen, uang } from '@/lib/format'
import { angkaTeksId, hitung } from '@/lib/hitung'
import { hitungSkenario, saranSkenario, type MasukanSkenario, type SknId } from '@/lib/analisisHitung'
import type { PeriodeKeuangan } from '@/lib/types'

type Rec = Record<string, unknown>

const SKN: { id: SknId; nama: string; kepala: string }[] = [
  { id: 'BEAR', nama: 'Bear', kepala: 'bg-rose-50 text-rose-700' },
  { id: 'BASE', nama: 'Base', kepala: 'bg-sky-50 text-sky-700' },
  { id: 'BULL', nama: 'Bull', kepala: 'bg-emerald-50 text-emerald-700' },
]

interface Teks { tumbuh: string; mk: string; mb: string; ap: string; al: string }
const KOSONG: Teks = { tumbuh: '', mk: '', mb: '', ap: '', al: '' }
const SEMUA_KOSONG: Record<SknId, Teks> = { BEAR: KOSONG, BASE: KOSONG, BULL: KOSONG }

const num = (t: string): number | null => {
  if (t.trim() === '') return null
  const h = hitung(t)
  return h.ok ? h.nilai : null
}
const teksDari = (x: number | null, desimal = 1): string => (x === null || !Number.isFinite(x) ? '' : angkaTeksId(Math.round(x * 10 ** desimal) / 10 ** desimal))
/** Tepat 2 desimal (batas DecimalField di server); toFixed menghindari artefak seperti 124191594.34999999. */
const dua = (x: number): string => x.toFixed(2)
const k = (r: Rec, nama: string): number | null => keAngka(r[nama] as string | number | null | undefined)

interface Dasar {
  p: PeriodeKeuangan
  skala: number
  mataUang: string
  penjualan: number | null
  cogs: number | null
  labaBersih: number | null
  labaInduk: number | null
  saham: number | null
}

function dasarDari(p: PeriodeKeuangan): Dasar {
  return {
    p,
    skala: keAngka(p.skala) ?? 1,
    mataUang: p.mata_uang || 'IDR',
    penjualan: keAngka(p.laba_rugi.penjualan),
    cogs: keAngka(p.laba_rugi.cogs),
    labaBersih: keAngka(p.laba_rugi.laba_bersih),
    labaInduk: keAngka(p.laba_rugi.laba_bersih_induk),
    saham: keAngka(p.neraca.saham),
  }
}

const labelPeriode = (p: PeriodeKeuangan) => `${p.tahun} ${p.periode} (${p.bulan} bulan)`

/** Formulir proyeksi laba rugi tiga skenario sekaligus: isi pertumbuhan & margin, angka rupiah dan EPS dihitung otomatis. */
export default function FormProyeksi({ kode, awalLaporan, awalTahun, onSelesai, onBatal }: {
  kode: string
  awalLaporan?: number | null
  awalTahun?: number | null
  onSelesai: () => void
  onBatal: () => void
}) {
  const ke = useKeuangan(kode)
  const ada = useDaftar<Rec>('proyeksi', { emiten_kode: kode })
  const { simpan } = useSimpan('proyeksi')

  const periode = useMemo(
    () => (ke.data?.periode ?? []).filter((p) => p.laporan_id !== null && keAngka(p.laba_rugi.penjualan) !== null)
      .sort((a, b) => b.tahun - a.tahun || b.bulan - a.bulan),
    [ke.data],
  )
  const [lap, setLap] = useState<number | null>(awalLaporan ?? null)
  const [tahun, setTahun] = useState<number | null>(awalTahun ?? null)
  const [setahunkan, setSetahunkan] = useState(false)
  const [pakaiCogs, setPakaiCogs] = useState(true)
  const [isi, setIsi] = useState<Record<SknId, Teks>>(SEMUA_KOSONG)
  const [galat, setGalat] = useState<unknown>(null)
  const [sibuk, setSibuk] = useState(false)

  const dasar = useMemo(() => {
    const p = periode.find((x) => x.laporan_id === lap)
    return p ? dasarDari(p) : null
  }, [periode, lap])
  const baris = useMemo(() => ada.data ?? [], [ada.data])

  function pilihLaporan(id: number, tahunBaru?: number | null) {
    const p = periode.find((x) => x.laporan_id === id)
    if (!p) return
    const d = dasarDari(p)
    setLap(id)
    setTahun(tahunBaru ?? p.tahun + 1)
    setSetahunkan(p.bulan < 12)
    setPakaiCogs(ke.data?.rasio_standar !== false && (d.cogs ?? 0) > 0)
  }

  // dasar bawaan: laporan tahunan terbaru (Q4); bila belum ada, periode terbaru yang disetahunkan
  useEffect(() => {
    if (lap !== null || periode.length === 0) return
    const q4 = periode.find((p) => p.periode === 'Q4') ?? periode[0]
    pilihLaporan(q4.laporan_id as number, awalTahun)
  }, [periode]) // eslint-disable-line react-hooks/exhaustive-deps

  // isi kembali dari proyeksi yang sudah tersimpan untuk laporan + tahun ini
  const kunciAda = baris.map((r) => `${r.id}:${r.updated_at ?? ''}`).join('|')
  useEffect(() => {
    if (!dasar || tahun === null) return
    const faktor = setahunkan && dasar.p.bulan < 12 ? 12 / dasar.p.bulan : 1
    const dasarPend = dasar.penjualan === null ? null : dasar.penjualan * faktor
    const baru: Record<SknId, Teks> = { BEAR: KOSONG, BASE: KOSONG, BULL: KOSONG }
    for (const r of baris) {
      if (Number(r.laporan_historis) !== lap || k(r, 'tahun_proyeksi') !== tahun) continue
      const id = String(r.skenario) as SknId
      if (!(id in baru)) continue
      const pend = k(r, 'asumsi_penjualan'), cogs = k(r, 'asumsi_cogs'), lb = k(r, 'asumsi_laba_bersih')
      if (pend === null || lb === null) continue
      const penuh = pend * dasar.skala
      baru[id] = {
        tumbuh: dasarPend && dasarPend !== 0 ? teksDari((penuh / dasarPend - 1) * 100) : '',
        mk: cogs !== null && pend !== 0 ? teksDari((1 - cogs / pend) * 100) : '',
        mb: pend !== 0 ? teksDari((lb / pend) * 100) : '',
        ap: String(r.alasan_penjualan ?? ''),
        al: String(r.alasan_laba_bersih ?? ''),
      }
      if (cogs === null) setPakaiCogs(false)
    }
    setIsi(baru)
  }, [lap, tahun, kunciAda]) // eslint-disable-line react-hooks/exhaustive-deps

  if (ke.isPending || ada.isPending) return <Spinner teks="Memuat laporan historis…" />
  if (ke.error) return <ErrorBox error={ke.error} />
  if (ada.error) return <ErrorBox error={ada.error} />
  if (periode.length === 0 || !dasar || tahun === null) {
    return (
      <div className="space-y-3">
        <p className="text-sm text-slate-600">Belum ada laporan keuangan untuk emiten ini, jadi proyeksi belum bisa dibuat. Impor laporan keuangan dulu.</p>
        <Button varian="abu" onClick={onBatal}>Kembali</Button>
      </div>
    )
  }

  const faktor = setahunkan && dasar.p.bulan < 12 ? 12 / dasar.p.bulan : 1
  const dasarPend = dasar.penjualan === null ? 0 : dasar.penjualan * faktor
  const kurs = ke.data?.kurs
  const kursIdr = dasar.mataUang === 'IDR' ? 1 : kurs && kurs.pasangan.toUpperCase().startsWith(dasar.mataUang) ? kurs.nilai : null
  const rasioInduk = dasar.labaBersih && dasar.labaInduk !== null && dasar.labaBersih > 0 && dasar.labaInduk / dasar.labaBersih > 0 && dasar.labaInduk / dasar.labaBersih <= 1.5
    ? dasar.labaInduk / dasar.labaBersih : 1
  const mu = dasar.mataUang
  const fmt = (n: number | null) => (n === null ? '—' : uang(n, 1, mu))

  const masukan = (t: Teks): MasukanSkenario => ({ tumbuh: num(t.tumbuh), marginKotor: num(t.mk), marginBersih: num(t.mb) })
  const hasil = (id: SknId) => hitungSkenario(dasarPend, masukan(isi[id]), { pakaiCogs, rasioInduk, kursIdr, saham: dasar.saham })

  // acuan historis: tahun penuh (Q4) terakhir
  const q4Semua = periode.filter((p) => p.periode === 'Q4').sort((a, b) => a.tahun - b.tahun)
  const sejarah = q4Semua.slice(-3).map((p) => {
    const pend = keAngka(p.laba_rugi.penjualan), cogs = keAngka(p.laba_rugi.cogs), lb = keAngka(p.laba_rugi.laba_bersih)
    const lalu = q4Semua.find((x) => x.tahun === p.tahun - 1)
    const bedaMu = Boolean(lalu) && lalu?.mata_uang !== p.mata_uang // pendapatan beda mata uang tidak bisa dibandingkan
    const pendLalu = lalu && !bedaMu ? keAngka(lalu.laba_rugi.penjualan) : null
    return {
      tahun: p.tahun,
      bedaMu,
      tumbuh: pend !== null && pendLalu !== null && pendLalu > 0 ? (pend / pendLalu - 1) * 100 : null,
      kotor: pend && cogs !== null ? (1 - cogs / pend) * 100 : null,
      bersih: pend && lb !== null ? (lb / pend) * 100 : null,
    }
  })
  const terakhir = sejarah[sejarah.length - 1] ?? null
  const marginKotorDasar = dasar.penjualan && dasar.cogs !== null ? (1 - dasar.cogs / dasar.penjualan) * 100 : null
  const marginBersihDasar = dasar.penjualan && dasar.labaBersih !== null ? (dasar.labaBersih / dasar.penjualan) * 100 : null

  const ubah = (id: SknId, kunci: keyof Teks, v: string) => setIsi((s) => ({ ...s, [id]: { ...s[id], [kunci]: v } }))

  function isiSaran() {
    // pertumbuhan di luar -50%..150% dianggap tidak mewakili (mis. lonjakan sekali jalan); saran memakai bawaan 5%
    const g = terakhir?.tumbuh !== null && terakhir?.tumbuh !== undefined && terakhir.tumbuh >= -50 && terakhir.tumbuh <= 150 ? terakhir.tumbuh : null
    const s = saranSkenario(g, terakhir?.kotor ?? marginKotorDasar, terakhir?.bersih ?? marginBersihDasar)
    setIsi((lama) => {
      const baru = { ...lama }
      for (const x of SKN) {
        baru[x.id] = { ...lama[x.id], tumbuh: teksDari(s[x.id].tumbuh), mk: teksDari(s[x.id].marginKotor), mb: teksDari(s[x.id].marginBersih) }
      }
      return baru
    })
  }

  async function simpanSemua() {
    setGalat(null)
    if (tahun === null || !dasar) return
    if (tahun < dasar.p.tahun) { setGalat(new Error('Tahun proyeksi tidak boleh lebih awal dari tahun laporan dasar.')); return }
    const bodies: { id?: number; data: Rec }[] = []
    for (const s of SKN) {
      const t = isi[s.id]
      if (t.tumbuh.trim() === '' && t.mb.trim() === '' && t.mk.trim() === '') continue
      const h = hasil(s.id)
      if (!h) { setGalat(new Error(`Skenario ${s.nama}: isi pertumbuhan pendapatan${pakaiCogs ? ', margin laba kotor,' : ''} dan margin laba bersih (angka atau rumus yang valid), atau kosongkan semuanya.`)); return }
      const m = masukan(t)
      const lama = baris.find((r) => Number(r.laporan_historis) === lap && k(r, 'tahun_proyeksi') === tahun && r.skenario === s.id)
      const per = (x: number) => dua(x / dasar.skala)
      bodies.push({
        id: lama ? Number(lama.id) : undefined,
        data: {
          laporan_historis: lap, tahun_proyeksi: tahun, skenario: s.id,
          asumsi_penjualan: per(h.pendapatan),
          alasan_penjualan: t.ap.trim() || `Pendapatan ${(m.tumbuh ?? 0) >= 0 ? 'tumbuh' : 'turun'} ${angka(Math.abs(m.tumbuh ?? 0), 1)}% dibanding dasar ${labelPeriode(dasar.p)}${faktor !== 1 ? ' (disetahunkan)' : ''}.`,
          asumsi_cogs: h.cogs === null ? null : per(h.cogs),
          alasan_cogs: h.cogs === null ? '' : `Margin laba kotor ${angka(m.marginKotor, 1)}%.`,
          asumsi_laba_bersih: per(h.labaBersih),
          alasan_laba_bersih: t.al.trim() || `Margin laba bersih ${angka(m.marginBersih, 1)}% dari pendapatan proyeksi.`,
          proyeksi_eps: h.eps === null ? null : dua(h.eps),
        },
      })
    }
    if (bodies.length === 0) { setGalat(new Error('Isi minimal satu skenario (pertumbuhan pendapatan dan margin).')); return }
    setSibuk(true)
    try {
      for (const b of bodies) await simpan.mutateAsync({ id: b.id, data: b.data })
      onSelesai()
    } catch (e) {
      setGalat(e)
    } finally {
      setSibuk(false)
    }
  }

  const pilihanTahun = Array.from({ length: 6 }, (_, i) => dasar.p.tahun + i)
  const INPUT = 'rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-sky-500 focus:outline-none'
  const baru = baris.every((r) => !(Number(r.laporan_historis) === lap && k(r, 'tahun_proyeksi') === tahun))

  return (
    <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); void simpanSemua() }}>
      <div className="flex flex-wrap items-end gap-4">
        <label className="text-xs text-slate-600">
          Dasar (laporan historis)<br />
          <select className={`${INPUT} mt-0.5`} value={lap ?? ''} onChange={(e) => pilihLaporan(Number(e.target.value))}>
            {periode.map((p) => <option key={p.laporan_id} value={p.laporan_id as number}>{labelPeriode(p)}{p.periode === 'Q4' ? ' · tahunan' : ''}</option>)}
          </select>
        </label>
        <label className="text-xs text-slate-600">
          Tahun proyeksi<br />
          <select className={`${INPUT} mt-0.5`} value={tahun} onChange={(e) => setTahun(Number(e.target.value))}>
            {pilihanTahun.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </label>
        {dasar.p.bulan < 12 && (
          <label className="flex items-center gap-1.5 text-xs text-slate-600">
            <input type="checkbox" checked={setahunkan} onChange={(e) => setSetahunkan(e.target.checked)} />
            Setahunkan dasar (× 12/{dasar.p.bulan})
          </label>
        )}
        <label className="flex items-center gap-1.5 text-xs text-slate-600">
          <input type="checkbox" checked={pakaiCogs} onChange={(e) => setPakaiCogs(e.target.checked)} />
          Proyeksikan COGS &amp; laba kotor
        </label>
        <span className="rounded-md bg-slate-100 px-2 py-1 text-xs text-slate-600">{baru ? 'Proyeksi baru' : 'Mengubah proyeksi yang tersimpan'}</span>
      </div>

      <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
        <div>
          <b>Dasar {labelPeriode(dasar.p)}{faktor !== 1 ? ' disetahunkan' : ''}:</b>{' '}
          pendapatan {fmt(dasarPend)} · laba bersih {fmt(dasar.labaBersih === null ? null : dasar.labaBersih * faktor)}
          {marginKotorDasar !== null && pakaiCogs ? ` · margin kotor ${persen(marginKotorDasar, 1)}` : ''}
          {marginBersihDasar !== null ? ` · margin bersih ${persen(marginBersihDasar, 1)}` : ''}
        </div>
        {sejarah.length > 0 && (
          <div className="mt-1">
            <b>Tahun penuh (dihitung dari laporan tahunan):</b>{' '}
            {sejarah.map((h) => `${h.tahun}: pendapatan ${h.tumbuh === null ? (h.bedaMu ? '— (mata uang laporan berganti)' : '—') : persen(h.tumbuh, 1)} YoY${pakaiCogs ? `, margin kotor ${h.kotor === null ? '—' : persen(h.kotor, 1)}` : ''}, margin bersih ${h.bersih === null ? '—' : persen(h.bersih, 1)}`).join('  ·  ')}
          </div>
        )}
        {mu !== 'IDR' && <div className="mt-1">Laporan dalam {mu}; angka proyeksi disimpan dalam {mu} (sama dengan laporan), EPS dikonversi ke Rp{kursIdr === null ? ' (kurs tidak tersedia, EPS dilewati)' : ` dengan kurs ${angka(kursIdr, 0)}`}.</div>}
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full text-sm">
          <thead>
            <tr className="text-left text-xs">
              <th className="w-56 px-2 py-1.5 font-medium text-slate-500">Asumsi</th>
              {SKN.map((s) => <th key={s.id} className={`px-2 py-1.5 text-center font-semibold ${s.kepala}`}>{s.nama} case</th>)}
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="px-2 py-1.5 text-slate-700">Pertumbuhan pendapatan (%)<span className="block text-[11px] text-slate-400">dibanding dasar</span></td>
              {SKN.map((s) => <td key={s.id} className="px-2 py-1.5"><AngkaInput value={isi[s.id].tumbuh} onChange={(v) => ubah(s.id, 'tumbuh', v)} /></td>)}
            </tr>
            {pakaiCogs && (
              <tr>
                <td className="px-2 py-1.5 text-slate-700">Margin laba kotor (%)<span className="block text-[11px] text-slate-400">COGS = pendapatan × (1 − margin)</span></td>
                {SKN.map((s) => <td key={s.id} className="px-2 py-1.5"><AngkaInput value={isi[s.id].mk} onChange={(v) => ubah(s.id, 'mk', v)} /></td>)}
              </tr>
            )}
            <tr>
              <td className="px-2 py-1.5 text-slate-700">Margin laba bersih (%)<span className="block text-[11px] text-slate-400">dari pendapatan proyeksi</span></td>
              {SKN.map((s) => <td key={s.id} className="px-2 py-1.5"><AngkaInput value={isi[s.id].mb} onChange={(v) => ubah(s.id, 'mb', v)} /></td>)}
            </tr>
            {([
              ['Pendapatan', (h: ReturnType<typeof hasil>) => fmt(h?.pendapatan ?? null)],
              ...(pakaiCogs ? [['COGS', (h: ReturnType<typeof hasil>) => fmt(h?.cogs ?? null)], ['Laba kotor', (h: ReturnType<typeof hasil>) => fmt(h?.labaKotor ?? null)]] : []),
              ['Laba bersih', (h: ReturnType<typeof hasil>) => fmt(h?.labaBersih ?? null)],
              ['EPS (Rp / lembar)', (h: ReturnType<typeof hasil>) => (h?.eps === null || h === null ? '—' : angka(h.eps, 1))],
            ] as [string, (h: ReturnType<typeof hasil>) => string][]).map(([nama, f]) => (
              <tr key={nama} className="border-t border-slate-100 bg-slate-50/60">
                <td className="px-2 py-1.5 text-slate-500">{nama} <span className="text-[11px] text-slate-400">(otomatis)</span></td>
                {SKN.map((s) => <td key={s.id} className="px-2 py-1.5 text-right tabular-nums text-slate-800">{f(hasil(s.id))}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <details className="rounded-md border border-slate-200 px-3 py-2">
        <summary className="cursor-pointer text-sm font-medium text-slate-700">Alasan asumsi (opsional; bila kosong diisi otomatis dari angka di atas)</summary>
        <div className="mt-2 grid gap-3 md:grid-cols-3">
          {SKN.map((s) => (
            <div key={s.id} className="space-y-2">
              <div className={`rounded px-2 py-0.5 text-xs font-semibold ${s.kepala}`}>{s.nama} case</div>
              <textarea className={`${INPUT} w-full`} rows={2} placeholder="Alasan pertumbuhan pendapatan" value={isi[s.id].ap} onChange={(e) => ubah(s.id, 'ap', e.target.value)} />
              <textarea className={`${INPUT} w-full`} rows={2} placeholder="Alasan margin laba bersih" value={isi[s.id].al} onChange={(e) => ubah(s.id, 'al', e.target.value)} />
            </div>
          ))}
        </div>
      </details>

      {galat !== null && <ErrorBox error={galat} />}
      <div className="flex flex-wrap items-center gap-2">
        <Button type="submit" disabled={sibuk}>{sibuk ? 'Menyimpan…' : 'Simpan proyeksi'}</Button>
        <Button type="button" varian="abu" onClick={isiSaran}>Isi saran dari histori</Button>
        <Button type="button" varian="abu" onClick={onBatal}>Batal</Button>
        <span className="text-xs text-slate-400">Skenario yang dikosongkan tidak disimpan. Kolom angka menerima rumus, mis. 8+2.</span>
      </div>
    </form>
  )
}
