// Jalur untuk membaca dan mengubah data (kontrak, akun, riwayat, sesi masuk) dari halaman mana pun.
// Isinya disediakan oleh src/components/PenyediaData.tsx.
// Masuk, sesi, profil, dan ganti kata sandi sudah lewat backend (fase 2, 25 Nov 2026).
// Kontrak, dokumen, dan riwayat juga lewat backend (fase 3B). Kelola akun di Admin lewat backend sejak fase 5.
//
// Cara pakai di komponen:
//   const { kontrak, tambahKontrak, ubahKontrak } = useData()

import { createContext, useContext } from 'react'
import type { Akun, CatatanNonaktif, Dokumen, JenisDokumen, Kontrak } from '../types/kontrak'
import type { IsianAdendumApi, IsianKontrakApi, UbahanKontrak } from './kontrakApi'

/** Batas percobaan masuk sebelum akun dikunci sementara. Sama dengan backend `batas_masuk.MAKS_PERCOBAAN_MASUK`. */
export const MAKS_PERCOBAAN_MASUK = 5

export type HasilMasuk =
  | { berhasil: true }
  | { berhasil: false; alasan: 'tidak-ada' | 'nonaktif' }
  | { berhasil: false; alasan: 'sandi'; sisaPercobaan: number }
  | { berhasil: false; alasan: 'terkunci'; sisaDetik: number }
  /** Server tidak bisa dihubungi atau menjawab galat lain. `pesan` boleh langsung ditampilkan. */
  | { berhasil: false; alasan: 'galat'; pesan: string }

export type IsianAkunBaru = Pick<Akun, 'nama' | 'email' | 'jabatan' | 'peran' | 'emailNotifikasi'>

/** Data diri yang boleh diubah pemilik akun di halaman Profil. Email kantor dan peran hanya diubah admin. */
export type IsianProfil = Pick<Akun, 'nama' | 'jabatan'>

/** Panjang minimal kata sandi baru (pola Sismon). */
export const MIN_PANJANG_SANDI = 8

export type NilaiData = {
  /** Daftar kontrak dari server (GET /api/kontrak), urut tanggal berakhir. Kosong sebelum masuk. */
  kontrak: Kontrak[]
  /** true setelah daftar kontrak pertama kali termuat. */
  kontrakDimuat: boolean
  /** Pesan galat saat daftar kontrak gagal dimuat, atau ''. */
  galatKontrak: string
  muatUlangKontrak: () => Promise<void>
  /** Naik setiap perubahan berhasil; useRiwayat memuat ulang riwayat saat nilai ini berubah. */
  nomorPerubahan: number
  /** Daftar akun di menu Admin (GET /api/akun). Hanya dimuat untuk admin; pengguna biasa selalu []. */
  akun: Akun[]
  akunDimuat: boolean
  /** Pesan galat saat daftar akun gagal dimuat, atau ''. */
  galatAkun: string
  /** Memuat ulang daftar akun dan pilihan alasan nonaktif (tombol "Coba lagi"). */
  muatUlangAkun: () => Promise<void>
  /** Pilihan alasan nonaktif dari server (GET /api/akun/alasan-nonaktif). */
  alasanNonaktif: string[]
  /** Akun yang sedang masuk, atau null kalau belum masuk. */
  pengguna: Akun | null
  /** false selama sesi dari token tersimpan sedang diperiksa ke server (GET /api/auth/saya). */
  sesiDimuat: boolean
  /** Pesan untuk halaman Masuk, misalnya sesi berakhir atau server tidak bisa dihubungi. '' kalau tidak ada. */
  pesanSesi: string

  masuk: (email: string, sandi: string) => Promise<HasilMasuk>
  /** Melepas notifikasi perangkat di browser ini (paling lama 3 detik), lalu menghapus sesi. */
  keluar: () => Promise<void>

  // Semua perubahan kontrak lewat server dan melempar GalatApi kalau gagal. 409 DATA_SUDAH_BERUBAH dan 404 memuat
  // ulang daftar kontrak lebih dulu, supaya layar menampilkan data terbaru.
  /** Kontrak baru dengan file PKS (wajib). `kunci` = Idempotency-Key, sekali per pengiriman form. */
  tambahKontrak: (isi: IsianKontrakApi, filePks: File, kunci: string) => Promise<Kontrak>
  /** Ubah kontrak tanpa file baru (field yang berubah saja, dengan revisi). */
  ubahKontrak: (id: string, ubahan: UbahanKontrak) => Promise<Kontrak>
  /** Ubah kontrak dengan PKS pengganti. PKS lama tetap tersimpan sebagai versi sebelumnya. */
  gantiPks: (id: string, ubahan: UbahanKontrak, filePks: File) => Promise<Kontrak>
  /** Menghapus kontrak secara permanen. Penghapusan dicatat di riwayat oleh server. */
  hapusKontrak: (id: string) => Promise<void>
  /**
   * Menandai kontrak selesai. Status adendum yang belum diputuskan atau sedang diproses ikut menjadi
   * "Tidak diperpanjang" (diatur server).
   */
  tandaiSelesai: (id: string, keterangan: string) => Promise<Kontrak>
  /** Membuka kembali kontrak yang sudah ditandai selesai. "Tidak diperpanjang" kembali menjadi "Belum diproses". */
  bukaKembaliKontrak: (id: string) => Promise<Kontrak>
  /** Unggah dokumen di Detail. PKS dan adendum menjadi versi baru dengan data yang sama. */
  tambahDokumen: (kontrakId: string, file: File, jenis: JenisDokumen, kunci: string) => Promise<Dokumen>
  /**
   * Adendum perpanjangan dalam satu langkah: file adendum masuk ke daftar dokumen, tanggal akhir dan nilai diganti,
   * perpanjangan menjadi "Sudah diperpanjang", dan riwayat dicatat (semua oleh server).
   */
  catatAdendum: (kontrakId: string, isi: IsianAdendumApi, file: File, kunci: string) => Promise<Kontrak>
  /** Tautan file bertanda tangan (berlaku 10 menit). Minta baru setiap kali membuka atau mengunduh. */
  tautanDokumen: (dokumenId: string, unduh: boolean) => Promise<string>

  // Kelola akun lewat server (fase 5). Semua melempar GalatApi kalau gagal; galat yang berarti daftar di layar basi
  // (akun sudah dihapus atau keadaannya berubah oleh admin lain) memuat ulang daftar akun lebih dulu.
  /** Membuat akun baru. Mengembalikan kata sandi sementara (hanya sekali ini). */
  tambahAkun: (isi: IsianAkunBaru) => Promise<string>
  /** Membuat kata sandi sementara baru. Sesi lama pemilik akun langsung berakhir. */
  resetSandi: (akunId: string) => Promise<string>
  /** Mengaktifkan atau menonaktifkan akun. Menonaktifkan wajib menyertakan alasan (dicatat di akun dan riwayat). */
  ubahAktifAkun: (akunId: string, aktif: boolean, alasan?: Pick<CatatanNonaktif, 'alasan' | 'keterangan'>) => Promise<void>
  /** Menghapus akun secara permanen. HANYA untuk akun yang sudah nonaktif (Hisyam 19 Nov 2026). */
  hapusAkun: (akunId: string) => Promise<void>
  /** Mengganti email penerima pengingat (kosong = email kantor). Bisa oleh pemilik akun atau admin. Dicatat di riwayat. */
  ubahEmailNotifikasi: (akunId: string, email: string) => Promise<void>
  /**
   * Mengubah nama dan jabatan akun yang sedang masuk (PATCH /api/auth/saya). Backend mencatatnya di riwayat.
   * Melempar GalatApi kalau gagal (pesan per kotak di `kolom`).
   */
  ubahProfil: (isi: IsianProfil) => Promise<void>
  /**
   * Mengganti kata sandi akun yang sedang masuk (POST /api/auth/ganti-sandi). Token baru langsung disimpan;
   * perangkat lain diminta masuk lagi. Melempar GalatApi kalau gagal (sandi saat ini salah: `kolom.sandiLama`).
   */
  gantiSandi: (sandiLama: string, sandiBaru: string) => Promise<void>

  /** Id notifikasi yang sudah dibaca. */
  notifikasiDibaca: ReadonlySet<string>
  tandaiDibaca: (ids: string[]) => void
}

export const KonteksData = createContext<NilaiData | null>(null)

export function useData(): NilaiData {
  const data = useContext(KonteksData)
  if (!data) throw new Error('useData harus dipakai di dalam <PenyediaData>.')
  return data
}

/** Akun yang sedang masuk. Dipakai di halaman yang hanya bisa dibuka setelah masuk. */
export function usePengguna(): Akun {
  const { pengguna } = useData()
  if (!pengguna) throw new Error('usePengguna dipakai di halaman yang belum dilindungi <RuteMasuk>.')
  return pengguna
}
