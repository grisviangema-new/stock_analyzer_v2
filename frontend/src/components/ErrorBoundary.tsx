import { Component, type ReactNode } from 'react'

export default class ErrorBoundary extends Component<{ children: ReactNode }, { galat: Error | null }> {
  state = { galat: null as Error | null }
  static getDerivedStateFromError(galat: Error) { return { galat } }
  render() {
    if (!this.state.galat) return this.props.children
    return (
      <div className="m-6 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
        <div className="font-semibold">Terjadi kesalahan saat menampilkan halaman.</div>
        <div className="mt-1 text-xs">{this.state.galat.message}</div>
        <button className="mt-3 rounded bg-rose-600 px-3 py-1 text-white" onClick={() => { location.hash = '#/'; this.setState({ galat: null }) }}>
          Kembali ke Dashboard
        </button>
      </div>
    )
  }
}
