import { useMemo, useState } from 'react'
import { useAsetEmiten, useAsetKinerja, useSimulasiAset } from '@/hooks/useApi'
import { Badge, Button, Card, Empty, Muat, Petunjuk, SubTabs } from '@/components/ui'
import Kv from '@/components/Kv'
import GrafikKeuangan, { PALET } from '@/components/GrafikKeuangan'
import { angka, persen, uang } from '@/lib/format'
import { hrefData } from '@/lib/router'
import type { AsetKinerjaItem, AsetKinerjaRespons, PatokanAset, SimulasiRespons } from '@/lib/types'

type Id = 'profil' | 'kinerja' | 'simulasi'
const SUB: { id: Id; label: string }[] = [
  { id: 'profil', label: 'Daftar aset' },
  { id: 'kinerja', label: 'Kinerja per aset' },
  { id: 'simulasi', label: 'Simulasi aset baru' },
]

const pct = (x: number | null | undefined, d = 1) => (x === null || x === undefined ? '—' : persen(x * 100, d))
const kali = (x: number | null | undefined, d = 2) => (x === null || x === undefined ? '—' : `${angka(x, d)}x`)
const tahunTeks = (x: number | null | undefined) => (x === null || x === undefined ? 'tidak kembali' : `${angka(x, 1)} tahun`)

// ---------------------------------------------------------------- daftar aset (profil)
function ProfilAset({ kode }: { kode: string }) {
  const q = useAsetEmiten(kode)
  return (
    <Muat q={q} kosong="Belum ada aset operasional (tambang, land bank, pabrik, kapal, dll). Tambahkan di Data Manual → Aset operasional.">
      {(rows) => (
        <div className="grid gap-4 lg:grid-cols-2">
          {rows.map((a) => (
            <Card key={a.id} judul={<>{a.nama} <Badge>{a.jenis}</Badge></>}>
              <p className="mb-2 text-sm text-slate-600">{[a.komoditas, a.lokasi, a.status].filter(Boolean).join(' · ')}</p>
              {a.deskripsi && <p className="mb-2 whitespace-pre-line text-sm">{a.deskripsi}</p>}
              <Kv data={{
                kepemilikan_persen: a.kepemilikan_persen,
                umur_cadangan_tahun: a.umur_cadangan_tahun,
                umur_cadangan_proven_tahun: a.umur_cadangan_proven_tahun,
                estimasi_nilai_lahan_rp: a.estimasi_nilai_lahan_rp,
                ...a.metrik_terbaru,
              }} />
            </Card>
          ))}
        </div>
      )}
    </Muat>
  )
}

// ---------------------------------------------------------------- kinerja per aset
function KinerjaIsi({ d, kode, ganti }: { d: AsetKinerjaRespons; kode: string; ganti: (id: number) => void }) {
  const mu = d.periode?.mata_uang ?? 'IDR'
  const aset = d.aset ?? []
  const [pilih, setPilih] = useState<number | null>(null)
  const terpilih = aset.find((a) => a.aset_id === pilih) ?? aset[0]
  const maks = Math.max(...aset.map((a) => a.pendapatan ?? 0), 1)
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <label className="text-slate-600">Periode
          <select className="ml-2 rounded border border-slate-300 px-2 py-1" value={d.periode?.id}
            onChange={(e) => ganti(Number(e.target.value))}>
            {d.periode_tersedia.map((p) => <option key={p.id} value={p.id}>{p.label}</option>)}
          </select>
        </label>
        <span className="text-slate-500">
          Pendapatan yang tertaut ke aset: <b>{uang(d.pendapatan_tertaut, 1, mu)}</b>
          {d.cakupan_pendapatan !== null && d.cakupan_pendapatan !== undefined && (
            <> = <span className={d.cakupan_pendapatan < 0.8 ? 'font-semibold text-amber-600' : 'font-semibold'}>{pct(d.cakupan_pendapatan, 0)}</span> dari pendapatan laporan</>
          )}
        </span>
      </div>

      <Card judul="Pendapatan, margin, dan produktivitas per aset">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-xs text-slate-500">
                <th className="py-1.5 pr-3">Aset</th>
                <th className="pr-3 text-right">Pendapatan</th>
                <th className="w-40 pr-3">Porsi</th>
                <th className="pr-3 text-right">Margin kotor</th>
                <th className="pr-3 text-right">Aset</th>
                <th className="pr-3 text-right" title="Pendapatan setahun / aset">Perputaran aset</th>
                <th className="pr-3 text-right">Kapasitas</th>
                <th className="text-right" title="Pendapatan setahun / kapasitas">Pendapatan / kapasitas</th>
              </tr>
            </thead>
            <tbody>
              {aset.map((a) => (
                <tr key={a.aset_id} onClick={() => setPilih(a.aset_id)}
                  className={`cursor-pointer border-b border-slate-100 hover:bg-slate-50 ${a.aset_id === terpilih?.aset_id ? 'bg-sky-50' : ''}`}>
                  <td className="py-1.5 pr-3 font-medium">{a.nama} {a.jenis && <Badge>{a.jenis}</Badge>}</td>
                  <td className="pr-3 text-right tabular-nums">{uang(a.pendapatan, 1, mu)}</td>
                  <td className="pr-3">
                    <div className="h-2 w-full rounded bg-slate-100"><div className="h-2 rounded bg-sky-500" style={{ width: `${((a.pendapatan ?? 0) / maks) * 100}%` }} /></div>
                    <div className="text-[11px] text-slate-400">{pct(a.kontribusi_pendapatan, 1)} dari total</div>
                  </td>
                  <td className="pr-3 text-right tabular-nums">{pct(a.margin_kotor, 1)}</td>
                  <td className="pr-3 text-right tabular-nums">{uang(a.aset, 1, mu)}</td>
                  <td className="pr-3 text-right tabular-nums">{kali(a.perputaran_aset)}</td>
                  <td className="pr-3 text-right tabular-nums">{a.kapasitas === null ? '—' : `${angka(a.kapasitas, 0)} ${a.kapasitas_satuan ?? ''}`}</td>
                  <td className="text-right tabular-nums">{a.pendapatan_per_kapasitas === null ? '—' : uang(a.pendapatan_per_kapasitas, 1, mu)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-2 text-xs text-slate-500">{d.catatan} Klik baris untuk melihat riwayatnya.</p>
      </Card>

      {terpilih && <RiwayatAset a={terpilih} mu={mu} />}

      {(d.aset_tanpa_keuangan?.length ?? 0) > 0 && (
        <Petunjuk>
          Aset berikut belum punya baris Breakdown yang ditautkan pada periode ini: <b>{d.aset_tanpa_keuangan?.join(', ')}</b>.{' '}
          <a className="underline" href={hrefData('breakdown')}>Isi di Data Manual</a> (Rincian laporan → kolom Aset terkait).
        </Petunjuk>
      )}
      <Patokan p={d.patokan_semua ?? null} mu={mu} kode={kode} />
    </div>
  )
}

function RiwayatAset({ a, mu }: { a: AsetKinerjaItem; mu: string }) {
  if (a.riwayat.length < 2) {
    return <Card judul={`Riwayat ${a.nama}`}><Empty teks="Riwayat muncul bila aset ini punya Breakdown di minimal dua periode." /></Card>
  }
  return (
    <Card judul={`Riwayat ${a.nama}`}>
      <GrafikKeuangan
        label={a.riwayat.map((r) => r.label)} jenis="batang" mode="uang" mataUang={mu} tinggi={220}
        seri={[
          { kunci: 'pend', nama: 'Pendapatan', warna: PALET[0], data: a.riwayat.map((r) => r.pendapatan) },
          { kunci: 'cogs', nama: 'Beban pokok', warna: PALET[1], data: a.riwayat.map((r) => r.cogs) },
        ]}
      />
    </Card>
  )
}

function Patokan({ p, mu, kode }: { p: PatokanAset | null; mu: string; kode: string }) {
  if (!p) {
    return (
      <Petunjuk>
        Patokan untuk simulasi belum tersedia: isi <b>kapasitas</b> (Metrik aset) dan tautkan pendapatan ke aset agar
        sistem bisa menghitung pendapatan per kapasitas dari aset {kode} sendiri.
      </Petunjuk>
    )
  }
  return (
    <Card judul="Patokan dari aset sendiri (dipakai simulator)">
      <Kv data={{
        aset_acuan: p.aset.join(', '), satuan_kapasitas: p.kapasitas_satuan,
        utilisasi_median: p.utilisasi === null ? null : pct(p.utilisasi, 0),
        harga_per_unit: p.harga_per_unit === null ? null : uang(p.harga_per_unit, 1, mu),
        biaya_pokok_per_unit: p.biaya_per_unit === null ? null : uang(p.biaya_per_unit, 1, mu),
        margin_kotor_median: pct(p.margin_kotor, 1),
        nilai_buku_per_kapasitas: p.capex_per_kapasitas === null ? null : uang(p.capex_per_kapasitas, 1, mu),
      }} />
      <p className="mt-2 whitespace-pre-line text-xs text-slate-500">{p.catatan}</p>
    </Card>
  )
}

function Kinerja({ kode }: { kode: string }) {
  const [lap, setLap] = useState<number | null>(null)
  const q = useAsetKinerja(kode, lap, null)
  return (
    <Muat q={q}>
      {(d) => d.tersedia ? <KinerjaIsi d={d} kode={kode} ganti={setLap} /> : (
        <Card><p className="text-sm text-slate-600">{d.pesan}</p>
          <p className="mt-2 text-xs text-slate-500">Aset terdaftar: {d.jumlah_aset ?? 0}, dengan kapasitas tercatat: {d.aset_berkapasitas ?? 0}.</p></Card>
      )}
    </Muat>
  )
}

// ---------------------------------------------------------------- simulator
type Unit = 'juta' | 'miliar' | 'triliun'
const PEMBAGI: Record<Unit, number> = { juta: 1e6, miliar: 1e9, triliun: 1e12 }
const AWAL = {
  kapasitas: '', utilisasi: '85', harga: '', biaya_variabel: '', biaya_tetap: '0', capex: '', nilai_sisa: '0',
  umur: '20', porsi_utang: '70', bunga: '8', tenor: '10', rampup: '2', konstruksi: '0',
  pajak: '22', diskonto: '10', kenaikan_harga: '0', kenaikan_biaya: '0', sumber_ekuitas: 'kas',
}
type Form = typeof AWAL

function Isian({ label, nilai, ubah, sat, bantu, lebar = 'w-full' }: {
  label: string; nilai: string; ubah: (v: string) => void; sat?: string; bantu?: string; lebar?: string
}) {
  return (
    <label className="block text-sm">
      <span className="text-slate-600">{label}</span>
      <div className="mt-0.5 flex items-center gap-1">
        <input type="number" inputMode="decimal" step="any" value={nilai} onChange={(e) => ubah(e.target.value)}
          className={`${lebar} rounded border border-slate-300 px-2 py-1 text-right tabular-nums`} />
        {sat && <span className="whitespace-nowrap text-xs text-slate-500">{sat}</span>}
      </div>
      {bantu && <span className="text-[11px] text-slate-400">{bantu}</span>}
    </label>
  )
}

function Simulasi({ kode }: { kode: string }) {
  const [jenis, setJenis] = useState('')
  const kin = useAsetKinerja(kode, null, jenis || null)
  const [f, setF] = useState<Form>(AWAL)
  const [unit, setUnit] = useState<Unit>('miliar')
  const [kirim, setKirim] = useState<Record<string, string | number> | null>(null)
  const set = (k: keyof Form) => (v: string) => setF((x) => ({ ...x, [k]: v }))

  const pat = (jenis ? kin.data?.patokan : null) ?? kin.data?.patokan_semua ?? null
  const mu = kin.data?.periode?.mata_uang ?? 'IDR'
  const daftarJenis = useMemo(() => Array.from(new Set((kin.data?.aset ?? []).map((a) => a.jenis).filter((x): x is string => !!x))), [kin.data])

  const hitung = () => {
    const p: Record<string, string | number> = { sumber_ekuitas: f.sumber_ekuitas }
    const angkaPenuh = ['capex', 'biaya_tetap', 'nilai_sisa']
    for (const [k, v] of Object.entries(f)) {
      if (k === 'sumber_ekuitas' || v === '') continue
      p[k] = angkaPenuh.includes(k) ? Number(v) * PEMBAGI[unit] : Number(v)
    }
    if (jenis) p.jenis = jenis
    setKirim(p)
  }
  const isiPatokan = () => {
    if (!pat) return
    const kap = Number(f.kapasitas) || 0
    setF((x) => ({
      ...x,
      utilisasi: pat.utilisasi ? String(Math.round(pat.utilisasi * 100)) : x.utilisasi,
      harga: pat.harga_per_unit ? String(Math.round(pat.harga_per_unit)) : x.harga,
      biaya_variabel: pat.biaya_per_unit ? String(Math.round(pat.biaya_per_unit)) : x.biaya_variabel,
      capex: pat.capex_per_kapasitas && kap ? String(Number(((pat.capex_per_kapasitas * kap) / PEMBAGI[unit]).toPrecision(4))) : x.capex,
    }))
  }

  const q = useSimulasiAset(kode, kirim ?? {}, kirim !== null)

  return (
    <div className="space-y-4">
      <Petunjuk>
        Simulator ini menjawab: <i>"Kalau emiten menambah satu aset baru (mis. kapal) dengan asumsi berikut, berapa tambahan
        pendapatan, biaya, laba, dan bagaimana dampaknya ke utang?"</i> Hasilnya <b>skenario berdasarkan asumsi Anda</b>, bukan prakiraan.
        Tombol <b>Isi dari patokan</b> memakai median aset emiten sendiri; ubah sesuai kondisi aset baru.
      </Petunjuk>
      <Card judul="Asumsi aset baru" aksi={
        <div className="flex items-center gap-2">
          {daftarJenis.length > 1 && (
            <select className="rounded border border-slate-300 px-2 py-1 text-sm" value={jenis} onChange={(e) => setJenis(e.target.value)} title="Jenis aset yang dijadikan patokan">
              <option value="">Patokan: semua aset</option>
              {daftarJenis.map((j) => <option key={j} value={j}>Patokan: {j}</option>)}
            </select>
          )}
          <Button varian="abu" onClick={isiPatokan} disabled={!pat}>Isi dari patokan</Button>
        </div>
      }>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Isian label="Kapasitas" nilai={f.kapasitas} ubah={set('kapasitas')} sat={pat?.kapasitas_satuan ?? 'unit'} bantu="mis. jumlah kapal, DWT, ton/tahun" />
          <Isian label="Utilisasi target" nilai={f.utilisasi} ubah={set('utilisasi')} sat="%" bantu="porsi kapasitas yang terpakai" />
          <Isian label="Pendapatan per unit terpakai" nilai={f.harga} ubah={set('harga')} sat={mu} bantu="uang penuh per unit per tahun" />
          <Isian label="Biaya variabel per unit" nilai={f.biaya_variabel} ubah={set('biaya_variabel')} sat={mu} bantu="uang penuh, ikut volume" />
          <Isian label="Biaya tetap per tahun" nilai={f.biaya_tetap} ubah={set('biaya_tetap')} sat={`${unit} ${mu}`} bantu="awak, asuransi, perawatan dasar" />
          <Isian label="Nilai investasi (capex)" nilai={f.capex} ubah={set('capex')} sat={`${unit} ${mu}`} />
          <Isian label="Nilai sisa di akhir umur" nilai={f.nilai_sisa} ubah={set('nilai_sisa')} sat={`${unit} ${mu}`} />
          <label className="block text-sm"><span className="text-slate-600">Satuan uang (capex, biaya tetap, nilai sisa)</span>
            <select className="mt-0.5 w-full rounded border border-slate-300 px-2 py-1" value={unit} onChange={(e) => setUnit(e.target.value as Unit)}>
              <option value="juta">juta</option><option value="miliar">miliar</option><option value="triliun">triliun</option>
            </select>
          </label>
          <Isian label="Umur ekonomis" nilai={f.umur} ubah={set('umur')} sat="tahun" />
          <Isian label="Masa konstruksi" nilai={f.konstruksi} ubah={set('konstruksi')} sat="tahun" bantu="bunga jalan, belum ada pendapatan" />
          <Isian label="Masa ramp-up" nilai={f.rampup} ubah={set('rampup')} sat="tahun" bantu="utilisasi naik bertahap ke target" />
          <Isian label="Pajak" nilai={f.pajak} ubah={set('pajak')} sat="%" />
          <Isian label="Porsi dibiayai utang" nilai={f.porsi_utang} ubah={set('porsi_utang')} sat="%" />
          <Isian label="Bunga utang" nilai={f.bunga} ubah={set('bunga')} sat="% / tahun" />
          <Isian label="Tenor cicilan" nilai={f.tenor} ubah={set('tenor')} sat="tahun" bantu="cicilan pokok rata" />
          <Isian label="Tingkat diskonto (WACC)" nilai={f.diskonto} ubah={set('diskonto')} sat="%" bantu="untuk NPV" />
          <Isian label="Kenaikan harga" nilai={f.kenaikan_harga} ubah={set('kenaikan_harga')} sat="% / tahun" />
          <Isian label="Kenaikan biaya" nilai={f.kenaikan_biaya} ubah={set('kenaikan_biaya')} sat="% / tahun" />
          <label className="block text-sm"><span className="text-slate-600">Modal sendiri dari</span>
            <select className="mt-0.5 w-full rounded border border-slate-300 px-2 py-1" value={f.sumber_ekuitas} onChange={(e) => set('sumber_ekuitas')(e.target.value)}>
              <option value="kas">kas internal</option><option value="saham">penerbitan saham baru</option>
            </select>
          </label>
        </div>
        <div className="mt-4 flex items-center gap-3">
          <Button onClick={hitung}>Hitung simulasi</Button>
          <span className="text-xs text-slate-500">Ubah asumsi lalu tekan tombol lagi untuk menghitung ulang.</span>
        </div>
      </Card>
      {kirim !== null && <Muat q={q}>{(r) => <HasilSimulasi r={r} mu={r.mata_uang ?? mu} />}</Muat>}
    </div>
  )
}

function Metrik({ label, nilai, sub, warna }: { label: string; nilai: string; sub?: string; warna?: string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3">
      <div className="text-xs text-slate-500">{label}</div>
      <div className={`text-lg font-semibold tabular-nums ${warna ?? ''}`}>{nilai}</div>
      {sub && <div className="text-[11px] text-slate-400">{sub}</div>}
    </div>
  )
}

function HasilSimulasi({ r, mu }: { r: SimulasiRespons; mu: string }) {
  const [semua, setSemua] = useState(false)
  if (!r.siap || !r.ringkasan || !r.tahunan) {
    return <Card><p className="text-sm text-amber-700">{r.pesan}</p>{r.pesan_patokan && <p className="mt-1 text-xs text-slate-500">{r.pesan_patokan}</p>}</Card>
  }
  const s = r.ringkasan
  const pf = r.pro_forma
  const t = r.tahunan
  const baik = (x: number) => (x >= 0 ? 'text-emerald-600' : 'text-rose-600')
  return (
    <div className="space-y-4">
      {(r.diisi_dari_patokan?.length ?? 0) > 0 && (
        <Petunjuk>Kolom yang dikosongkan diisi otomatis dari patokan: {r.diisi_dari_patokan?.join(', ')}.</Petunjuk>
      )}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Metrik label="NPV proyek" nilai={uang(s.npv_proyek, 1, mu)} warna={baik(s.npv_proyek)} sub="nilai kini arus kas bebas" />
        <Metrik label="IRR proyek / ekuitas" nilai={`${pct(s.irr_proyek)} / ${pct(s.irr_ekuitas)}`} sub="imbal hasil tahunan" />
        <Metrik label="Balik modal (payback)" nilai={tahunTeks(s.payback_proyek_tahun)} sub={`ekuitas: ${tahunTeks(s.payback_ekuitas_tahun)}`} />
        <Metrik label="DSCR terendah" nilai={kali(s.dscr_min)} sub="EBITDA / (bunga + cicilan)" warna={s.dscr_min !== null && s.dscr_min < 1.2 ? 'text-rose-600' : ''} />
        <Metrik label={`Pendapatan tahun stabil (th ${s.tahun_stabil})`} nilai={uang(s.pendapatan_stabil, 1, mu)} />
        <Metrik label="EBITDA tahun stabil" nilai={uang(s.ebitda_stabil, 1, mu)} sub={`margin ${pct(s.margin_ebitda_stabil)}`} />
        <Metrik label="Laba bersih tahun stabil" nilai={uang(s.laba_bersih_stabil, 1, mu)} sub={`ROI ekuitas ${pct(s.roi_ekuitas_stabil)}`} />
        <Metrik label="Pembiayaan" nilai={`${uang(s.utang_baru, 1, mu)} utang`} sub={`modal sendiri ${uang(s.modal_sendiri, 1, mu)}`} />
      </div>

      <Card judul="Pendapatan, EBITDA, dan laba bersih per tahun">
        <GrafikKeuangan
          label={t.map((x) => `Th ${x.tahun}`)} jenis="batang" mode="uang" mataUang={mu} tinggi={240}
          seri={[
            { kunci: 'pend', nama: 'Pendapatan', warna: PALET[0], data: t.map((x) => x.pendapatan) },
            { kunci: 'ebitda', nama: 'EBITDA', warna: PALET[2], data: t.map((x) => x.ebitda) },
            { kunci: 'laba', nama: 'Laba bersih', warna: PALET[1], data: t.map((x) => x.laba_bersih) },
          ]}
        />
      </Card>

      {pf && (
        <Card judul={`Dampak ke emiten (pro forma, modal sendiri dari ${pf.sumber_modal_sendiri})`}>
          <table className="w-full text-sm">
            <thead><tr className="border-b border-slate-200 text-left text-xs text-slate-500">
              <th className="py-1.5">Ukuran</th><th className="text-right">Sebelum</th><th className="text-right">Sesudah</th></tr></thead>
            <tbody className="tabular-nums">
              <tr className="border-b border-slate-100"><td className="py-1.5">DER (utang berbunga / ekuitas)</td>
                <td className="text-right">{kali(pf.der_sebelum)}</td><td className="text-right">{kali(pf.der_sesudah)} <span className="text-xs text-slate-400">(→ {kali(pf.der_sesudah_stabil)} di tahun stabil)</span></td></tr>
              <tr className="border-b border-slate-100"><td className="py-1.5">Utang berbunga</td>
                <td className="text-right">{uang(pf.utang_berbunga_sebelum, 1, mu)}</td><td className="text-right">{uang(pf.utang_berbunga_sesudah, 1, mu)}</td></tr>
              <tr className="border-b border-slate-100"><td className="py-1.5">Kas</td>
                <td className="text-right">{uang(pf.kas_sebelum, 1, mu)}</td><td className="text-right">{uang(pf.kas_sesudah, 1, mu)}</td></tr>
              <tr className="border-b border-slate-100"><td className="py-1.5">Utang neto / EBITDA</td>
                <td className="text-right">{kali(pf.utang_neto_per_ebitda_sebelum)}</td><td className="text-right">{kali(pf.utang_neto_per_ebitda_sesudah_stabil)}</td></tr>
              <tr className="border-b border-slate-100"><td className="py-1.5">Pendapatan setahun</td>
                <td className="text-right">{uang(pf.penjualan_sebelum, 1, mu)}</td><td className="text-right">+{uang(pf.penjualan_tambahan_stabil, 1, mu)} ({pct(pf.penjualan_naik_persen, 0)})</td></tr>
              <tr className="border-b border-slate-100"><td className="py-1.5">EBITDA setahun</td>
                <td className="text-right">{uang(pf.ebitda_sebelum, 1, mu)}</td><td className="text-right">+{uang(pf.ebitda_tambahan_stabil, 1, mu)} ({pct(pf.ebitda_naik_persen, 0)})</td></tr>
              <tr><td className="py-1.5">Laba bersih setahun</td>
                <td className="text-right">{uang(pf.laba_bersih_sebelum, 1, mu)}</td><td className="text-right">+{uang(pf.laba_bersih_tambahan_stabil, 1, mu)} ({pct(pf.laba_bersih_naik_persen, 0)})</td></tr>
            </tbody>
          </table>
          <p className="mt-2 text-xs text-slate-500">"Sebelum" = laporan terbaru emiten ({r.dasar?.label}), ditahunkan bila bukan laporan tahunan.</p>
        </Card>
      )}

      {r.sensitivitas && (
        <Card judul="Sensitivitas NPV: utilisasi × harga">
          <table className="text-sm">
            <thead><tr className="text-xs text-slate-500"><th className="pr-4 text-left">Utilisasi ↓ / Harga →</th>
              {r.sensitivitas[0].map((c) => <th key={c.harga_faktor} className="px-3 text-right">{c.harga_faktor === 1 ? 'dasar' : `${c.harga_faktor > 1 ? '+' : ''}${Math.round((c.harga_faktor - 1) * 100)}%`}</th>)}</tr></thead>
            <tbody className="tabular-nums">
              {r.sensitivitas.map((baris) => (
                <tr key={baris[0].utilisasi_faktor} className="border-t border-slate-100">
                  <td className="py-1.5 pr-4 text-slate-600">{baris[0].utilisasi_faktor === 1 ? 'dasar' : `${Math.round((baris[0].utilisasi_faktor - 1) * 100)}%`}</td>
                  {baris.map((c) => <td key={c.harga_faktor} className={`px-3 text-right ${baik(c.npv)}`}>{uang(c.npv, 1, mu)}<div className="text-[11px] text-slate-400">IRR {pct(c.irr)}</div></td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      <Card judul="Rincian per tahun" aksi={<Button varian="abu" onClick={() => setSemua(!semua)}>{semua ? 'Ringkas' : 'Tampilkan semua tahun'}</Button>}>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead><tr className="border-b border-slate-200 text-right text-xs text-slate-500">
              <th className="py-1.5 text-left">Tahun</th><th>Utilisasi</th><th>Pendapatan</th><th>EBITDA</th><th>Penyusutan</th><th>Bunga</th>
              <th>Laba bersih</th><th>Cicilan</th><th>Sisa utang</th><th>DSCR</th></tr></thead>
            <tbody className="tabular-nums">
              {(semua ? t : t.slice(0, 8)).map((x) => (
                <tr key={x.tahun} className="border-b border-slate-100 text-right">
                  <td className="py-1 text-left">{x.tahun}{x.tahun_operasi === 0 ? ' (bangun)' : ''}</td>
                  <td>{pct(x.utilisasi, 0)}</td><td>{uang(x.pendapatan, 1, mu)}</td><td>{uang(x.ebitda, 1, mu)}</td><td>{uang(x.penyusutan, 1, mu)}</td>
                  <td>{uang(x.bunga, 1, mu)}</td><td className={baik(x.laba_bersih)}>{uang(x.laba_bersih, 1, mu)}</td>
                  <td>{uang(x.cicilan_pokok, 1, mu)}</td><td>{uang(x.sisa_utang, 1, mu)}</td><td>{kali(x.dscr)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <ul className="list-disc space-y-1 pl-5 text-xs text-slate-600">
        {r.peringatan?.map((w) => <li key={w}>{w}</li>)}
      </ul>
    </div>
  )
}

export default function AsetPanel({ kode }: { kode: string }) {
  const [sub, setSub] = useState<Id>('profil')
  return (
    <div className="space-y-4">
      <SubTabs tabs={SUB} aktif={sub} onPilih={setSub} />
      {sub === 'profil' && <ProfilAset kode={kode} />}
      {sub === 'kinerja' && <Kinerja kode={kode} />}
      {sub === 'simulasi' && <Simulasi kode={kode} />}
    </div>
  )
}
