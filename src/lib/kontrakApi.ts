// Fungsi murni untuk berbicara dengan API kontrak (backend/app/routers/kontrak.py): isian, selisih perubahan,
// FormData unggahan, kunci Idempotency, dan penggabungan daftar. Tanpa panggilan jaringan, supaya mudah diuji.

import type { CatatanRiwayat, JenisDokumen, KetentuanKontrak, Kontrak, Perpanjangan } from '../types/kontrak'
import { GalatApi } from './api'
import type { DataFormKontrak } from './formKontrak'

/** Isian kontrak untuk API (camelCase, sama dengan IsianKontrakBaru di backend). */
export type IsianKontrakApi = {
  nama: string
  penyedia: string
  nomorPks: string
  tanggalPks: string
  tanggalMulai: string
  tanggalBerakhir: string
  nilai: number
  ketentuan: KetentuanKontrak
}

/** Isian ubah kontrak: revisi yang terakhir dibaca, ditambah field yang berubah saja. */
export type UbahanKontrak = { revisi: number } & Partial<IsianKontrakApi & { perpanjangan: Perpanjangan }>

export type IsianAdendumApi = { revisi: number; tanggalAdendum: string; tanggalBerakhir: string; nilai: number }

function trimKetentuan(k: KetentuanKontrak): KetentuanKontrak {
  return { pengakhiran: k.pengakhiran.trim(), denda: k.denda.trim(), jaminan: k.jaminan.trim(), keterangan: k.keterangan.trim() }
}

/** Kontrak baru. Perpanjangan tidak dikirim: kontrak baru selalu "Belum diproses". */
export function isianBaru(data: DataFormKontrak): IsianKontrakApi {
  return {
    nama: data.nama.trim(),
    penyedia: data.penyedia.trim(),
    nomorPks: data.nomorPks.trim(),
    tanggalPks: data.tanggalPks,
    tanggalMulai: data.tanggalMulai,
    tanggalBerakhir: data.tanggalBerakhir,
    nilai: Number(data.nilai),
    ketentuan: trimKetentuan(data.ketentuan),
  }
}

/** Hanya field yang berbeda dari kontrak lama (setelah trim), selalu dengan `revisi` kontrak lama. */
export function ubahanKontrak(lama: Kontrak, data: DataFormKontrak): UbahanKontrak {
  const baru = { ...isianBaru(data), perpanjangan: data.perpanjangan }
  const ubahan: UbahanKontrak = { revisi: lama.revisi }
  const kolom = ['nama', 'penyedia', 'nomorPks', 'tanggalPks', 'tanggalMulai', 'tanggalBerakhir', 'nilai', 'perpanjangan'] as const
  for (const k of kolom) {
    if (baru[k] !== lama[k]) Object.assign(ubahan, { [k]: baru[k] })
  }
  const ketentuanBerubah = (Object.keys(baru.ketentuan) as (keyof KetentuanKontrak)[]).some(
    (k) => baru.ketentuan[k] !== lama.ketentuan[k],
  )
  if (ketentuanBerubah) ubahan.ketentuan = baru.ketentuan
  return ubahan
}

/** true kalau ada yang berubah selain revisi. */
export function adaUbahan(u: UbahanKontrak): boolean {
  return Object.keys(u).some((k) => k !== 'revisi')
}

/** Bagian `data` (JSON) ditambah file, untuk POST /api/kontrak dan POST /api/kontrak/{id}/pks. */
export function formDataKontrak(data: object, file?: File, namaFile = 'filePks'): FormData {
  const fd = new FormData()
  fd.append('data', JSON.stringify(data))
  if (file) fd.append(namaFile, file)
  return fd
}

export function formDataAdendum(isi: IsianAdendumApi, file: File): FormData {
  return formDataKontrak(isi, file, 'file')
}

export function formDataDokumen(file: File, jenis: JenisDokumen): FormData {
  const fd = new FormData()
  fd.append('file', file)
  fd.append('jenis', jenis)
  return fd
}

/** Kunci Idempotency: dibuat sekali per pengiriman form, dipakai lagi saat mengulang. */
export function buatKunci(): string {
  return crypto.randomUUID()
}

/** Mengganti kontrak di daftar sesuai id, atau menambahkannya di depan kalau belum ada. */
export function gantiDiDaftar(daftar: Kontrak[], baru: Kontrak): Kontrak[] {
  return daftar.some((k) => k.id === baru.id) ? daftar.map((k) => (k.id === baru.id ? baru : k)) : [baru, ...daftar]
}

/** Menggabungkan halaman riwayat: tanpa id ganda, terbaru dulu (id dibandingkan sebagai angka). */
export function gabungRiwayat(lama: CatatanRiwayat[], tambahan: CatatanRiwayat[]): CatatanRiwayat[] {
  const unik = new Map([...lama, ...tambahan].map((r) => [r.id, r]))
  return [...unik.values()].sort((a, b) => Number(b.id) - Number(a.id))
}

/**
 * Galat yang berarti data di layar sudah basi, jadi daftar kontrak perlu dimuat ulang: diubah orang lain, sudah
 * dihapus, atau sudah/belum ditandai selesai oleh orang lain.
 */
export function perluMuatUlang(e: unknown): boolean {
  return (
    e instanceof GalatApi &&
    (e.status === 404 || ['DATA_SUDAH_BERUBAH', 'SUDAH_SELESAI', 'BELUM_SELESAI'].includes(e.kode))
  )
}

/** Tanda satu file + jenis, supaya mengunggah ulang file yang sama memakai Idempotency-Key yang sama. */
export function tandaBerkas(file: File, jenis: JenisDokumen): string {
  return [file.name, file.size, file.lastModified, jenis].join('|')
}

/**
 * Unggah dulu, lalu segarkan data kontrak. Kalau hanya penyegaran yang gagal, unggahan tetap dianggap berhasil
 * (`gagalSegar` dipanggil supaya data dimuat ulang nanti), supaya pengguna tidak mengunggah dua kali.
 */
export async function unggahLaluSegarkan<T>(
  unggah: () => Promise<T>,
  segarkan: () => Promise<unknown>,
  gagalSegar: () => void,
): Promise<T> {
  const hasil = await unggah()
  try {
    await segarkan()
  } catch {
    gagalSegar()
  }
  return hasil
}
