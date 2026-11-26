// Fungsi murni untuk kelola akun lewat backend (fase 5, 26 Nov 2026). Dipakai PenyediaData; diuji di akunApi.test.ts.
// Endpoint: docs/RANCANGAN-BACKEND.md bagian 4 "Akun (admin)".

import type { Akun, Peran } from '../types/kontrak'
import { GalatApi } from './api'
import type { IsianAkunBaru } from './data'

/** Isi POST /api/akun. Email kantor dirapikan (huruf kecil) oleh server. */
export type IsianAkunApi = { nama: string; email: string; jabatan: string; peran: Peran; emailNotifikasi?: string }

export function isianAkunApi(isi: IsianAkunBaru): IsianAkunApi {
  const hasil: IsianAkunApi = { nama: isi.nama.trim(), email: isi.email.trim(), jabatan: isi.jabatan.trim(), peran: isi.peran }
  const pengingat = isi.emailNotifikasi?.trim()
  if (pengingat) hasil.emailNotifikasi = pengingat
  return hasil
}

/** Mengganti akun dengan id yang sama (urutan tetap), atau menambahkannya di akhir kalau baru. */
export function gantiAkunDiDaftar(daftar: Akun[], baru: Akun): Akun[] {
  return daftar.some((a) => a.id === baru.id) ? daftar.map((a) => (a.id === baru.id ? baru : a)) : [...daftar, baru]
}

export function buangAkun(daftar: Akun[], id: string): Akun[] {
  return daftar.filter((a) => a.id !== id)
}

/** Kode galat yang berarti daftar akun di layar sudah basi (admin lain baru saja mengubahnya). */
const KODE_BASI = ['AKUN_MASIH_AKTIF', 'SUDAH_NONAKTIF', 'SUDAH_AKTIF', 'ADMIN_TERAKHIR']

/** true kalau daftar akun perlu dimuat ulang setelah galat ini (akun sudah dihapus atau keadaannya berubah). */
export function perluMuatUlangAkun(e: unknown): boolean {
  return e instanceof GalatApi && (e.status === 404 || KODE_BASI.includes(e.kode))
}
