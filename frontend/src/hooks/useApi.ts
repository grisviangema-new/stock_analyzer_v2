import { useEffect, useRef } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { bacaSkema, get, getList, kirim, type Params } from '@/lib/api'
import type { KpiStatistikRespons, RadarRespons,
  AsetDetail, HscItem, TugasImporRespons, AsetKinerjaRespons, SimulasiRespons, Banding, Dashboard, Emiten, KeuanganRespons, KpiSeri, NilaiMakro, NilaiWajarRespons, RingkasanEmiten, RingkasanMakro,
  ScreenerRespons, SegmenRespons, SektoralRespons, TimelineItem, TrenItem, Watchlist,
} from '@/lib/types'

export function useDashboard() {
  return useQuery({ queryKey: ['dashboard'], queryFn: () => get<Dashboard>('/dashboard/') })
}

export function useEmitenList(params: Params) {
  return useQuery({ queryKey: ['emiten', params], queryFn: () => getList<Emiten>('/emiten/', params) })
}

export function useRingkasan(kode: string) {
  return useQuery({
    queryKey: ['emiten', kode, 'ringkasan'],
    queryFn: () => get<RingkasanEmiten>(`/emiten/${kode}/ringkasan/`),
  })
}

export function useTren(kode: string, limit = 8) {
  return useQuery({
    queryKey: ['emiten', kode, 'tren', limit],
    queryFn: () => getList<TrenItem>(`/emiten/${kode}/tren/`, { limit }),
  })
}

/** Laporan sektoral sesuai kelompok usaha emiten (pertambangan, perkebunan, properti, retail, perbankan, dst). */
export function useSektoral(kode: string) {
  return useQuery({
    queryKey: ['emiten', kode, 'sektoral'],
    queryFn: () => get<SektoralRespons>(`/emiten/${kode}/sektoral/`, { limit: 24 }),
  })
}

/** Kontribusi segmen, eksposur kurs & sensitivitas dari tabel Breakdown. */
export function useSegmen(kode: string, laporan: number | null) {
  return useQuery({
    queryKey: ['emiten', kode, 'segmen', laporan],
    queryFn: () => get<SegmenRespons>(`/emiten/${kode}/segmen/`, { laporan }),
  })
}

/** Data grafik keuangan lengkap: laba rugi, neraca, arus kas, rasio & skor kesehatan. */
export function useKeuangan(kode: string) {
  return useQuery({
    queryKey: ['emiten', kode, 'keuangan'],
    queryFn: () => get<KeuanganRespons>(`/emiten/${kode}/keuangan/`, { limit: 60 }),
  })
}

export function useTimeline(kode: string) {
  return useQuery({
    queryKey: ['emiten', kode, 'timeline'],
    queryFn: () => getList<TimelineItem>(`/emiten/${kode}/timeline/`),
  })
}

export function useKpiSeri(kode: string) {
  return useQuery({
    queryKey: ['emiten', kode, 'kpi'],
    queryFn: () => getList<KpiSeri>(`/emiten/${kode}/kpi/`),
  })
}

export function useKpiStatistik(kode: string) {
  return useQuery({
    queryKey: ['emiten', kode, 'kpi-statistik'],
    queryFn: () => get<KpiStatistikRespons>(`/emiten/${kode}/kpi-statistik/`),
  })
}

export function useAsetEmiten(kode: string) {
  return useQuery({
    queryKey: ['emiten', kode, 'aset'],
    queryFn: () => getList<AsetDetail>(`/emiten/${kode}/aset/`),
  })
}

export function useBanding(params: Params, aktif: boolean) {
  return useQuery({
    queryKey: ['banding', params],
    queryFn: () => get<Banding>('/banding/', params),
    enabled: aktif,
  })
}

export function useRadar() {
  return useQuery({ queryKey: ['radar'], queryFn: () => get<RadarRespons>('/radar/'), staleTime: 60_000 })
}

/** Ringkasan semua indikator makro (dari database; tidak memanggil API luar). */
export function useRingkasanMakro(seri = 26) {
  return useQuery({
    queryKey: ['makro-ringkasan', seri],
    queryFn: () => get<RingkasanMakro>('/makro-ringkasan/', { seri }),
  })
}

/** Deret mingguan satu indikator untuk grafik besar (default 2 tahun). */
export function useSeriMakro(kode: string | null, minggu = 104) {
  const dari = new Date(Date.now() - minggu * 7 * 86_400_000).toISOString().slice(0, 10)
  return useQuery({
    queryKey: ['nilai-makro', kode, minggu],
    queryFn: () => getList<NilaiMakro>('/nilai-makro/', { indikator_kode: kode, dari, ordering: 'minggu_mulai' }),
    enabled: kode !== null,
  })
}

export function useWatchlist() {
  return useQuery({ queryKey: ['watchlist'], queryFn: () => getList<Watchlist>('/watchlist/') })
}

/** Daftar generik untuk sebuah endpoint, mis. useDaftar<Makro>('makro'). */
export function useDaftar<T>(kunci: string, params?: Params, aktif = true) {
  return useQuery({
    queryKey: ['daftar', kunci, params ?? {}],
    queryFn: () => getList<T>(`/${kunci}/`, params),
    enabled: aktif,
  })
}

/** Satu data lengkap (untuk mengisi formulir ubah). Daftar sering hanya memuat versi ringkas. */
export function useDetail(kunci: string, id: string | number | null) {
  return useQuery({
    queryKey: ['detail', kunci, id],
    queryFn: () => get<Record<string, unknown>>(`/${kunci}/${id}/`),
    enabled: id !== null,
    staleTime: 0,
  })
}

export function useSkema(kunci: string) {
  return useQuery({
    queryKey: ['skema', kunci],
    queryFn: () => bacaSkema(`/${kunci}/`),
    staleTime: 10 * 60_000,
  })
}

/** Simpan (POST bila tanpa id, PATCH bila ada id) dan hapus; semua cache disegarkan setelahnya. */
export function useSimpan(kunci: string) {
  const qc = useQueryClient()
  const segarkan = () => {
    void qc.invalidateQueries()
  }
  const simpan = useMutation({
    mutationFn: ({ id, data }: { id?: number | string; data: unknown }) =>
      id === undefined ? kirim<Record<string, unknown>>('post', `/${kunci}/`, data)
        : kirim<Record<string, unknown>>('patch', `/${kunci}/${id}/`, data),
    onSuccess: segarkan,
  })
  const hapus = useMutation({
    mutationFn: (id: number | string) => kirim<void>('delete', `/${kunci}/${id}/`),
    onSuccess: segarkan,
  })
  return { simpan, hapus }
}

/** Screener 9 kriteria Cheat Sheet. Dijalankan hanya setelah tombol Cari ditekan (aktif). */
export function useScreener(params: Params, aktif: boolean) {
  return useQuery({
    queryKey: ['screener', params],
    queryFn: () => get<ScreenerRespons>('/screener/', params),
    enabled: aktif,
  })
}

/** Nilai wajar 5 metode + skrining untuk satu emiten; asumsi dapat diubah lewat params. */
export function useNilaiWajar(kode: string, params: Params) {
  return useQuery({
    queryKey: ['nilai-wajar', kode, params],
    queryFn: () => get<NilaiWajarRespons>(`/nilai-wajar/${kode}/`, params),
  })
}

/** Kinerja per aset operasional (dari Breakdown yang ditautkan ke aset) + patokan simulator. */
export function useAsetKinerja(kode: string, laporan: number | null, jenis: string | null) {
  return useQuery({
    queryKey: ['emiten', kode, 'aset-kinerja', laporan, jenis],
    queryFn: () => get<AsetKinerjaRespons>(`/emiten/${kode}/aset-kinerja/`, { laporan, jenis }),
  })
}

/** Simulasi aset/proyek baru; dijalankan hanya setelah tombol Hitung ditekan (aktif). */
export function useSimulasiAset(kode: string, params: Params, aktif: boolean) {
  return useQuery({
    queryKey: ['emiten', kode, 'simulasi-aset', params],
    queryFn: () => get<SimulasiRespons>(`/emiten/${kode}/simulasi-aset/`, params),
    enabled: aktif,
  })
}

/** Daftar konsentrasi kepemilikan (HSC); params.terbaru=true = pengumuman terbaru saja. */
export function useHsc(params: Params) {
  return useQuery({ queryKey: ['hsc', params], queryFn: () => getList<HscItem>('/hsc/', params) })
}

/** Katalog + status proses impor latar; menyegarkan tiap 2 detik selama ada proses berjalan. */
export function useTugasImpor() {
  const qc = useQueryClient()
  const q = useQuery({
    queryKey: ['impor-tugas'],
    queryFn: () => get<TugasImporRespons>('/impor/tugas/'),
    refetchInterval: (query) => (query.state.data?.job?.status === 'berjalan' ? 2000 : false),
  })
  const mulai = useMutation({
    mutationFn: (body: { tugas: string[]; kering: boolean; minggu: number; riwayat_tahun: number }) =>
      kirim<TugasImporRespons>('post', '/impor/tugas/', body),
    onSuccess: (r) => qc.setQueryData(['impor-tugas'], r),
  })
  // proses selesai -> segarkan semua data lain (harga, laporan, makro, HSC)
  const status = q.data?.job?.status
  const idJob = q.data?.job?.id
  const terakhir = useRef<number | null | undefined>(undefined)
  useEffect(() => {
    if (!status || status === 'berjalan') {
      if (status === 'berjalan') terakhir.current = null // ada proses berjalan: tandai agar selesainya menyegarkan data
      return
    }
    if (terakhir.current === null) void qc.invalidateQueries({ predicate: (x) => x.queryKey[0] !== 'impor-tugas' })
    terakhir.current = idJob
  }, [status, idJob, qc])
  return { q, mulai }
}
