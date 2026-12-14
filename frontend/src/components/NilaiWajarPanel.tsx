import { useState } from 'react'
import { useNilaiWajar } from '@/hooks/useApi'
import { Badge, Card, Muat } from '@/components/ui'
import { angka, lembar, persen, uang, warnaTanda } from '@/lib/format'
import type { MetodeNilaiWajar } from '@/lib/types'

const WARNA_LABEL = { UNDERVALUED: 'hijau', 'SLIGHTLY UNDERVALUED': 'kuning', OVERVALUED: 'merah' } as const
const pct = (g: number | null) => (g === null || g === undefined ? '—' : persen(g * 100, 1))
const INPUT = 'w-24 rounded-md border border-slate-300 px-2 py-1 text-sm'

/** Asumsi yang boleh diubah pengguna (default mengikuti sheet "Intrinsic" Cheat Sheet). */
const ASUMSI: { kunci: string; label: string; bantuan: string; awal: string }[] = [
  { kunci: 'inflasi', label: 'Inflasi / diskonto (%)', bantuan: 'Metode EPS Growth', awal: '7' },
  { kunci: 'batas_growth', label: 'Batas growth laba (%)', bantuan: 'Metode EPS Growth', awal: '15' },
  { kunci: 'rf', label: 'Risk free rate', bantuan: 'pecahan, 0,086 = 8,6%', awal: '0.086' },
  { kunci: 'beta', label: 'Beta', bantuan: 'DDM', awal: '0' },
  { kunci: 'mrp', label: 'Market risk premium', bantuan: 'DDM, pecahan', awal: '0.0205' },
  { kunci: 'pertumbuhan_dividen', label: 'Growth dividen', bantuan: 'DDM & Graham, pecahan', awal: '0' },
  { kunci: 'yield_aaa', label: 'Yield obligasi AAA', bantuan: 'Graham, pecahan', awal: '0.0976' },
  { kunci: 'mos_target', label: 'Target MOS (%)', bantuan: 'minimal disarankan 30', awal: '30' },
]

function Metode({ m, harga }: { m: MetodeNilaiWajar; harga: number | null | undefined }) {
  const ada = m.nilai_wajar !== null
  return (
    <div className={`rounded-lg border p-3 ${m.cocok ? 'border-slate-200 bg-white' : 'border-slate-200 bg-slate-50'}`}>
      <div className="flex items-start justify-between gap-2">
        <div className="text-sm font-semibold text-slate-700">{m.nama}</div>
        {m.cocok === false && <Badge warna="abu">kurang cocok</Badge>}
        {m.cocok && <Badge warna="biru">cocok</Badge>}
      </div>
      {ada ? (
        <>
          <div className="mt-2 text-2xl font-bold tabular-nums text-slate-800">Rp {angka(m.nilai_wajar, 0)}</div>
          <div className="mt-1 flex flex-wrap items-center gap-2 text-sm">
            <span className={m.memenuhi_mos ? 'font-semibold text-emerald-600' : 'text-slate-600'}>
              MOS {persen(m.mos_persen, 1)}
            </span>
            {m.label && <Badge warna={WARNA_LABEL[m.label]}>{m.label}</Badge>}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            Potensi {persen(m.potensi_persen, 1)} dari harga Rp {angka(harga, 0)}
          </div>
        </>
      ) : (
        <div className="mt-2 text-sm text-slate-400">Tidak dapat dihitung (data tidak memenuhi syarat metode).</div>
      )}
      <p className="mt-2 text-xs text-slate-500">{m.catatan}</p>
    </div>
  )
}

export default function NilaiWajarPanel({ kode }: { kode: string }) {
  const [isi, setIsi] = useState<Record<string, string>>({})
  const [terapkan, setTerapkan] = useState<Record<string, string>>({})
  const q = useNilaiWajar(kode, terapkan)

  return (
    <Muat q={q}>
      {(d) => {
        if (!d.tersedia) return <Card><p className="text-sm text-slate-500">{d.detail}</p></Card>
        const nw = d.nilai_wajar!
        const sk = d.skrining!
        return (
          <div className="space-y-4">
            <Card judul={`Nilai wajar ${d.emiten} (laporan ${d.periode_acuan}${d.dianualisasi ? ', dianualisasi' : ''})`}>
              <div className="mb-3 flex flex-wrap gap-x-6 gap-y-1 text-sm text-slate-600">
                <span>Harga: <b className="tabular-nums">Rp {angka(d.harga, 0)}</b></span>
                <span>EPS: <b className="tabular-nums">{angka(d.eps, 0)}</b></span>
                <span title="EPS dari laba pemilik induk tanpa penghasilan/beban lain-lain (non-operasional); metode nilai wajar di bawah tetap memakai EPS laporan">
                  EPS disesuaikan: <b className="tabular-nums">{angka(d.eps_disesuaikan, 0)}</b>
                  {d.per_disesuaikan !== null && d.per_disesuaikan !== undefined && <span className="text-slate-500"> (PER {angka(d.per_disesuaikan, 1)}x)</span>}
                </span>
                <span>BVPS: <b className="tabular-nums">{angka(d.bvps, 0)}</b></span>
                <span>Saham beredar: <b className="tabular-nums" title={d.saham ? `${angka(d.saham, 0)} lembar` : undefined}>{lembar(d.saham)}</b></span>
                <span>DPS terakhir: <b className="tabular-nums">{angka(d.dps, 0)}</b></span>
                <span>CAGR laba: <b>{d.laba_cagr === null || d.laba_cagr === undefined ? '—' : persen(d.laba_cagr * 100, 1)}</b></span>
                <span>
                  Rata-rata MOS (metode cocok):{' '}
                  <b className={(nw.rata_mos_persen ?? 0) >= (nw.param.mos_target ?? 30) ? 'text-emerald-600' : ''}>
                    {nw.rata_mos_persen === null ? '—' : persen(nw.rata_mos_persen, 1)}
                  </b>
                </span>
              </div>
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
                {nw.metode.map((m) => <Metode key={m.metode} m={m} harga={d.harga} />)}
              </div>
              <p className="mt-3 text-xs text-slate-500">
                MOS = (nilai wajar − harga) / nilai wajar. Menurut manual Cheat Sheet, belilah saham dengan MOS {'>'} 30%.
                Label: potensi {'>'} 50% UNDERVALUED, 0–50% SLIGHTLY UNDERVALUED, selain itu OVERVALUED.
                Hasil adalah alat bantu hitung berbasis asumsi, bukan rekomendasi investasi.
              </p>
            </Card>

            {d.peg && (
              <Card
                judul="Valuasi PEG (PER terhadap pertumbuhan)"
                aksi={d.peg.label && <Badge warna={d.peg.label === 'WAJAR' ? 'kuning' : d.peg.label === 'AGAK MAHAL' || d.peg.label === 'MAHAL' ? 'merah' : 'hijau'}>{d.peg.label}</Badge>}
              >
                <div className="mb-3 flex flex-wrap gap-x-8 gap-y-2">
                  <div>
                    <div className="text-xs text-slate-500">PER rata-rata 3 tahun</div>
                    <div className="text-xl font-bold tabular-nums">{angka(d.peg.per, 1)}x</div>
                    {d.peg.per_sekarang !== null && <div className="text-xs text-slate-500">PER sekarang {angka(d.peg.per_sekarang, 1)}x</div>}
                  </div>
                  <div>
                    <div className="text-xs text-slate-500">Growth acuan / tahun</div>
                    <div className="text-xl font-bold tabular-nums">{persen(d.peg.growth_acuan_persen, 1)}</div>
                    <div className="text-xs text-slate-500">maks {angka(d.peg.batas_growth_persen, 0)}% (batas growth laba)</div>
                  </div>
                  <div><div className="text-xs text-slate-500">PEG</div><div className="text-xl font-bold tabular-nums">{d.peg.peg === null ? '—' : angka(d.peg.peg, 2)}</div></div>
                  <div><div className="text-xs text-slate-500">PER wajar (PEG = 1)</div><div className="text-xl font-bold tabular-nums">{d.peg.per_wajar === null ? '—' : `${angka(d.peg.per_wajar, 1)}x`}</div></div>
                  <div>
                    <div className="text-xs text-slate-500">Harga wajar (PEG = 1)</div>
                    <div className="text-xl font-bold tabular-nums">{d.peg.harga_wajar_peg1 === null ? '—' : `Rp ${angka(d.peg.harga_wajar_peg1, 0)}`}</div>
                    {d.peg.potensi_persen !== null && <div className={`text-xs ${d.peg.potensi_persen >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>potensi {persen(d.peg.potensi_persen, 1)} dari harga</div>}
                  </div>
                </div>
                <table className="min-w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-left text-xs text-slate-500">
                      <th className="px-2 py-1.5 font-medium">Dasar pertumbuhan</th>
                      <th className="px-2 py-1.5 text-right font-medium">Growth / tahun</th>
                      <th className="px-2 py-1.5 text-right font-medium">Dipakai (maks {angka(d.peg.batas_growth_persen, 0)}%)</th>
                      <th className="px-2 py-1.5 text-right font-medium">PEG</th>
                      <th className="px-2 py-1.5 font-medium">Penilaian</th>
                    </tr>
                  </thead>
                  <tbody>
                    {d.peg.rincian.map((r) => (
                      <tr key={r.kode} className="border-b border-slate-50">
                        <td className="px-2 py-1.5">{r.nama}</td>
                        <td className="px-2 py-1.5 text-right tabular-nums">{persen(r.growth_persen, 1)}</td>
                        <td className="px-2 py-1.5 text-right tabular-nums">{persen(r.growth_dipakai_persen, 1)}</td>
                        <td className="px-2 py-1.5 text-right tabular-nums">{r.peg === null ? '—' : angka(r.peg, 2)}</td>
                        <td className="px-2 py-1.5">{r.label ?? '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {d.peg.per_tahun.length > 0 && (
                  <p className="mt-3 text-xs text-slate-600">
                    PER per tahun (harga akhir tahun ÷ EPS):{' '}
                    {d.peg.per_tahun.map((x) => `${x.periode}: ${x.per === null ? '—' : `${angka(x.per, 1)}x`}`).join(' · ')}.
                    Rata-rata dihitung dari tahun yang PER-nya valid (laba positif).
                  </p>
                )}
                <p className="mt-2 text-xs text-slate-500">
                  {d.peg.catatan} Growth acuan = median dari growth positif yang tersedia, masing-masing dipotong maks. {angka(d.peg.batas_growth_persen, 0)}%
                  (sama dengan &quot;Batas growth laba&quot; di Ubah asumsi, jadi ikut berubah bila Anda mengubahnya). Sustainable growth = ROE × (1 − payout dividen
                  {d.peg.payout_persen !== null ? `, payout ${persen(d.peg.payout_persen, 0)}` : ''}). PEG {'<'} 0,5 sangat murah, {'<'} 1 murah, 1–1,5 wajar, 1,5–2 agak mahal, {'>'} 2 mahal.
                  Tidak berlaku bila laba negatif atau tidak tumbuh.
                </p>
              </Card>
            )}

            <Card judul="Skrining 9 kriteria (hijau = lulus)">
              <div className="mb-2 text-sm text-slate-600">Lulus {sk.jumlah_lulus} dari {sk.jumlah_dinilai} kriteria yang dapat dinilai.</div>
              <ul className="grid gap-1 sm:grid-cols-2 xl:grid-cols-3">
                {sk.kriteria.map((k) => (
                  <li key={k.kode} className="flex items-center justify-between rounded border border-slate-100 px-3 py-1.5 text-sm">
                    <span>{k.nama}</span>
                    <span className="flex items-center gap-2">
                      {k.nilai !== null && <span className="tabular-nums text-slate-500">{angka(k.nilai, 2)}</span>}
                      <Badge warna={k.lulus === null ? 'abu' : k.lulus ? 'hijau' : 'merah'}>
                        {k.lulus === null ? 'n/a' : k.lulus ? 'lulus' : 'tidak'}
                      </Badge>
                    </span>
                  </li>
                ))}
              </ul>
            </Card>

            <Card judul="Ubah asumsi">
              <form
                className="flex flex-wrap items-end gap-3"
                onSubmit={(e) => {
                  e.preventDefault()
                  setTerapkan(Object.fromEntries(Object.entries(isi).filter(([, v]) => v.trim() !== '')))
                }}
              >
                {ASUMSI.map((a) => (
                  <label key={a.kunci} className="text-xs text-slate-600">
                    {a.label}<br />
                    <input
                      className={INPUT} inputMode="decimal"
                      value={isi[a.kunci] ?? ''} placeholder={String(nw.param[a.kunci] ?? a.awal)}
                      onChange={(e) => setIsi({ ...isi, [a.kunci]: e.target.value })}
                    />
                    <span className="block text-[11px] text-slate-400">{a.bantuan}</span>
                  </label>
                ))}
                <button className="rounded-md bg-sky-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-sky-700">Hitung ulang</button>
                <button
                  type="button" className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
                  onClick={() => { setIsi({}); setTerapkan({}) }}
                >Kembalikan default</button>
              </form>
            </Card>

            {d.riwayat && d.riwayat.length > 0 && (
              <Card judul="Riwayat tahunan (Rp)">
                <div className="overflow-x-auto">
                  <table className="min-w-full text-sm">
                    <thead>
                      <tr className="border-b border-slate-200 text-left text-xs text-slate-500">
                        {['Periode', 'Pendapatan', 'Laba bersih', 'Ekuitas', 'Kas', 'Arus kas operasi', 'ROE'].map((h, i) => (
                          <th key={h} className={`px-2 py-1.5 font-medium ${i ? 'text-right' : ''}`}>{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {[...d.riwayat].reverse().map((r) => (
                        <tr key={r.periode} className="border-b border-slate-50">
                          <td className="px-2 py-1.5">{r.periode}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{uang(r.pendapatan)}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{uang(r.laba)}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{uang(r.ekuitas)}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{uang(r.kas)}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{uang(r.cfo)}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{persen(r.roe_persen, 1)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            )}

            {d.riwayat && d.riwayat.length > 0 && (
              <Card judul="Riwayat tahunan: per saham, pertumbuhan & rasio">
                <div className="overflow-x-auto">
                  <table className="min-w-full text-sm">
                    <thead>
                      <tr className="border-b border-slate-200 text-left text-xs text-slate-500">
                        {['Periode', 'EPS', 'Growth EPS', 'BVPS', 'DPS', 'Growth pendapatan', 'Growth laba', 'Growth ekuitas', 'NPM', 'ROE', 'DER', 'PER', 'PBV'].map((h, i) => (
                          <th key={h} className={`px-2 py-1.5 font-medium ${i ? 'text-right' : ''}`}>{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {[...d.riwayat].reverse().map((r) => (
                        <tr key={r.periode} className="border-b border-slate-50">
                          <td className="px-2 py-1.5">{r.periode}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{angka(r.eps, 0)}</td>
                          <td className={`px-2 py-1.5 text-right tabular-nums ${warnaTanda(r.growth_eps)}`}>{pct(r.growth_eps)}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{angka(r.bvps, 0)}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{r.dps === null ? '—' : angka(r.dps, 0)}</td>
                          <td className={`px-2 py-1.5 text-right tabular-nums ${warnaTanda(r.growth_pendapatan)}`}>{pct(r.growth_pendapatan)}</td>
                          <td className={`px-2 py-1.5 text-right tabular-nums ${warnaTanda(r.growth_laba)}`}>{pct(r.growth_laba)}</td>
                          <td className={`px-2 py-1.5 text-right tabular-nums ${warnaTanda(r.growth_ekuitas)}`}>{pct(r.growth_ekuitas)}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{r.npm_persen === null ? '—' : persen(r.npm_persen, 1)}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{r.roe_persen === null ? '—' : persen(r.roe_persen, 1)}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{r.der === null ? '—' : angka(r.der, 2)}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{r.per === null ? '—' : `${angka(r.per, 1)}x`}</td>
                          <td className="px-2 py-1.5 text-right tabular-nums">{r.pbv === null ? '—' : `${angka(r.pbv, 2)}x`}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="mt-2 text-xs text-slate-500">
                  Per saham memakai jumlah saham tiap periode. Periode terkini dianualisasi dan dinilai dengan harga sekarang; tahun lalu memakai harga akhir tahun.
                  Growth dibandingkan dengan tahun penuh sebelumnya.
                </p>
              <p className="mt-2 text-xs text-slate-500">
                  Baris terakhir = periode terkini (laba disetahunkan, harga hari ini; sama dengan PER/PBV/ROE/DER di tab Ringkasan dan Keuangan). Baris Q4 memakai harga akhir tahun itu, sehingga PER historisnya berbeda dari PER sekarang.
                  Growth di sini = dibanding tahun penuh sebelumnya; “YoY” di tab Keuangan membandingkan periode yang sama (mis. 9 bulan vs 9 bulan). DER = total liabilitas / total ekuitas.
                </p>
              </Card>
            )}
          </div>
        )
      }}
    </Muat>
  )
}
