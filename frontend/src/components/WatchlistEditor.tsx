import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ApiError, kirim } from '@/lib/api'
import { Button, ErrorBox } from '@/components/ui'
import { INPUT, Kolom } from '@/components/FormBantu'
import { angka, keAngka, persen, warnaTanda } from '@/lib/format'
import {
  angkaInput, cekSkenario, cekUrutanWatchlist, jarakKeCutLoss, jarakPersen, nilaiHarapan, rasioRisikoImbalan, teksInput,
  URUTAN_SKENARIO, type JenisSkenario,
} from '@/lib/rencanaHitung'
import type { Watchlist } from '@/lib/types'

const NAMA: Record<JenisSkenario, string> = { BEAR: 'Bear (pesimis)', BASE: 'Base (dasar)', BULL: 'Bull (optimis)' }
interface Baris { harga: string; peluang: string; horizon: string; asumsi: string }
const KOSONG: Baris = { harga: '', peluang: '', horizon: '', asumsi: '' }

/** Atur target beli, cut loss, target jual, dan skenario bear/base/bull satu emiten di watchlist. */
export default function WatchlistEditor({ w, onTutup }: { w: Watchlist; onTutup: () => void }) {
  const qc = useQueryClient()
  const [beli, setBeli] = useState(teksInput(w.harga_target_beli))
  const [cut, setCut] = useState(teksInput(w.harga_cut_loss))
  const [jual, setJual] = useState(teksInput(w.harga_target_jual))
  const [baris, setBaris] = useState<Record<JenisSkenario, Baris>>(() => {
    const awal = { BEAR: { ...KOSONG }, BASE: { ...KOSONG }, BULL: { ...KOSONG } }
    for (const s of w.skenario) {
      awal[s.skenario] = { harga: teksInput(s.harga_target), peluang: teksInput(s.probabilitas), horizon: s.horizon_bulan === null ? '' : String(s.horizon_bulan), asumsi: s.asumsi }
    }
    return awal
  })
  const ubah = (k: JenisSkenario, f: keyof Baris, v: string) => setBaris((b) => ({ ...b, [k]: { ...b[k], [f]: v } }))

  const harga = keAngka(w.harga_terakhir)
  const nBeli = angkaInput(beli)
  const nCut = angkaInput(cut)
  const nJual = angkaInput(jual)
  const hargaSk = Object.fromEntries(URUTAN_SKENARIO.map((k) => [k, angkaInput(baris[k].harga)])) as Record<JenisSkenario, number | null>
  const peluangSk = Object.fromEntries(URUTAN_SKENARIO.map((k) => [k, angkaInput(baris[k].peluang)])) as Record<JenisSkenario, number | null>
  const galatW = cekUrutanWatchlist(nBeli, nCut, nJual)
  const galatS = cekSkenario(hargaSk, peluangSk)
  const adaGalatLokal = Object.keys(galatW).length + Object.keys(galatS).length > 0

  const masuk = nBeli ?? harga
  const rr = rasioRisikoImbalan(masuk, nCut, nJual)
  const harapan = nilaiHarapan(URUTAN_SKENARIO.map((k) => ({ harga: hargaSk[k], peluang: peluangSk[k] })))

  const simpan = useMutation({
    mutationFn: async () => {
      await kirim('patch', `/watchlist/${w.id}/`, { harga_target_beli: nBeli, harga_cut_loss: nCut, harga_target_jual: nJual })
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

  return (
    <div className="space-y-4 rounded-md border border-sky-200 bg-sky-50/40 p-3">
      <div className="grid gap-3 sm:grid-cols-3">
        <Kolom label="Target beli (Rp)" galat={galatW.harga_target_beli ?? galatApi.harga_target_beli}>
          <input className={INPUT} inputMode="decimal" value={beli} onChange={(e) => setBeli(e.target.value)} placeholder="harga masuk yang diincar" />
        </Kolom>
        <Kolom label="Cut loss (Rp)" galat={galatW.harga_cut_loss ?? galatApi.harga_cut_loss}>
          <input className={INPUT} inputMode="decimal" value={cut} onChange={(e) => setCut(e.target.value)} placeholder="batas rugi" />
        </Kolom>
        <Kolom label="Target jual / target harga (Rp)" galat={galatW.harga_target_jual ?? galatApi.harga_target_jual}>
          <input className={INPUT} inputMode="decimal" value={jual} onChange={(e) => setJual(e.target.value)} placeholder="harga untuk ambil untung" />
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
        <span title="(target jual − harga masuk) ÷ (harga masuk − cut loss); harga masuk = target beli, atau harga sekarang bila kosong">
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
