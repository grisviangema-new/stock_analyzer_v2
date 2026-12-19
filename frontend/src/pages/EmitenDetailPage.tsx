import { useEffect } from 'react'
import { ArrowLeft, LineChart, Scale } from 'lucide-react'
import { useDaftar, useRingkasan } from '@/hooks/useApi'
import { Badge, Card, Judul, Muat, Stat, SubTabs, Tabs } from '@/components/ui'
import ProfilKartu from '@/components/ProfilKartu'
import TrenKeuangan, { TabelKeuangan } from '@/components/TrenKeuangan'
import TimelineKejadian from '@/components/TimelineKejadian'
import NilaiWajarPanel from '@/components/NilaiWajarPanel'
import AnalisisPanel from '@/components/AnalisisPanel'
import { KpiIsi } from '@/pages/KpiKinerjaPage'
import SegmenPanel from '@/components/SegmenPanel'
import SektoralPanel from '@/components/SektoralPanel'
import AsetPanel from '@/components/AsetPanel'
import KorporasiPanel from '@/components/KorporasiPanel'
import KelolaLaporan from '@/components/KelolaLaporan'
import BisnisOverview from '@/components/BisnisOverview'
import TambahBisnis from '@/components/TambahBisnis'
import { angka, keAngka, lembar, persen, rupiah, tanggal } from '@/lib/format'
import SwotKartu, { adaSwot } from '@/components/SwotKartu'
import ValuasiRingkas from '@/components/ValuasiRingkas'
import CatatanPdfPanel from '@/components/CatatanPdfPanel'
import DokumenRisetPanel from '@/components/DokumenRisetPanel'
import HargaGrafik from '@/components/HargaGrafik'
import { catatEmitenTerakhir, href, useTabUrl } from '@/lib/router'
import { hitungMos } from '@/lib/analisisHitung'

type TabId = 'ringkasan' | 'keuangan' | 'bisnis' | 'valuasi'
const TABS: { id: TabId; label: string }[] = [
  { id: 'ringkasan', label: 'Ringkasan' },
  { id: 'keuangan', label: 'Keuangan' },
  { id: 'bisnis', label: 'Bisnis & aset' },
  { id: 'valuasi', label: 'Valuasi & analisis' },
]
type SubKeu = 'tren' | 'sektoral' | 'segmen' | 'catatan' | 'kelola'
const SUB_KEU: { id: SubKeu; label: string }[] = [
  { id: 'tren', label: 'Tren keuangan' },
  { id: 'sektoral', label: 'Laporan sektoral' },
  { id: 'segmen', label: 'Segmen & kurs' },
  { id: 'catatan', label: 'Catatan & dokumen PDF' },
  { id: 'kelola', label: 'Tambah & ubah laporan' },
]
type SubBis = 'overview' | 'aset' | 'kpi' | 'timeline'
const SUB_BIS: { id: SubBis; label: string }[] = [
  { id: 'overview', label: 'Catatan bisnis' },
  { id: 'aset', label: 'Aset & simulasi' },
  { id: 'kpi', label: 'KPI' },
  { id: 'timeline', label: 'Timeline kejadian' },
]
type SubVal = 'nilai' | 'skenario' | 'proyeksi' | 'thesis' | 'teknikal' | 'bandar' | 'dokumen'
const SUB_VAL: { id: SubVal; label: string }[] = [
  { id: 'nilai', label: 'Nilai wajar' },
  { id: 'skenario', label: 'Skenario valuasi' },
  { id: 'proyeksi', label: 'Proyeksi laba rugi' },
  { id: 'thesis', label: 'Investment thesis' },
  { id: 'teknikal', label: 'Teknikal' },
  { id: 'bandar', label: 'Bandarmologi' },
  { id: 'dokumen', label: 'Dokumen saya' },
]
const BAGIAN_ANALISIS = { skenario: 'valuasi', proyeksi: 'proyeksi', thesis: 'kualitatif', teknikal: 'teknikal', bandar: 'bandar' } as const

type Rek = Record<string, unknown> | null | undefined
const tx = (r: Record<string, unknown>, k: string) => String(r[k] ?? '').trim()

function KotakAnalisis({ judul, tgl, badge, warna, children, kosong }: {
  judul: string; tgl?: string; badge?: React.ReactNode; warna: string; children?: React.ReactNode; kosong?: string
}) {
  return (
    <div className={`rounded-lg border p-3 ${warna}`}>
      <div className="mb-2 flex flex-wrap items-center justify-between gap-1">
        <div className="text-xs font-semibold uppercase tracking-wide text-slate-600">{judul}</div>
        <div className="flex items-center gap-1.5">{badge}{tgl && <span className="text-xs text-slate-400">{tanggal(tgl)}</span>}</div>
      </div>
      {children ?? <p className="text-sm text-slate-400">{kosong}</p>}
    </div>
  )
}

/** Satu kartu berisi tiga kotak: investment thesis, teknikal, dan bandarmologi terakhir. */
function AnalisisTerakhir({ th, tk, bd }: { th: Rek; tk: Rek; bd: Rek }) {
  const t = th ?? null
  const k = (tk as Record<string, unknown> | null | undefined) ?? null
  const b = bd ?? null
  return (
    <Card judul="Analisis terakhir">
      <div className="space-y-3">
        <KotakAnalisis judul="Investment thesis" warna="border-sky-200 bg-sky-50/40" tgl={t ? tx(t, 'tanggal_analisis') : undefined}
          badge={t && t.tipe_moat_display ? <Badge warna="hijau">Moat: {String(t.tipe_moat_display)}</Badge> : undefined}
          kosong="Belum ada. Isi di Data Manual → Investment thesis.">
          {t && (
            <div className="space-y-2 text-sm">
              {tx(t, 'tesis_investasi') && <p className="whitespace-pre-line leading-relaxed text-slate-800">{tx(t, 'tesis_investasi')}</p>}
              {tx(t, 'katalis') && <p className="whitespace-pre-line"><b className="text-emerald-700">Katalis: </b>{tx(t, 'katalis')}</p>}
              {tx(t, 'faktor_risiko') && <p className="whitespace-pre-line"><b className="text-amber-700">Risiko: </b>{tx(t, 'faktor_risiko')}</p>}
              {tx(t, 'kondisi_tesis_gugur') && <p className="whitespace-pre-line"><b className="text-rose-700">Tesis gugur bila: </b>{tx(t, 'kondisi_tesis_gugur')}</p>}
              {Array.isArray(t.lampiran) && t.lampiran.length > 0 && <p className="text-xs text-slate-400">{t.lampiran.length} lampiran di tab Valuasi &amp; analisis.</p>}
            </div>
          )}
        </KotakAnalisis>

        <KotakAnalisis judul="Teknikal" warna="border-violet-200 bg-violet-50/40" tgl={k ? tx(k, 'tanggal_analisis') : undefined}
          badge={k ? <Badge>{tx(k, 'status_display')}</Badge> : undefined} kosong="Belum ada. Isi di Data Manual → Analisis teknikal.">
          {k && (
            <div className="space-y-2 text-sm">
              <div className="text-xs text-slate-500">
                {tx(k, 'timeframe_display')} · trend mayor {tx(k, 'trend_mayor_display') || '—'} · minor {tx(k, 'trend_minor_display') || '—'}
              </div>
              <div className="grid grid-cols-2 gap-2">
                <Stat label="Entry" nilai={angka(k.area_entry as string, 0)} />
                <Stat label="Target profit" nilai={angka(k.target_profit as string, 0)} />
                <Stat label="Stop loss" nilai={angka(k.stop_loss as string, 0)} />
                <Stat label="Risk/Reward" nilai={k.risk_reward_ratio == null ? '—' : `${angka(k.risk_reward_ratio as number, 2)}x`} />
              </div>
              <p className="text-xs text-slate-500">
                Support {tx(k, 'support_area') || angka(k.support_harga as string, 0)} · Resistance {tx(k, 'resistance_area') || angka(k.resistance_harga as string, 0)}
              </p>
              {tx(k, 'indikator_catatan') && <p className="whitespace-pre-line text-slate-700">{tx(k, 'indikator_catatan')}</p>}
            </div>
          )}
        </KotakAnalisis>

        <KotakAnalisis judul="Bandarmologi" warna="border-amber-200 bg-amber-50/40" tgl={b ? tx(b, 'tanggal_analisis') : undefined}
          badge={b ? <Badge warna="kuning">{tx(b, 'fase_bandar_display')}</Badge> : undefined} kosong="Belum ada. Isi di Data Manual → Bandarmologi.">
          {b && (
            <div className="space-y-2 text-sm">
              <div className="flex flex-wrap gap-1.5">
                <Badge>{tx(b, 'kategori_broksum_display')}</Badge><Badge>{tx(b, 'status_asing_display')}</Badge>
              </div>
              <div className="text-xs text-slate-500">
                Broksum {tx(b, 'rentang_waktu_broksum')}{b.net_asing_nilai != null ? ` · net asing ${rupiah(b.net_asing_nilai as string)}` : ''}
              </div>
              <p className="whitespace-pre-line"><b className="text-emerald-700">Top buyer: </b>{tx(b, 'top_buyer') || '—'}</p>
              <p className="whitespace-pre-line"><b className="text-rose-700">Top seller: </b>{tx(b, 'top_seller') || '—'}</p>
              {tx(b, 'kesimpulan') && <p className="whitespace-pre-line text-slate-700">{tx(b, 'kesimpulan')}</p>}
            </div>
          )}
        </KotakAnalisis>
      </div>
    </Card>
  )
}

/** Valuasi yang terakhir Anda input (Valuasi & analisis → Skenario valuasi), dihitung ulang terhadap harga sekarang. */
function ValuasiTerakhir({ kode, harga, tglHarga, onBuka }: { kode: string; harga: number | null; tglHarga?: string | null; onBuka: () => void }) {
  const q = useDaftar<Record<string, unknown>>('valuasi', { emiten_kode: kode })
  const rows = [...(q.data ?? [])].sort((a, b) => String(b.created_at ?? '').localeCompare(String(a.created_at ?? '')) || Number(b.id) - Number(a.id))
  if (rows.length === 0) return null
  const v = rows[0]
  const iv = keAngka(v.nilai_intrinsik as string), hv = keAngka(v.harga_pasar_saat_ini as string), target = keAngka(v.margin_of_safety_target as string)
  const kini = hitungMos(iv, harga, target)
  const saatItu = hitungMos(iv, hv, target)
  const umurHari = v.tanggal_valuasi ? Math.floor((Date.now() - new Date(String(v.tanggal_valuasi)).getTime()) / 86_400_000) : null
  const dibawahIdeal = kini.hargaBeliIdeal !== null && harga !== null && harga <= kini.hargaBeliIdeal
  return (
    <Card
      judul="Valuasi terakhir"
      aksi={(
        <div className="flex flex-wrap items-center gap-2">
          {v.is_aktif ? <Badge warna="biru">aktif</Badge> : <Badge>arsip</Badge>}
          <Badge>{String(v.metode_display ?? v.metode ?? '')}</Badge>
          <button type="button" className="text-xs text-sky-700 hover:underline" onClick={onBuka}>Lihat &amp; ubah →</button>
        </div>
      )}
    >
      <div className="mb-3 text-sm text-slate-600">
        <b>{String(v.nama_skenario ?? '')}</b> · tanggal valuasi {tanggal(String(v.tanggal_valuasi ?? ''))}
        {umurHari !== null && umurHari > 90 && <> <Badge warna="kuning">sudah {umurHari} hari, tinjau ulang</Badge></>}
      </div>
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Stat label="Nilai intrinsik" nilai={`Rp ${angka(iv, 0)}`} sub={`harga saat valuasi Rp ${angka(hv, 0)}`} />
        <Stat label="Harga sekarang" nilai={harga === null ? '—' : `Rp ${angka(harga, 0)}`} sub={tglHarga ? tanggal(tglHarga) : undefined} />
        <Stat label="Margin of safety (harga sekarang)" nilai={kini.mos === null ? '—' : persen(kini.mos, 1)}
          sub={`target ${persen(target, 0)} · saat valuasi ${saatItu.mos === null ? '—' : persen(saatItu.mos, 1)}`} />
        <Stat label="Harga beli ideal" nilai={kini.hargaBeliIdeal === null ? '—' : `Rp ${angka(kini.hargaBeliIdeal, 0)}`}
          sub={harga === null || kini.hargaBeliIdeal === null ? undefined : dibawahIdeal ? 'harga sekarang sudah di bawah' : 'harga sekarang masih di atas'} />
      </div>
      {rows.length > 1 && <p className="mt-2 text-xs text-slate-500">Ada {rows.length - 1} valuasi lain untuk {kode}; lihat semuanya di tab Valuasi &amp; analisis → Skenario valuasi.</p>}
    </Card>
  )
}

function Ringkasan({ kode, onBukaValuasi, onBukaCatatan, onBukaTimeline, onBukaKeuangan }: {
  kode: string; onBukaValuasi: () => void; onBukaCatatan: () => void; onBukaTimeline: () => void; onBukaKeuangan: () => void
}) {
  const q = useRingkasan(kode)
  return (
    <Muat q={q}>
      {(d) => {
        const catatan = d.pasar.catatan
        return (
          <div className="space-y-4">
            <Card judul="Pasar">
              <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                <Stat label="Harga terakhir" nilai={angka(d.harga_terakhir?.close, 0)} sub={tanggal(d.harga_terakhir?.tanggal)} />
                <Stat label="PER" nilai={angka(d.pasar.per, 2)} sub={d.pasar.basis_laporan ? `EPS laporan ${d.pasar.dianualisasi ? '(disetahunkan) ' : ''}${d.pasar.basis_laporan}` : undefined} />
                <Stat label="PER disesuaikan" nilai={angka(d.pasar.per_disesuaikan, 2)} sub={d.pasar.per_disesuaikan === null || d.pasar.per_disesuaikan === undefined ? 'tidak tersedia' : 'tanpa pos non-operasional'} />
                <Stat label="PBV" nilai={angka(d.pasar.pbv, 2)} sub={d.pasar.basis_laporan ? `BVPS ${d.pasar.basis_laporan}` : undefined} />
                <Stat label="EPS" nilai={angka(d.pasar.eps_tahunan, 1)} sub="laba bersih induk ÷ saham beredar" />
                <Stat label="EPS disesuaikan" nilai={angka(d.pasar.eps_disesuaikan, 1)} sub={d.pasar.eps_disesuaikan === null || d.pasar.eps_disesuaikan === undefined ? 'tidak tersedia' : 'laba induk tanpa pos non-operasional'} />
                <Stat label="Saham beredar" nilai={lembar(d.pasar.jumlah_saham)} sub={d.pasar.jumlah_saham ? `${angka(d.pasar.jumlah_saham, 0)} lembar` : undefined} />
                <Stat label="Dividend yield" nilai={persen(d.pasar.dividend_yield_persen, 2)} />
              </div>
              <HargaGrafik kode={kode} />
              <ValuasiRingkas kode={kode} />
              {catatan && <p className="mt-3 text-xs text-slate-500">{Array.isArray(catatan) ? catatan.join(' · ') : catatan}</p>}
            </Card>

            <ValuasiTerakhir kode={kode} harga={keAngka(d.harga_terakhir?.close)} tglHarga={d.harga_terakhir?.tanggal} onBuka={onBukaValuasi} />

            {d.hsc && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
                <b>Masuk daftar HSC</b> (konsentrasi top 10 = {angka(d.hsc.konsentrasi_top10, 3)}%, data per {tanggal(d.hsc.tanggal_data)}
                {d.hsc.baru ? ', baru masuk' : ''}). Risiko likuiditas rendah. <a className="underline" href={href('/impor')}>Lihat daftar</a>
              </div>
            )}

            <AnalisisTerakhir th={d.analisis_kualitatif_terbaru} tk={d.analisis_teknikal_terbaru as unknown as Rek} bd={d.bandarmologi_terbaru} />

            <Card
              judul="Catatan bisnis"
              aksi={<button type="button" className="text-xs text-sky-700 hover:underline" onClick={onBukaCatatan}>Ubah →</button>}
            >
              <div className="space-y-3">
                <div className="flex flex-wrap items-baseline gap-2 text-sm">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">Jenis saham</span>
                  {d.profil.jenis_saham ? (
                    <>
                      <Badge warna="biru">{String(d.profil.jenis_saham_display || d.profil.jenis_saham)}</Badge>
                      {d.profil.jenis_saham_alasan ? <span className="text-slate-600">{String(d.profil.jenis_saham_alasan)}</span> : null}
                    </>
                  ) : (
                    <span className="text-slate-400">belum diisi</span>
                  )}
                </div>
                {d.profil.kelompok_usaha ? (
                  <div className="flex flex-wrap items-baseline gap-2 text-sm">
                    <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">Kelompok usaha</span>
                    <span className="text-slate-700">{String(d.profil.kelompok_usaha_display || d.profil.kelompok_usaha)}</span>
                    <a className="text-xs text-sky-700 hover:underline" href={href(`/panduan/${String(d.profil.kelompok_usaha)}`)}>Panduan analisis sektor →</a>
                  </div>
                ) : null}
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                  <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">Ringkasan bisnis</div>
                  <p className="whitespace-pre-line text-sm leading-relaxed text-slate-800">{String(d.profil.ringkasan_bisnis || '—')}</p>
                </div>
                {adaSwot(d.profil) && (
                  <div>
                    <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">Analisis SWOT</div>
                    <SwotKartu profil={d.profil} />
                  </div>
                )}
              </div>
              {!d.profil.jenis_saham && !d.profil.ringkasan_bisnis && !adaSwot(d.profil) && (
                <p className="mt-2 text-xs text-slate-400">Belum ada catatan bisnis. Klik “Ubah” untuk mengisi jenis saham, ringkasan, dan SWOT.</p>
              )}
            </Card>

            <Card judul="Profil">
              <ProfilKartu profil={d.profil} />
            </Card>

            <Card judul="Timeline kejadian">
              <TimelineKejadian kode={kode} batas={8} onSemua={onBukaTimeline} />
            </Card>

            <TabelKeuangan kode={kode}
              aksi={<a className="text-xs text-sky-700 hover:underline" href="#" onClick={(e) => { e.preventDefault(); onBukaKeuangan() }}>Grafik &amp; rincian →</a>} />

            <KorporasiPanel kode={kode} emitenId={d.profil.id} />

            <Card judul="KPI terbaru" aksi={<a className="text-xs text-sky-700 hover:underline" href={href(`/kpi/${kode}`)}>Kinerja KPI dari tahun ke tahun →</a>}>
              {Object.keys(d.kpi_terbaru).length === 0 ? (
                <p className="text-sm text-slate-400">Belum ada nilai KPI. Tambahkan di tab Bisnis &amp; aset → KPI atau Data Manual → Nilai KPI.</p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {Object.entries(d.kpi_terbaru).map(([kodeKpi, k]) => (
                    <Stat key={kodeKpi} label={k.nama} nilai={`${angka(k.nilai, 2)} ${k.satuan}`} sub={tanggal(k.tanggal_data)} />
                  ))}
                </div>
              )}
            </Card>
          </div>
        )
      }}
    </Muat>
  )
}

function Tren({ kode }: { kode: string }) {
  return <TrenKeuangan kode={kode} />
}

export default function EmitenDetailPage({ kode }: { kode: string }) {
  // Tab & sub-tab tersimpan di alamat (?tab=valuasi&sub=skenario) agar tetap terbuka setelah refresh.
  const [tab, setTab] = useTabUrl<TabId>('tab', 'ringkasan', TABS.map((t) => t.id))
  const [keu, setKeu] = useTabUrl<SubKeu>('keu', 'tren', SUB_KEU.map((t) => t.id))
  const [bis, setBis] = useTabUrl<SubBis>('bis', 'overview', SUB_BIS.map((t) => t.id))
  const [val, setVal] = useTabUrl<SubVal>('val', 'nilai', SUB_VAL.map((t) => t.id))
  const kodeUp = kode.toUpperCase()
  const q = useRingkasan(kode)
  const ada = !!q.data
  useEffect(() => { if (ada) catatEmitenTerakhir(kodeUp) }, [ada, kodeUp])
  const tautanAksi = 'inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50'
  return (
    <div>
      <a href={href('/emiten')} className="mb-2 inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-700">
        <ArrowLeft className="h-4 w-4" /> Daftar emiten
      </a>
      <Judul aksi={
        <div className="flex flex-wrap gap-2">
          <a href={href(`/banding?kode=${kodeUp}`)} className={tautanAksi} title="Bandingkan emiten ini dengan emiten lain"><Scale className="h-4 w-4" /> Bandingkan</a>
          <a href={href(`/kpi/${kodeUp}`)} className={tautanAksi} title="KPI operasional dari tahun ke tahun"><LineChart className="h-4 w-4" /> Kinerja KPI</a>
        </div>
      }>
        {kodeUp}
        {q.data && <span className="ml-2 text-base font-normal text-slate-500">{q.data.profil.nama}</span>}
      </Judul>
      <Tabs tabs={TABS} aktif={tab} onPilih={setTab} />
      <div className="space-y-4 pt-4">
        {tab === 'ringkasan' && <Ringkasan kode={kode} onBukaValuasi={() => { setTab('valuasi'); setVal('skenario') }} onBukaCatatan={() => { setTab('bisnis'); setBis('overview') }}
          onBukaTimeline={() => { setTab('bisnis'); setBis('timeline') }} onBukaKeuangan={() => { setTab('keuangan'); setKeu('tren') }} />}
        {tab === 'keuangan' && (
          <>
            <SubTabs tabs={SUB_KEU} aktif={keu} onPilih={setKeu} />
            {keu === 'tren' && <Tren kode={kode} />}
            {keu === 'sektoral' && <SektoralPanel kode={kode} />}
            {keu === 'segmen' && <SegmenPanel kode={kode} />}
            {keu === 'catatan' && <CatatanPdfPanel kode={kode} />}
            {keu === 'kelola' && q.data && <KelolaLaporan kode={kode} emitenId={q.data.profil.id} tipe={q.data.profil.tipe_laporan} />}
          </>
        )}
        {tab === 'bisnis' && (
          <>
            <SubTabs tabs={SUB_BIS} aktif={bis} onPilih={setBis} />
            {q.data && bis === 'overview' && <BisnisOverview kode={kode} />}
            {q.data && bis === 'aset' && <TambahBisnis emitenId={q.data.profil.id} kode={kode} hanya={['aset', 'metrik-aset']}><AsetPanel kode={kode} /></TambahBisnis>}
            {q.data && bis === 'kpi' && <TambahBisnis emitenId={q.data.profil.id} kode={kode} hanya={['kpi-nilai']}><KpiIsi kode={kode} tanpaTautan /></TambahBisnis>}
            {q.data && bis === 'timeline' && <TambahBisnis emitenId={q.data.profil.id} kode={kode} hanya={['kejadian', 'pembaruan-kejadian']}><TimelineKejadian kode={kode} /></TambahBisnis>}
          </>
        )}
        {tab === 'valuasi' && (
          <>
            <SubTabs tabs={SUB_VAL} aktif={val} onPilih={setVal} />
            {val === 'nilai' ? <NilaiWajarPanel kode={kode} /> : val === 'dokumen' ? <DokumenRisetPanel kode={kode} emitenId={q.data?.profil.id} /> : <AnalisisPanel kode={kode} bagian={BAGIAN_ANALISIS[val]} emitenId={q.data?.profil.id ?? null} />}
          </>
        )}
      </div>
    </div>
  )
}
