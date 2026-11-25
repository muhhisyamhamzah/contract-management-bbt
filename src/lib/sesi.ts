// Membaca galat dari POST /api/auth/masuk menjadi HasilMasuk, supaya halaman Masuk bisa memilih pesannya.
// Kode galat dari backend: backend/app/routers/auth.py.

import { GalatApi, pesanGalat } from './api'
import type { HasilMasuk } from './data'

export function hasilMasukDariGalat(e: unknown): Exclude<HasilMasuk, { berhasil: true }> {
  if (e instanceof GalatApi) {
    if (e.kode === 'AKUN_TIDAK_DITEMUKAN') return { berhasil: false, alasan: 'tidak-ada' }
    if (e.kode === 'AKUN_NONAKTIF') return { berhasil: false, alasan: 'nonaktif' }
    if (e.kode === 'SANDI_SALAH' && e.sisaPercobaan !== undefined)
      return { berhasil: false, alasan: 'sandi', sisaPercobaan: e.sisaPercobaan }
    if (e.kode === 'TERKUNCI' && e.sisaDetik !== undefined)
      return { berhasil: false, alasan: 'terkunci', sisaDetik: e.sisaDetik }
  }
  return { berhasil: false, alasan: 'galat', pesan: pesanGalat(e) }
}
