// Akun contoh untuk daftar akun di menu Admin sampai fase 5 (riwayat dan kontrak sudah dari server). Semua nama fiktif dan berisi kata "Contoh".
// Kata sandi ditulis terbuka HANYA untuk demo. Backend nanti menyimpan hash, bukan teks asli.

import type { Akun } from '../types/kontrak'

/** Kata sandi semua akun contoh. Ditampilkan di halaman Masuk supaya demo mudah. */
export const SANDI_CONTOH = 'contoh123'

/** Waktu ISO sekian hari dan jam yang lalu. */
function lalu(hari: number, jam = 0): string {
  return new Date(Date.now() - (hari * 24 + jam) * 60 * 60 * 1000).toISOString()
}

export const akunContoh: Akun[] = [
  {
    id: 'a1',
    nama: 'Wahyu Contoh',
    email: 'wahyu.contoh@banktanah.id',
    emailNotifikasi: 'wahyu.contoh.pribadi@gmail.com',
    jabatan: 'Kepala Divisi Umum',
    peran: 'pengguna',
    aktif: true,
    sandi: SANDI_CONTOH,
  },
  {
    id: 'a2',
    nama: 'Dewi Contoh',
    email: 'dewi.contoh@banktanah.id',
    emailNotifikasi: 'dewi.contoh.pribadi@gmail.com',
    jabatan: 'Tim Pengadaan',
    peran: 'pengguna',
    aktif: true,
    sandi: SANDI_CONTOH,
  },
  {
    id: 'a3',
    nama: 'Rizal Contoh',
    email: 'rizal.contoh@banktanah.id',
    jabatan: 'Tim Pengadaan',
    peran: 'pengguna',
    aktif: true,
    sandi: SANDI_CONTOH,
  },
  {
    id: 'a4',
    nama: 'Sari Contoh',
    email: 'sari.contoh@banktanah.id',
    jabatan: 'Tim Pengadaan',
    peran: 'pengguna',
    aktif: false,
    sandi: SANDI_CONTOH,
    nonaktif: {
      alasan: 'Pindah divisi atau unit',
      keterangan: 'Pindah ke Divisi Keuangan Contoh',
      waktu: lalu(3, 5),
      oleh: 'Admin Contoh',
    },
  },
  {
    id: 'a5',
    nama: 'Admin Contoh',
    email: 'admin.contoh@banktanah.id',
    jabatan: 'Tim IT',
    peran: 'admin',
    aktif: true,
    sandi: SANDI_CONTOH,
  },
]
