import axios, { AxiosError } from 'axios'

// Di mode dev, Vite meneruskan /api ke Django (lihat vite.config.ts).
export const api = axios.create({ baseURL: '/api', timeout: 30_000 })

export type Params = Record<string, string | number | boolean | null | undefined>

/** Buang parameter kosong supaya tidak terkirim sebagai ?x= */
export function bersihkan(params?: Params): Record<string, string | number | boolean> {
  const out: Record<string, string | number | boolean> = {}
  if (!params) return out
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== '') out[k] = v
  }
  return out
}

/** Respons list backend = array biasa; tetap aman bila suatu saat dipaginasi ({results}). */
export function unwrap<T>(data: unknown): T[] {
  if (Array.isArray(data)) return data as T[]
  if (data && typeof data === 'object' && Array.isArray((data as { results?: unknown }).results)) {
    return (data as { results: T[] }).results
  }
  return []
}

export class ApiError extends Error {
  status: number
  /** galat per field dari DRF (400): { nama_field: ['pesan'] } */
  fields: Record<string, string[]>
  constructor(message: string, status = 0, fields: Record<string, string[]> = {}) {
    super(message)
    this.status = status
    this.fields = fields
  }
}

function ubahGalat(e: unknown): ApiError {
  if (!axios.isAxiosError(e)) return new ApiError(e instanceof Error ? e.message : 'Galat tak dikenal')
  const err = e as AxiosError<unknown>
  if (!err.response) {
    return new ApiError('Tidak bisa menghubungi server. Pastikan backend Django berjalan di 127.0.0.1:8000.')
  }
  const { status, data } = err.response
  const fields: Record<string, string[]> = {}
  let pesan = `Permintaan gagal (HTTP ${status}).`
  if (data && typeof data === 'object' && !Array.isArray(data)) {
    const d = data as Record<string, unknown>
    if (typeof d.detail === 'string') pesan = d.detail
    else if (status === 400) {
      for (const [k, v] of Object.entries(d)) {
        fields[k] = Array.isArray(v) ? v.map(String) : [typeof v === 'string' ? v : JSON.stringify(v)]
      }
      pesan = 'Data belum valid, periksa isian yang ditandai.'
    }
  } else if (status === 404) pesan = 'Data tidak ditemukan.'
  else if (status >= 500) pesan = 'Terjadi galat di server (500). Lihat terminal Django untuk detailnya.'
  return new ApiError(pesan, status, fields)
}

export async function get<T>(path: string, params?: Params): Promise<T> {
  try {
    return (await api.get<T>(path, { params: bersihkan(params) })).data
  } catch (e) {
    throw ubahGalat(e)
  }
}

export async function getList<T>(path: string, params?: Params): Promise<T[]> {
  return unwrap<T>(await get<unknown>(path, params))
}

export async function kirim<T>(
  metode: 'post' | 'patch' | 'put' | 'delete',
  path: string,
  body?: unknown,
): Promise<T> {
  try {
    const res = await api.request<T>({ method: metode, url: path, data: body })
    return res.data
  } catch (e) {
    throw ubahGalat(e)
  }
}

/** Kirim form-data berisi berkas besar: tanpa batas waktu 30 detik, dengan kemajuan unggah (0-100). */
export async function unggah<T>(metode: 'post' | 'patch', path: string, data: FormData, kemajuan?: (persen: number) => void): Promise<T> {
  try {
    const res = await api.request<T>({
      method: metode, url: path, data, timeout: 0,
      onUploadProgress: (e) => { if (kemajuan && e.total) kemajuan(Math.round((e.loaded / e.total) * 100)) },
    })
    return res.data
  } catch (e) {
    throw ubahGalat(e)
  }
}

/** Baca skema field sebuah endpoint (HTTP OPTIONS) untuk membangun form otomatis. */
export interface FieldSchema {
  type: string
  required?: boolean
  read_only?: boolean
  label?: string
  help_text?: string
  max_length?: number
  choices?: { value: string | number; display_name: string }[]
}
export async function bacaSkema(path: string): Promise<Record<string, FieldSchema>> {
  try {
    const res = await api.options<{ actions?: { POST?: Record<string, FieldSchema> } }>(path)
    return res.data.actions?.POST ?? {}
  } catch (e) {
    throw ubahGalat(e)
  }
}
