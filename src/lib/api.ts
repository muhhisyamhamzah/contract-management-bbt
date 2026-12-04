// Penghubung website ke backend (FastAPI, folder backend/). Pola sama dengan Sismon (src/lib/api.ts di sana).
//
// - Token masuk disimpan di sessionStorage: hilang saat tab ditutup, tidak ada "ingat saya".
//   Kalau sessionStorage tidak bisa dipakai (mode privat sebagian browser), token tetap disimpan di memori tab ini.
// - Semua galat backend berbentuk { detail, kode, kolom?, sisaPercobaan?, sisaDetik? } (docs/RANCANGAN-BACKEND.md
//   bagian 2) dan dibaca menjadi GalatApi. `detail` boleh langsung ditampilkan ke pengguna.
// - Jawaban 401 untuk permintaan yang membawa token berarti sesi habis (token kedaluwarsa, kata sandi diganti di
//   perangkat lain, atau akun dinonaktifkan). Token dihapus dan pendengar saatSesiHabis() dipanggil.
//
// Cara pakai:
//   const akun = await api<Akun>('/api/auth/saya')

/**
 * Alamat backend, seperti Sismon (4 Des 2026):
 * - VITE_API_URL tidak diisi (pengembangan, `npm run dev`): http://localhost:8000.
 * - VITE_API_URL kosong (.env.production, build untuk server kantor): backend di alamat yang sama dengan halaman
 *   (Nginx meneruskan /api ke backend). Alamat website bisa diganti tim IT tanpa build ulang.
 * - VITE_API_URL berisi alamat: backend di alamat itu.
 */
export function alamatApi(nilai: string | undefined): string {
  return (nilai ?? 'http://localhost:8000').replace(/\/+$/, '')
}

export const API_URL = alamatApi(import.meta.env.VITE_API_URL)

/** Tautan file dari backend: jalur (/api/berkas/…, mode disk) diberi alamat backend; tautan lengkap (R2) dibiarkan. */
export function alamatTautan(url: string): string {
  return url.startsWith('/') ? `${API_URL}${url}` : url
}

export const KUNCI_TOKEN = 'cm-bbt-token'

export const PESAN_TANPA_SERVER = 'Tidak bisa terhubung ke server. Pastikan backend sudah berjalan, lalu coba lagi.'

export const PESAN_WAKTU_HABIS = 'Server tidak menjawab. Coba lagi sebentar lagi.'

/** Batas tunggu satu permintaan. Cukup untuk database Neon yang baru bangun, tapi halaman tidak macet selamanya. */
export const BATAS_TUNGGU_MS = 15000

const PESAN_CADANGAN = 'Terjadi galat. Coba lagi.'

// Cadangan kalau sessionStorage tidak bisa dipakai.
let tokenMemori: string | null = null

export function ambilToken(): string | null {
  try {
    const token = sessionStorage.getItem(KUNCI_TOKEN)
    if (token !== null) return token
  } catch {
    // sessionStorage tidak tersedia: pakai token di memori
  }
  return tokenMemori
}

export function simpanToken(token: string): void {
  tokenMemori = token
  try {
    sessionStorage.setItem(KUNCI_TOKEN, token)
  } catch {
    // sessionStorage tidak tersedia: token cukup di memori tab ini
  }
}

export function hapusToken(): void {
  tokenMemori = null
  try {
    sessionStorage.removeItem(KUNCI_TOKEN)
  } catch {
    // sessionStorage tidak tersedia
  }
}

/** Galat dari backend (atau dari jaringan, status 0). */
export class GalatApi extends Error {
  status: number
  kode: string
  /** Pesan per kotak isian (galat 422), kuncinya nama field camelCase, misalnya sandiLama. */
  kolom: Record<string, string>
  /** Sisa percobaan masuk (SANDI_SALAH). */
  sisaPercobaan?: number
  /** Sisa lama akun dikunci dalam detik (TERKUNCI). */
  sisaDetik?: number

  constructor(status: number, badan: unknown) {
    const b = typeof badan === 'object' && badan !== null ? (badan as Record<string, unknown>) : {}
    const pesan =
      typeof b.detail === 'string'
        ? b.detail
        : status === 0
          ? PESAN_TANPA_SERVER
          : `Terjadi galat di server (${status}). Coba lagi sebentar lagi.`
    super(pesan)
    this.name = 'GalatApi'
    this.status = status
    this.kode = typeof b.kode === 'string' ? b.kode : status === 0 ? 'TANPA_SERVER' : 'GALAT_SERVER'
    this.kolom = {}
    if (typeof b.kolom === 'object' && b.kolom !== null) {
      for (const [k, v] of Object.entries(b.kolom)) if (typeof v === 'string') this.kolom[k] = v
    }
    if (typeof b.sisaPercobaan === 'number') this.sisaPercobaan = b.sisaPercobaan
    if (typeof b.sisaDetik === 'number') this.sisaDetik = b.sisaDetik
  }
}

const pendengarSesiHabis = new Set<() => void>()

/** Mendengar saat sesi habis (401 dengan token). Mengembalikan fungsi untuk berhenti mendengar. */
export function saatSesiHabis(dengar: () => void): () => void {
  pendengarSesiHabis.add(dengar)
  return () => {
    pendengarSesiHabis.delete(dengar)
  }
}

type Metode = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'

/** Opsi tambahan permintaan: kunci Idempotency (POST yang bisa membuat data ganda) dan batas tunggu sendiri. */
export type OpsiApi = { kunci?: string; batasMs?: number }

/** Batas tunggu unggahan file: 5 menit, cukup untuk file 25 MB di koneksi sekitar 1 Mbps. */
export const BATAS_TUNGGU_UNGGAH_MS = 300_000

/** Jeda dan jumlah ulangan saat server menjawab MASIH_DIPROSES (permintaan yang sama sedang dikerjakan). */
const JEDA_ULANG_MS = 1500
const MAKS_ULANG = 3

const tunggu = (ms: number) => new Promise<void>((selesai) => setTimeout(selesai, ms))

async function kirimSekali<T>(path: string, metode: Metode, isi: unknown, opsi: OpsiApi): Promise<T> {
  const token = ambilToken()
  const formulir = isi instanceof FormData
  const headers: Record<string, string> = {}
  // FormData: Content-Type (dengan pembatas multipart) diisi browser sendiri.
  if (isi !== undefined && !formulir) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`
  if (opsi.kunci) headers['Idempotency-Key'] = opsi.kunci

  let jawab: Response
  try {
    jawab = await fetch(`${API_URL}${path}`, {
      method: metode,
      headers,
      body: isi === undefined ? undefined : formulir ? isi : JSON.stringify(isi),
      signal: AbortSignal.timeout(opsi.batasMs ?? BATAS_TUNGGU_MS),
    })
  } catch (e) {
    if (e instanceof DOMException && e.name === 'TimeoutError')
      throw new GalatApi(0, { detail: PESAN_WAKTU_HABIS, kode: 'WAKTU_HABIS' })
    throw new GalatApi(0, null)
  }

  // Sesi berganti selagi menunggu (Keluar, atau orang lain masuk di tab ini): jawaban ini milik sesi lama.
  // Dibuang supaya tidak menghidupkan lagi sesi lama (token baru dari ganti sandi) atau mengeluarkan sesi baru (401).
  if (ambilToken() !== token) {
    throw new GalatApi(0, { detail: 'Sesi sudah berganti. Muat ulang halaman.', kode: 'SESI_BERGANTI' })
  }

  if (!jawab.ok) {
    let badan: unknown = null
    try {
      badan = await jawab.json()
    } catch {
      // badan jawaban bukan JSON (misalnya halaman galat dari proxy)
    }
    if (jawab.status === 401 && token) {
      hapusToken()
      for (const dengar of [...pendengarSesiHabis]) dengar()
    }
    throw new GalatApi(jawab.status, badan)
  }

  if (jawab.status === 204) return undefined as T
  return (await jawab.json()) as T
}

export async function api<T>(path: string, metode: Metode = 'GET', isi?: unknown, opsi: OpsiApi = {}): Promise<T> {
  for (let ulang = 0; ; ulang++) {
    try {
      return await kirimSekali<T>(path, metode, isi, opsi)
    } catch (e) {
      // Permintaan dengan kunci yang sama masih dikerjakan server: tunggu sebentar, kirim ulang kunci yang sama.
      const diproses = opsi.kunci && e instanceof GalatApi && e.kode === 'MASIH_DIPROSES'
      if (!diproses || ulang >= MAKS_ULANG) throw e
      await tunggu(JEDA_ULANG_MS)
    }
  }
}

/** Pesan yang bisa ditampilkan ke pengguna untuk galat apa pun. */
export function pesanGalat(e: unknown): string {
  return e instanceof Error && e.message ? e.message : PESAN_CADANGAN
}

/** true kalau jawaban dibuang karena sesi berganti selagi menunggu (lihat api()). */
export function sesiBerganti(e: unknown): boolean {
  return e instanceof GalatApi && e.kode === 'SESI_BERGANTI'
}

/** Pesan untuk galat unggahan. File terlalu besar (413) memakai kalimat dari server, yang menyebut batasnya. */
export function pesanGalatUnggah(e: unknown): string {
  return pesanGalat(e)
}

/** Pesan galat untuk satu kotak isian dari galat 422, atau '' kalau tidak ada. */
export function pesanKolom(e: unknown, kolom: string): string {
  return e instanceof GalatApi ? (e.kolom[kolom] ?? '') : ''
}
