import { useEffect } from 'react'
import Layout from '@/components/Layout'
import { cocok, useRoute } from '@/lib/router'
import BandingPage from '@/pages/BandingPage'
import DashboardPage from '@/pages/DashboardPage'
import DataPage from '@/pages/DataPage'
import EmitenDetailPage from '@/pages/EmitenDetailPage'
import ImporDataPage from '@/pages/ImporDataPage'
import KpiKinerjaPage from '@/pages/KpiKinerjaPage'
import EmitenListPage from '@/pages/EmitenListPage'
import MakroSektorPage from '@/pages/MakroSektorPage'
import PanduanSektorPage from '@/pages/PanduanSektorPage'
import ScreenerPage from '@/pages/ScreenerPage'
import WatchlistPage from '@/pages/WatchlistPage'

export default function App() {
  const path = useRoute()
  const halaman = path.split('?')[0]
  // Pindah halaman lewat hash tidak mengembalikan posisi gulir; tanpa ini halaman baru terbuka di tengah/bawah.
  useEffect(() => { window.scrollTo(0, 0) }, [halaman])
  const detail = cocok('/emiten/:kode', path)
  const data = cocok('/data/:resource', path)
  const kpi = cocok('/kpi/:kode', path)
  const panduan = cocok('/panduan/:kode', path)

  let isi
  if (halaman === '/') isi = <DashboardPage />
  else if (halaman === '/emiten') isi = <EmitenListPage />
  else if (detail) isi = <EmitenDetailPage key={detail.kode} kode={detail.kode} />
  else if (halaman === '/watchlist') isi = <WatchlistPage />
  else if (halaman === '/makro') isi = <MakroSektorPage />
  else if (halaman === '/panduan') isi = <PanduanSektorPage />
  else if (panduan) isi = <PanduanSektorPage kode={panduan.kode} />
  else if (halaman === '/banding') isi = <BandingPage />
  else if (halaman === '/screener') isi = <ScreenerPage />
  else if (halaman === '/kpi') isi = <KpiKinerjaPage />
  else if (kpi) isi = <KpiKinerjaPage kode={kpi.kode.toUpperCase()} />
  else if (halaman === '/impor' || halaman === '/hsc') isi = <ImporDataPage />
  else if (halaman === '/data') isi = <DataPage />
  else if (data) isi = <DataPage resource={data.resource} />
  else isi = <div className="py-10 text-center text-slate-500">Halaman tidak ditemukan.</div>

  return <Layout path={halaman}>{isi}</Layout>
}
