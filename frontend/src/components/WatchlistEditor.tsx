import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ApiError, kirim } from '@/lib/api'
import { Button, ErrorBox } from '@/components/ui'
import { INPUT, Kolom } from '@/components/FormBantu'
import { angka, keAngka, persen, warnaTanda } from '@/lib/format'
import {
  angkaInput, cekSkenario, cekUrutanRencana, jarakKeCutLoss, jarakPersen, nilaiHarapan, rasioRisikoImbalan, teksInput,
  URUTAN_SKENARIO, type JenisSkenario,
} from '@/lib/rencanaHitung'
import type { Watchlist } from '@/lib/types'

const NAMA: Record<JenisSkenario, string> = { BEAR: 'Bear (pesimis)', BASE: 'Base (dasar)', BULL: 'Bull (optimis)' }
interface Baris { harga: string; peluang: string; horizon: string; asumsi: string }
const KOSONG: Baris = { harga: '', peluang: '', horizon: '', asumsi: '' }

/** Rencana lengkap satu emiten di watchlist: jenis (trading/investasi), zona beli, cut loss, target, porsi,
 *  tesis, kondisi keluar, evaluasi, jadwal tinjau, dan skenario bear/base/bull. */
export default function WatchlistEditor({ w, onTutup }: { w: Watchlist; onTutup: () => void }) {
  const qc = useQueryClient()
  const [jenis, setJenis] = useState<string>(w.jenis)
  const [zb, setZb] = useState(teksInput(w.zona_beli_bawah))
  const [za, setZa] = useState(teksInput(w.zona_beli_atas))
  const [cut, setCut] = useState(teksInput(w.harga_cut_loss))
  const [t1, setT1] = useState(teksInput(w.target_1))
  const [t2, setT2] = useState(teksInput(w.target_2))
  const [porsi, setPorsi] = useState(teksInput(w.alokasi_persen))
  const [horizon, setHorizon] = useState(w.horizon)
  const [tinjau, setTinjau] = useState(w.tanggal_tinjau ?? '')
  const [alasan, setAlasan] = useState(w.alasan)
  const [keluar, setKeluar] = useState(w.kondisi_keluar)
  const [evaluasi, setEvaluasi] = useState(w.catatan_evaluasi)
  const [baris, setBaris] = useState<Record<JenisSkenario, Baris>>(() => {
    const awal = { BEAR: { ...KOSONG }, BASE: { ...KOSONG }, BULL: { ...KOSONG } }
    for (const s of w.skenario) {
      awal[s.skenario] = { harga: teksInput(s.harga_target), peluang: teksInput(s.probabilitas), horizon: s.horizon_bulan === null ? '' : String(s.horizon_bulan), asumsi: s.asumsi }
    }
    return awal
  })
  const ubah = (k: JenisSkenario, f: keyof Baris, v: string) => setBaris((b) => ({ ...b, [k]: { ...b[k], [f]: v } }))

  const harga = keAngka(w.harga_terakhir)
  const nZb = angkaInput(zb)
  const nZa = angkaInput(za)
  const nCut = angkaInput(cut)
  const nT1 = angkaInput(t1)
  const nT2 = angkaInput(t2)
  const nPorsi = angkaInput(porsi)
  const hargaSk = Object.fromEntries(URUTAN_SKENARIO.map((k) => [k, angkaInput(baris[k].harga)])) as Record<JenisSkenario, number | null>
  const peluangSk = Object.fromEntries(URUTAN_SKENARIO.map((k) => [k, angkaInput(baris[k].peluang)])) as Record<JenisSkenario, number | null>
  const galatW = cekUrutanRencana(nZb, nZa, nCut, nT1, nT2)
  if (nPorsi !== null && (nPorsi < 0 || nPorsi > 100)) galatW.alokasi_persen = 'Porsi harus antara 0 dan 100%.'
  const galatS = cekSkenario(hargaSk, peluangSk)
  const adaGalatLokal = Object.keys(galatW).length + Object.keys(galatS).length > 0

  const zona = nZb !== null && nZa !== null ? (nZb + nZa) / 2 : (nZb ?? nZa)
  const masuk = w.posisi_lot !== null && w.harga_masuk_acuan !== null ? w.harga_masuk_acuan : (zona ?? harga)
  const rr = rasioRisikoImbalan(masuk, nCut, nT1)
  const harapan = nilaiHarapan(URUTAN_SKENARIO.map((k) => ({ harga: hargaSk[k], peluang: peluangSk[k] })))
  const trading = jenis === 'TRADING'

  const simpan = useMutation({
    mutationFn: async () => {
      await kirim('patch', `/watchlist/${w.id}/`, {
        jenis, zona_beli_bawah: nZb, zona_beli_atas: nZa, harga_cut_loss: nCut, target_1: nT1, target_2: nT2,
        alokasi_persen: nPorsi, horizon, tanggal_tinjau: tinjau || null, alasan, kondisi_keluar: keluar, catatan_evaluasi: evaluasi,
      })
      await kirim('post', '/skenario-harga/simpan-set/', {
        emiten: w.emiten,
        skenario: URUTAN_SKENARIO.filter((k) => hargaSk[k] !== null).map((k) => ({
          skenario: k, harga_target: hargaSk[k], probabilitas: peluangSk[k],
          horizon_bulan: baris[k].horizon.trim() === '' ? null : Number(baris[k].horizon), asumsi: baris[k].asumsi,
        })),
      })
    },
    onSuccess: () => { void qc.invalidateQueries(); onTutup() },
  })
  const galatApi = simpan.error instanceof ApiError ? simpan.error.fields : {}
  const g = (k: string) => galatW[k] ?? galatApi[k]

  return (
    <div className="space-y-4 rounded-md border border-sky-200 bg-sky-50/40 p-3">
      <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-4">
        <Kolom label="Jenis rencana">
          <select className={INPUT} value={jenis} onChange={(e) => setJenis(e.target.value)}>
            <option value="INVESTASI">Investment plan (jangka panjang)</option>
            <option value="TRADING">Trading plan (jangka pendek)</option>
          </select>
        </Kolom>
        <Kolom label="Porsi dari portofolio (%)" galat={g('alokasi_persen')}>
          <input className={INPUT} inputMode="decimal" value={porsi} onChange={(e) => setPorsi(e.target.value)} placeholder="mis. 10" />
        </Kolom>
        <Kolom label="Jangka waktu" galat={g('horizon')}>
          <input className={INPUT} value={horizon} onChange={(e) => setHorizon(e.target.value)} placeholder={trading ? 'mis. 1–4 minggu' : 'mis. 3–5 tahun'} />
        </Kolom>
        <Kolom label="Tinjau ulang pada" galat={g('tanggal_tinjau')}>
          <input type="date" className={INPUT} value={tinjau} onChange={(e) => setTinjau(e.target.value)} />
        </Kolom>
        <Kolom label="Zona beli bawah (Rp)" galat={g('zona_beli_bawah')}>
          <input className={INPUT} inputMode="decimal" value={zb} onChange={(e) => setZb(e.target.value)} placeholder="opsional" />
        </Kolom>
        <Kolom label="Zona beli atas / target beli (Rp)" galat={g('zona_beli_atas')}>
          <input className={INPUT} inputMode="decimal" value={za} onChange={(e) => setZa(e.target.value)} placeholder="harga tertinggi untuk beli" />
        </Kolom>
        <Kolom label="Cut loss (Rp)" galat={g('harga_cut_loss')}>
          <input className={INPUT} inputMode="decimal" value={cut} onChange={(e) => setCut(e.target.value)} placeholder="batas rugi" />
        </Kolom>
        <div className="hidden md:block" />
        <Kolom label="Target 1 / target jual (Rp)" galat={g('target_1')}>
          <input className={INPUT} inputMode="decimal" value={t1} onChange={(e) => setT1(e.target.value)} />
        </Kolom>
        <Kolom label="Target 2 (Rp)" galat={g('target_2')}>
          <input className={INPUT} inputMode="decimal" value={t2} onChange={(e) => setT2(e.target.value)} placeholder="opsional" />
        </Kolom>
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        <Kolom label={trading ? 'Setup / alasan masuk (pola, katalis, level kunci)' : 'Tesis investasi (mengapa layak dipegang)'} galat={g('alasan')}>
          <textarea className={INPUT} rows={3} value={alasan} onChange={(e) => setAlasan(e.target.value)} />
        </Kolom>
        <Kolom label="Kondisi keluar (selain cut loss/target)" galat={g('kondisi_keluar')}>
          <textarea className={INPUT} rows={3} value={keluar} onChange={(e) => setKeluar(e.target.value)}
            placeholder={trading ? 'mis. tembus support dengan volume besar' : 'mis. laba turun 2 kuartal berturut-turut, DER > 2x'} />
        </Kolom>
        <Kolom label="Catatan evaluasi (pelajaran, hasil akhir)" galat={g('catatan_evaluasi')}>
          <textarea className={INPUT} rows={3} value={evaluasi} onChange={(e) => setEvaluasi(e.target.value)} />
        </Kolom>
      </div>

      <div>
        <div className="mb-1 text-xs font-medium text-slate-600">Skenario harga (kosongkan harga bila tidak dipakai)</div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[40rem] text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500">
                <th className="px-1 py-1 font-medium">Skenario</th>
                <th className="px-1 py-1 font-medium">Target harga</th>
                <th className="px-1 py-1 font-medium">Selisih dari harga</th>
                <th className="px-1 py-1 font-medium">Peluang (%)</th>
                <th className="px-1 py-1 font-medium">Waktu (bln)</th>
                <th className="px-1 py-1 font-medium">Asumsi / pemicu</th>
              </tr>
            </thead>
            <tbody>
              {URUTAN_SKENARIO.map((k) => {
                const pot = jarakPersen(harga, hargaSk[k])
                return (
                  <tr key={k} className="align-top">
                    <td className="px-1 py-1 font-medium">{NAMA[k]}</td>
                    <td className="px-1 py-1">
                      <input className={INPUT} inputMode="decimal" value={baris[k].harga} onChange={(e) => ubah(k, 'harga', e.target.value)} />
                      {galatS[k] && <span className="block text-xs text-rose-600">{galatS[k]}</span>}
                    </td>
                    <td className={`px-1 py-1.5 tabular-nums ${warnaTanda(pot)}`}>{persen(pot, 1)}</td>
                    <td className="px-1 py-1"><input className={`${INPUT} w-20`} inputMode="decimal" value={baris[k].peluang} onChange={(e) => ubah(k, 'peluang', e.target.value)} /></td>
                    <td className="px-1 py-1"><input className={`${INPUT} w-16`} inputMode="numeric" value={baris[k].horizon} onChange={(e) => ubah(k, 'horizon', e.target.value)} /></td>
                    <td className="px-1 py-1"><input className={INPUT} value={baris[k].asumsi} onChange={(e) => ubah(k, 'asumsi', e.target.value)} placeholder="mis. margin turun / tender menang" /></td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        {(galatS.peluang ?? galatApi.probabilitas) && <p className="mt-1 text-xs text-rose-600">{galatS.peluang ?? galatApi.probabilitas}</p>}
        {galatApi.skenario && <p className="mt-1 text-xs text-rose-600">{galatApi.skenario.join(' ')}</p>}
      </div>

      <div className="flex flex-wrap gap-x-6 gap-y-1 rounded bg-white px-3 py-2 text-sm">
        <span>Harga sekarang: <b>{angka(harga, 0)}</b></span>
        <span>Jarak ke cut loss: <b className={warnaTanda(jarakKeCutLoss(harga, nCut))}>{persen(jarakKeCutLoss(harga, nCut), 1)}</b></span>
        <span title="(target 1 − harga masuk) ÷ (harga masuk − cut loss); harga masuk = titik tengah zona beli, rata-rata beli bila sudah dimiliki, atau harga sekarang">
          Imbalan : risiko <b>{rr === null ? '—' : `${angka(rr, 2)} : 1`}</b>
        </span>
        <span title="Rata-rata target skenario yang diberi peluang, tertimbang peluangnya">
          Nilai harapan <b>{harapan.nilai === null ? '—' : angka(harapan.nilai, 0)}</b>
          {harapan.nilai !== null && <> (<span className={warnaTanda(jarakPersen(harga, harapan.nilai))}>{persen(jarakPersen(harga, harapan.nilai), 1)}</span>)</>}
          {harapan.nilai !== null && harapan.totalPeluang < 99.9 && <span className="text-xs text-amber-700"> · total peluang baru {angka(harapan.totalPeluang, 0)}%</span>}
        </span>
      </div>

      {simpan.error != null && Object.keys(galatApi).length === 0 && <ErrorBox error={simpan.error} />}
      <div className="flex items-center gap-2">
        <Button disabled={simpan.isPending || adaGalatLokal} onClick={() => simpan.mutate()}>{simpan.isPending ? 'Menyimpan…' : 'Simpan'}</Button>
        <Button varian="abu" onClick={onTutup}>Batal</Button>
        {adaGalatLokal && <span className="text-xs text-rose-600">Perbaiki isian yang ditandai dulu.</span>}
      </div>
    </div>
  )
}
