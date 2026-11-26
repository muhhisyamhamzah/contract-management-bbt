// Data, validasi, dan konversi form Tambah / Ubah kontrak (satu halaman).
// Dipisah dari tampilan supaya mudah diuji dan sama persis untuk form tambah dan ubah.

import type { KetentuanKontrak, Kontrak, Perpanjangan } from '../types/kontrak'
import { urutkanDokumen } from './daftarKontrak'

/** File yang dipilih di form. `berkas` adalah file aslinya, yang diunggah ke server. */
export type FileDipilih = { nama: string; ukuran: number; berkas?: File; url?: string }

/** Isi form selama diketik. Angka disimpan sebagai teks supaya mudah diketik. */
export type DataFormKontrak = {
  nama: string
  penyedia: string
  nomorPks: string
  /** Format YYYY-MM-DD */
  tanggalPks: string
  /** Format YYYY-MM-DD */
  tanggalMulai: string
  /** Format YYYY-MM-DD */
  tanggalBerakhir: string
  /** Nilai rupiah, hanya angka tanpa titik (misalnya "1200000000"). */
  nilai: string
  /** Empat kolom ketentuan kontrak, boleh kosong. */
  ketentuan: KetentuanKontrak
  /** Status adendum (dulu "Perpanjangan kontrak"). Bawaan "Belum diproses". */
  perpanjangan: Perpanjangan
  /** File PKS baru yang dipilih. Kosong kalau tidak memilih file baru. */
  filePks: FileDipilih | null
  /** Nama file PKS yang sudah tersimpan (form ubah). Kosong untuk kontrak baru. */
  namaPksLama: string
}

export const DATA_AWAL: DataFormKontrak = {
  nama: '',
  penyedia: '',
  nomorPks: '',
  tanggalPks: '',
  tanggalMulai: '',
  tanggalBerakhir: '',
  nilai: '',
  ketentuan: { pengakhiran: '', denda: '', jaminan: '', keterangan: '' },
  perpanjangan: 'belum',
  filePks: null,
  namaPksLama: '',
}

/** Kolom yang bisa salah. Urutannya sama dengan urutan di layar, untuk memindah fokus ke kolom pertama yang salah. */
export const URUTAN_KOLOM = [
  'nama',
  'penyedia',
  'nomorPks',
  'tanggalPks',
  'tanggalMulai',
  'tanggalBerakhir',
  'nilai',
  'filePks',
] as const

export type KolomForm = (typeof URUTAN_KOLOM)[number]

/** Pesan kesalahan per kolom. Kolom yang benar tidak punya pesan. */
export type GalatForm = Partial<Record<KolomForm, string>>

/** Membuang semua karakter selain angka, misalnya "1.200.000" menjadi "1200000". */
/**
 * Paling banyak 15 digit (sampai Rp 999 triliun). Angka JavaScript hanya akurat sampai sekitar 9 kuadriliun,
 * jadi salah ketik dengan terlalu banyak digit bisa tersimpan keliru tanpa peringatan (impeccable harden, 19 Nov 2026).
 */
export const MAKS_DIGIT_NILAI = 15

/** Isian rupiah: hanya angka, tanpa nol di depan, paling banyak MAKS_DIGIT_NILAI digit. */
export function hanyaAngka(teks: string): string {
  return teks.replace(/\D/g, '').replace(/^0+(?=\d)/, '').slice(0, MAKS_DIGIT_NILAI)
}

/** Menampilkan angka dengan titik ribuan, misalnya "1200000" menjadi "1.200.000". */
export function denganTitikRibuan(angka: string): string {
  return angka ? Number(angka).toLocaleString('id-ID') : ''
}

/** Normalisasi nomor PKS untuk membandingkan nomor ganda (abaikan spasi dan huruf besar/kecil). */
function kunciNomor(nomor: string): string {
  return nomor.replace(/\s+/g, '').toLowerCase()
}

/**
 * Memeriksa seluruh isian form.
 * `daftar` dipakai untuk menolak nomor PKS ganda; `idSendiri` dikecualikan saat mengubah kontrak.
 */
export function periksaForm(data: DataFormKontrak, daftar: Kontrak[], idSendiri?: string): GalatForm {
  const galat: GalatForm = {}

  if (!data.nama.trim()) galat.nama = 'Isi nama kontrak sesuai dokumen PKS.'
  if (!data.penyedia.trim()) galat.penyedia = 'Isi nama penyedia, misalnya nama perusahaan.'

  if (!data.nomorPks.trim()) {
    galat.nomorPks = 'Isi nomor PKS, misalnya 045/BBT/PKS/2026.'
  } else {
    const ganda = daftar.find((k) => k.id !== idSendiri && kunciNomor(k.nomorPks) === kunciNomor(data.nomorPks))
    if (ganda) galat.nomorPks = `Nomor PKS ini sudah dipakai kontrak "${ganda.nama}". Periksa lagi nomornya.`
  }

  if (!data.tanggalPks) galat.tanggalPks = 'Pilih tanggal PKS ditandatangani.'
  if (!data.tanggalMulai) galat.tanggalMulai = 'Pilih tanggal awal kontrak.'
  if (!data.tanggalBerakhir) {
    galat.tanggalBerakhir = 'Pilih tanggal akhir kontrak.'
  } else if (data.tanggalMulai && data.tanggalBerakhir <= data.tanggalMulai) {
    // Format YYYY-MM-DD bisa dibandingkan langsung sebagai teks.
    galat.tanggalBerakhir = 'Tanggal akhir harus setelah tanggal awal kontrak.'
  }

  if (!data.nilai || Number(data.nilai) <= 0) galat.nilai = 'Isi nilai kontrak dalam rupiah, lebih dari 0.'

  if (!data.filePks && !data.namaPksLama) galat.filePks = 'Unggah file PKS sebagai bukti kontrak.'

  return galat
}

/** Mengisi form dari kontrak yang sudah ada (form ubah). */
export function dariKontrak(kontrak: Kontrak): DataFormKontrak {
  // PKS yang berlaku = PKS utama paling baru (PKS lama tetap tersimpan sebagai riwayat).
  const pks = urutkanDokumen(kontrak.dokumen).findLast((d) => d.jenis === 'PKS utama')
  return {
    nama: kontrak.nama,
    penyedia: kontrak.penyedia,
    nomorPks: kontrak.nomorPks,
    tanggalPks: kontrak.tanggalPks,
    tanggalMulai: kontrak.tanggalMulai,
    tanggalBerakhir: kontrak.tanggalBerakhir,
    nilai: String(kontrak.nilai),
    ketentuan: { ...kontrak.ketentuan },
    perpanjangan: kontrak.perpanjangan,
    filePks: null,
    namaPksLama: pks?.nama ?? '',
  }
}


/** Kolom form yang dibandingkan saat menggabungkan ubahan dengan data terbaru (selain ketentuan dan file). */
const KOLOM_GABUNG = ['nama', 'penyedia', 'nomorPks', 'tanggalPks', 'tanggalMulai', 'tanggalBerakhir', 'nilai', 'perpanjangan'] as const

export type KolomGabung = (typeof KOLOM_GABUNG)[number] | 'ketentuan'

/**
 * Setelah kontrak diubah orang lain (409 DATA_SUDAH_BERUBAH): isian pengguna dipindah ke atas data terbaru.
 * Kolom yang TIDAK diubah pengguna (sama dengan `dasar`, data saat form dibuka) mengikuti `terbaru`; kolom yang
 * diubah pengguna dipertahankan. `bentrok` = kolom yang diubah keduanya dengan isi berbeda (ubahan pengguna menang,
 * tapi perlu diperiksa). File PKS baru yang sudah dipilih tetap ada.
 */
export function gabungUbahan(
  dasar: Kontrak,
  data: DataFormKontrak,
  terbaru: Kontrak,
): { data: DataFormKontrak; bentrok: KolomGabung[] } {
  const awal = dariKontrak(dasar)
  const baru = dariKontrak(terbaru)
  const hasil: DataFormKontrak = { ...baru, filePks: data.filePks, ketentuan: { ...baru.ketentuan } }
  const bentrok: KolomGabung[] = []
  for (const k of KOLOM_GABUNG) {
    if (data[k] === awal[k]) continue
    Object.assign(hasil, { [k]: data[k] })
    if (baru[k] !== awal[k] && baru[k] !== data[k]) bentrok.push(k)
  }
  let ketentuanBentrok = false
  for (const k of Object.keys(awal.ketentuan) as (keyof KetentuanKontrak)[]) {
    if (data.ketentuan[k] === awal.ketentuan[k]) continue
    hasil.ketentuan[k] = data.ketentuan[k]
    if (baru.ketentuan[k] !== awal.ketentuan[k] && baru.ketentuan[k] !== data.ketentuan[k]) ketentuanBentrok = true
  }
  if (ketentuanBentrok) bentrok.push('ketentuan')
  return { data: hasil, bentrok }
}
