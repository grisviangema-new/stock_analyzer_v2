import { useMemo, useState } from 'react'
import { useDaftar, useKeuangan, useNilaiWajar, useSimpan } from '@/hooks/useApi'
import { Badge, Button, ErrorBox, Spinner } from '@/components/ui'
import AngkaInput from '@/components/AngkaInput'
import { angka, keAngka, persen } from '@/lib/format'
import { angkaTeksId, hitung } from '@/lib/hitung'
import { cariMetode, hitungIntrinsik, hitungMos, METODE } from '@/lib/analisisHitung'

type Rec = Record<string, unknown>

const num = (t: string | undefined | null): number | null => {
  if (t === undefined || t === null || t.trim() === '') return null
  const h = hitung(t)
  return h.ok ? h.nilai : null
}
const teks = (x: number | null | undefined, desimal = 2): string =>
  x === null || x === undefined || !Number.isFinite(x) ? '' : angkaTeksId(Math.round(x * 10 ** desimal) / 10 ** desimal)
/** Tepat 2 desimal (batas DecimalField di server); toFixed menghindari artefak floating point. */
const dua = (x: number): string => x.toFixed(2)
const hariIni = () => new Date().toLocaleDateString('sv-SE') // YYYY-MM-DD, zona waktu lokal
const INPUT = 'rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-sky-500 focus:outline-none'

/** Formulir valuasi: pilih metode, isi beberapa angka, nilai intrinsik + margin of safety dihitung otomatis. */
export default function FormValuasi({ kode, emitenId, rekaman, onSelesai, onBatal }: {
  kode: string
  emitenId: number
  /** valuasi yang diubah; kosong = valuasi baru */
  rekaman?: Rec | null
  onSelesai: () => void
  onBatal: () => void
}) {
  const nw = useNilaiWajar(kode, {})
  const ke = useKeuangan(kode)
  const proyeksi = useDaftar<Rec>('proyeksi', { emiten_kode: kode })
  const { simpan } = useSimpan('valuasi')

  const awalAsumsi = (rekaman?.asumsi_kunci && typeof rekaman.asumsi_kunci === 'object' ? rekaman.asumsi_kunci : null) as Record<string, unknown> | null
  const metodeAwal = rekaman ? String(rekaman.metode ?? 'RELATIVE_PE') : 'RELATIVE_PE'
  const defAwal = cariMetode(metodeAwal)
  const [metode, setMetode] = useState(metodeAwal)
  // isi pengguna; kunci yang belum disentuh memakai nilai bawaan dari data emiten
  const [isi, setIsi] = useState<Record<string, string>>(() => {
    if (!awalAsumsi || !defAwal) return {}
    const o: Record<string, string> = {}
    for (const m of defAwal.masukan) { const v = keAngka(awalAsumsi[m.k] as string | number | null | undefined); if (v !== null) o[m.k] = teks(v, 4) }
    return o
  })
  const adaAsumsiLengkap = Boolean(defAwal && !defAwal.manual && defAwal.masukan.every((m) => keAngka(awalAsumsi?.[m.k] as number | undefined) !== null))
  const [langsung, setLangsung] = useState(Boolean(rekaman) && !adaAsumsiLengkap)
  const [ivLangsung, setIvLangsung] = useState(rekaman ? teks(keAngka(rekaman.nilai_intrinsik as string), 2) : '')
  const [nama, setNama] = useState<string | null>(rekaman ? String(rekaman.nama_skenario ?? '') : null)
  const [tanggal, setTanggal] = useState(rekaman ? String(rekaman.tanggal_valuasi ?? hariIni()) : hariIni())
  const [harga, setHarga] = useState<string | null>(rekaman ? teks(keAngka(rekaman.harga_pasar_saat_ini as string), 2) : null)
  const [targetMos, setTargetMos] = useState(rekaman ? teks(keAngka(rekaman.margin_of_safety_target as string), 2) : '30')
  const [aktif, setAktif] = useState(rekaman ? Boolean(rekaman.is_aktif) : true)
  const [catatan, setCatatan] = useState(rekaman ? String(rekaman.catatan ?? '') : '')
  const [proyeksiId, setProyeksiId] = useState<string>(rekaman && rekaman.proyeksi ? String(rekaman.proyeksi) : '')
  const [galat, setGalat] = useState<unknown>(null)
  const [sibuk, setSibuk] = useState(false)

  const d = nw.data
  const def = cariMetode(metode) ?? METODE[0]

  // laporan dasar: laporan terbaru yang tersedia (tidak bisa dipilih di sini; sama dengan Data Manual bila dikosongkan)
  const laporanDasar = useMemo(() => {
    if (rekaman?.laporan_dasar) return Number(rekaman.laporan_dasar)
    const p = (ke.data?.periode ?? []).filter((x) => x.laporan_id !== null)
    return p.length > 0 ? (p[p.length - 1].laporan_id as number) : null
  }, [ke.data, rekaman])

  const bawaan = useMemo((): Record<string, string> => {
    if (!d || !d.tersedia) return {}
    const roe = keAngka(d.metrik?.roe as number | null)
    const cagr = d.laba_cagr === null || d.laba_cagr === undefined ? null : d.laba_cagr * 100
    const q4 = [...(ke.data?.periode ?? [])].filter((p) => p.periode === 'Q4').sort((a, b) => b.tahun - a.tahun)[0]
    const fcf = q4 ? keAngka(q4.arus_kas.fcf) : null
    const saham = q4 ? keAngka(q4.neraca.saham) : null
    const skala = q4 ? keAngka(q4.skala) ?? 1 : 1
    const kurs = ke.data?.kurs && q4 && q4.mata_uang !== 'IDR' && ke.data.kurs.pasangan.toUpperCase().startsWith(q4.mata_uang) ? ke.data.kurs.nilai : q4 && q4.mata_uang === 'IDR' ? 1 : null
    const fcfPs = fcf !== null && saham && saham > 0 && kurs !== null ? (fcf * skala * kurs) / saham : null
    const per = d.rasio_historis?.per?.rata ?? null
    const pbv = d.rasio_historis?.pbv?.rata ?? null
    return {
      eps: teks(d.eps, 2), bvps: teks(d.bvps, 2), dps: teks(d.dps, 2),
      per: teks(per !== null && per > 0 ? per : 12, 1), pbv: teks(pbv !== null && pbv > 0 ? pbv : 1.5, 2),
      roe: teks(roe, 1), growth: teks(cagr !== null ? Math.min(25, Math.max(5, cagr)) : 10, 1),
      g: '5', k: '12', fcf: teks(fcfPs, 2), g1: '8', gt: '3', r: '12',
    }
  }, [d, ke.data])

  if (nw.isPending || ke.isPending || proyeksi.isPending) return <Spinner teks="Memuat data emiten…" />
  if (nw.error) return <ErrorBox error={nw.error} />
  if (ke.error) return <ErrorBox error={ke.error} />

  const tampil = (kunci: string) => (kunci in isi ? isi[kunci] : bawaan[kunci] ?? '')
  const hargaTampil = harga ?? teks(d?.harga ?? null, 2)
  const namaTampil = nama ?? `${def.nama} ${tanggal.slice(0, 4)}`
  const manual = Boolean(def.manual) || langsung

  const nilaiMasukan: Record<string, number | null> = {}
  for (const m of def.masukan) nilaiMasukan[m.k] = num(tampil(m.k))
  const intrinsik = manual ? num(ivLangsung) : hitungIntrinsik(def.id, nilaiMasukan)
  const hargaNum = num(hargaTampil)
  const target = num(targetMos)
  const mos = hitungMos(intrinsik, hargaNum, target)
  const memenuhi = mos.mos !== null && target !== null && mos.mos >= target

  const baris = proyeksi.data ?? []
  const pilihanEps = baris.filter((r) => keAngka(r.proyeksi_eps as string) !== null)
  const pakaiEps = def.masukan.some((m) => m.k === 'eps')

  function pilihProyeksi(id: string) {
    setProyeksiId(id)
    if (id === '') { setIsi((s) => { const { eps: _, ...sisa } = s; return sisa }); return }
    const r = baris.find((x) => String(x.id) === id)
    const e = r ? keAngka(r.proyeksi_eps as string) : null
    if (e !== null) setIsi((s) => ({ ...s, eps: teks(e, 2) }))
  }

  async function kirim() {
    setGalat(null)
    if (intrinsik === null) {
      setGalat(new Error(manual ? 'Isi nilai intrinsik per lembar saham (angka atau rumus yang valid).' : 'Masukan belum lengkap atau tidak memenuhi syarat rumus (mis. k harus lebih besar dari g, EPS harus positif).'))
      return
    }
    if (hargaNum === null || hargaNum < 0) { setGalat(new Error('Isi harga pasar saat valuasi (Rp).')); return }
    if (target === null || target < 0 || target >= 100) { setGalat(new Error('Target margin of safety harus antara 0 dan 100.')); return }
    if (namaTampil.trim() === '') { setGalat(new Error('Beri nama skenario valuasi.')); return }
    const asumsi: Record<string, number | boolean> = {}
    if (manual) asumsi.isi_langsung = true
    else for (const m of def.masukan) { const v = nilaiMasukan[m.k]; if (v !== null) asumsi[m.k] = Math.round(v * 10000) / 10000 }
    const data: Rec = {
      emiten: emitenId, tanggal_valuasi: tanggal, nama_skenario: namaTampil.trim(), metode: def.id,
      laporan_dasar: laporanDasar, proyeksi: proyeksiId === '' ? null : Number(proyeksiId),
      nilai_intrinsik: dua(intrinsik),
      harga_pasar_saat_ini: dua(hargaNum),
      margin_of_safety_target: dua(target),
      asumsi_kunci: asumsi, catatan: catatan.trim(), is_aktif: aktif,
    }
    setSibuk(true)
    try {
      await simpan.mutateAsync({ id: rekaman ? Number(rekaman.id) : undefined, data })
      onSelesai()
    } catch (e) {
      setGalat(e)
    } finally {
      setSibuk(false)
    }
  }

  return (
    <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); void kirim() }}>
      <div className="grid gap-3 md:grid-cols-3">
        <label className="text-xs text-slate-600 md:col-span-2">
          Metode valuasi<br />
          <select className={`${INPUT} mt-0.5 w-full`} value={metode} onChange={(e) => { setMetode(e.target.value); setLangsung(false); if (nama === null || nama === `${def.nama} ${tanggal.slice(0, 4)}`) setNama(null) }}>
            {METODE.map((m) => <option key={m.id} value={m.id}>{m.nama}{m.manual ? ' — isi hasil langsung' : ''}</option>)}
          </select>
        </label>
        <label className="text-xs text-slate-600">
          Tanggal valuasi<br />
          <input type="date" className={`${INPUT} mt-0.5 w-full`} value={tanggal} onChange={(e) => setTanggal(e.target.value)} />
        </label>
      </div>
      <p className="rounded-md bg-slate-50 px-3 py-2 text-xs text-slate-600">
        {def.ringkas} {!def.manual && <span className="ml-1 font-mono text-slate-500">Rumus: {def.rumus}</span>}
      </p>

      {pakaiEps && pilihanEps.length > 0 && (
        <label className="block text-xs text-slate-600">
          Sumber EPS<br />
          <select className={`${INPUT} mt-0.5`} value={proyeksiId} onChange={(e) => pilihProyeksi(e.target.value)}>
            <option value="">EPS sekarang (laporan terbaru, disetahunkan): {angka(d?.eps ?? null, 1)}</option>
            {pilihanEps.map((r) => <option key={String(r.id)} value={String(r.id)}>Proyeksi {String(r.tahun_proyeksi)} {String(r.skenario_display ?? r.skenario)} · EPS {angka(r.proyeksi_eps as string, 1)}</option>)}
          </select>
        </label>
      )}

      {!def.manual && (
        <div className="flex items-center gap-2 text-xs text-slate-600">
          <label className="flex items-center gap-1.5"><input type="checkbox" checked={langsung} onChange={(e) => setLangsung(e.target.checked)} /> Isi nilai intrinsik langsung (hitung sendiri)</label>
        </div>
      )}

      {manual ? (
        <label className="block max-w-xs text-xs text-slate-600">
          Nilai intrinsik (Rp per lembar)
          <div className="mt-0.5"><AngkaInput value={ivLangsung} onChange={setIvLangsung} /></div>
        </label>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {def.masukan.map((m) => (
            <label key={m.k} className="text-xs text-slate-600">
              {m.label} <span className="text-slate-400">({m.satuan})</span>
              <div className="mt-0.5"><AngkaInput value={tampil(m.k)} onChange={(v) => setIsi((s) => ({ ...s, [m.k]: v }))} /></div>
              <span className="block text-[11px] text-slate-400">{m.bantuan}</span>
            </label>
          ))}
        </div>
      )}

      <div className="grid gap-3 md:grid-cols-4">
        <label className="text-xs text-slate-600 md:col-span-2">
          Nama skenario<br />
          <input className={`${INPUT} mt-0.5 w-full`} value={namaTampil} onChange={(e) => setNama(e.target.value)} placeholder="mis. Base case 2027" />
        </label>
        <label className="text-xs text-slate-600">
          Harga pasar saat valuasi (Rp)
          <div className="mt-0.5"><AngkaInput value={hargaTampil} onChange={setHarga} /></div>
          <span className="block text-[11px] text-slate-400">bawaan: harga terakhir{d?.tanggal_harga ? ` (${d.tanggal_harga})` : ''}</span>
        </label>
        <label className="text-xs text-slate-600">
          Target margin of safety (%)
          <div className="mt-0.5"><AngkaInput value={targetMos} onChange={setTargetMos} /></div>
        </label>
      </div>

      <div className="rounded-lg border border-slate-200 p-3">
        <div className="flex flex-wrap items-end gap-x-8 gap-y-2">
          <div><div className="text-xs text-slate-500">Nilai intrinsik</div><div className="text-xl font-bold tabular-nums">{intrinsik === null ? '—' : `Rp ${angka(intrinsik, 0)}`}</div></div>
          <div><div className="text-xs text-slate-500">Harga pasar</div><div className="text-xl font-bold tabular-nums">{hargaNum === null ? '—' : `Rp ${angka(hargaNum, 0)}`}</div></div>
          <div>
            <div className="text-xs text-slate-500">Margin of safety</div>
            <div className="text-xl font-bold tabular-nums">{mos.mos === null ? '—' : persen(mos.mos, 1)} {mos.mos !== null && <Badge warna={memenuhi ? 'hijau' : mos.mos > 0 ? 'kuning' : 'merah'}>{memenuhi ? 'memenuhi target' : mos.mos > 0 ? 'di bawah target' : 'di atas nilai wajar'}</Badge>}</div>
          </div>
          <div><div className="text-xs text-slate-500">Potensi naik / turun</div><div className="text-xl font-bold tabular-nums">{mos.upside === null ? '—' : persen(mos.upside, 1)}</div></div>
          <div><div className="text-xs text-slate-500">Harga beli ideal</div><div className="text-xl font-bold tabular-nums">{mos.hargaBeliIdeal === null ? '—' : `Rp ${angka(mos.hargaBeliIdeal, 0)}`}</div></div>
        </div>
        <p className="mt-2 text-[11px] text-slate-400">MOS = (nilai intrinsik − harga) ÷ nilai intrinsik; harga beli ideal = nilai intrinsik × (1 − target MOS). Hasil adalah alat bantu hitung berbasis asumsi Anda, bukan rekomendasi investasi.</p>
      </div>

      <label className="block text-xs text-slate-600">
        Catatan (opsional)
        <textarea className={`${INPUT} mt-0.5 w-full`} rows={2} value={catatan} onChange={(e) => setCatatan(e.target.value)} placeholder="Alasan memilih asumsi di atas" />
      </label>
      <label className="flex items-center gap-1.5 text-xs text-slate-600">
        <input type="checkbox" checked={aktif} onChange={(e) => setAktif(e.target.checked)} />
        Valuasi berlaku (ditandai aktif; tampil di ringkasan emiten)
      </label>

      {galat !== null && <ErrorBox error={galat} />}
      <div className="flex flex-wrap items-center gap-2">
        <Button type="submit" disabled={sibuk}>{sibuk ? 'Menyimpan…' : rekaman ? 'Simpan perubahan' : 'Simpan valuasi'}</Button>
        <Button type="button" varian="abu" onClick={onBatal}>Batal</Button>
      </div>
    </form>
  )
}
