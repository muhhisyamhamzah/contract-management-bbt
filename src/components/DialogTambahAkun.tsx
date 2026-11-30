// Dialog form untuk admin membuat akun baru: nama, email kantor, email pengingat (Gmail pribadi), jabatan, dan peran.
// Email yang sudah terdaftar ditolak. Setelah dibuat, kata sandi sementara ditampilkan.
// Disimpan lewat POST /api/akun (fase 5). Pesan dari server (misalnya email ganda karena admin lain baru saja membuat
// akun yang sama) tampil di bawah kotak isiannya; dialog tetap terbuka.

import { useState } from 'react'
import { pesanGalat, pesanKolom, sesiBerganti } from '../lib/api'
import { useData, type IsianAkunBaru } from '../lib/data'
import { KELAS_ISIAN } from '../lib/tataLetak'
import type { Peran } from '../types/kontrak'
import DialogKonfirmasi from './DialogKonfirmasi'
import { cekEmailNotifikasi } from '../lib/akun'
import IsianForm from './IsianForm'

type Props = {
  terbuka: boolean
  onBatal: () => void
  /** Dipanggil dengan isian yang sudah sah. Melempar galat dari server kalau gagal (dialog tetap terbuka). */
  onSimpan: (isi: IsianAkunBaru) => Promise<void>
}

/** Urutan kolom di layar: fokus pindah ke kolom salah yang paling atas. */
const URUTAN_KOLOM = [
  ['nama', 'akun-nama'],
  ['email', 'akun-email'],
  ['emailNotifikasi', 'akun-email-pengingat'],
  ['jabatan', 'akun-jabatan'],
] as const

/** Memeriksa isian di browser. Mengembalikan pesan per kolom; kosong berarti sah. */
function periksa(isi: IsianAkunBaru, akun: { email: string }[]): Partial<Record<keyof IsianAkunBaru, string>> {
  const galat: Partial<Record<keyof IsianAkunBaru, string>> = {}
  const email = isi.email.trim()
  if (!isi.nama.trim()) galat.nama = 'Isi nama lengkap pemilik akun.'
  if (!email) galat.email = 'Isi email kantor, misalnya nama@banktanah.id.'
  else if (!/^\S+@\S+\.\S+$/.test(email)) galat.email = 'Format email belum benar, misalnya nama@banktanah.id.'
  else if (akun.some((a) => a.email.toLowerCase() === email.toLowerCase()))
    galat.email = 'Email ini sudah punya akun. Pakai Reset sandi kalau pemiliknya lupa kata sandi.'
  if (!isi.jabatan.trim()) galat.jabatan = 'Isi jabatan, misalnya Tim Pengadaan.'
  const galatEmailPengingat = cekEmailNotifikasi(isi.emailNotifikasi ?? '', email)
  if (galatEmailPengingat) galat.emailNotifikasi = galatEmailPengingat
  return galat
}

/** Memindah fokus ke kolom salah pertama, setelah pesan galatnya tergambar (supaya ikut dibacakan). */
function fokusKolomSalah(salah: (kolom: keyof IsianAkunBaru) => boolean) {
  const target = URUTAN_KOLOM.find(([kolom]) => salah(kolom))
  if (target) requestAnimationFrame(() => document.getElementById(target[1])?.focus())
}

const ISIAN_AWAL: IsianAkunBaru = { nama: '', email: '', jabatan: 'Tim Pengadaan', peran: 'pengguna', emailNotifikasi: '' }

function DialogTambahAkun({ terbuka, onBatal, onSimpan }: Props) {
  const { akun } = useData()
  const [isi, setIsi] = useState<IsianAkunBaru>(ISIAN_AWAL)
  const [sudahDicoba, setSudahDicoba] = useState(false)
  const [memproses, setMemproses] = useState(false)
  // Galat terakhir dari server: pesan per kolom, atau satu pesan umum.
  const [galatServer, setGalatServer] = useState<unknown>(null)

  const galat: Partial<Record<keyof IsianAkunBaru, string>> = sudahDicoba ? periksa(isi, akun) : {}
  // Pesan server untuk kolom yang tidak ditolak di browser (misalnya email ganda akibat admin lain).
  for (const kolom of ['nama', 'email', 'jabatan', 'emailNotifikasi'] as const) {
    const pesan = pesanKolom(galatServer, kolom)
    if (pesan && !galat[kolom]) galat[kolom] = pesan
  }
  const adaPesanKolom = ['nama', 'email', 'jabatan', 'emailNotifikasi'].some((k) => pesanKolom(galatServer, k))
  const pesanUmum = galatServer && !adaPesanKolom ? pesanGalat(galatServer) : ''

  /** Mengubah isian. Pesan dari server untuk isian sebelumnya dibuang, karena isinya sudah berubah. */
  function ubah(perubahan: Partial<IsianAkunBaru>) {
    setIsi((lama) => ({ ...lama, ...perubahan }))
    setGalatServer(null)
  }

  function tutup() {
    if (memproses) return
    setIsi(ISIAN_AWAL)
    setSudahDicoba(false)
    setGalatServer(null)
    onBatal()
  }

  async function simpan() {
    if (memproses) return
    setSudahDicoba(true)
    const galatBrowser = periksa(isi, akun)
    if (Object.keys(galatBrowser).length > 0) {
      fokusKolomSalah((kolom) => Boolean(galatBrowser[kolom]))
      return
    }
    const nama = isi.nama.trim()
    const email = isi.email.trim()
    setGalatServer(null)
    setMemproses(true)
    try {
      await onSimpan({ ...isi, nama, email, jabatan: isi.jabatan.trim() })
      setIsi(ISIAN_AWAL)
      setSudahDicoba(false)
    } catch (e) {
      if (!sesiBerganti(e)) {
        setGalatServer(e)
        fokusKolomSalah((kolom) => Boolean(pesanKolom(e, kolom)))
      }
    } finally {
      setMemproses(false)
    }
  }

  return (
    <DialogKonfirmasi
      terbuka={terbuka}
      judul="Tambah akun"
      pesan="Kata sandi sementara dibuat otomatis setelah akun disimpan."
      labelKonfirmasi="Buat akun"
      memproses={memproses}
      onKonfirmasi={() => void simpan()}
      onBatal={tutup}
    >
      <div className="flex flex-col gap-4">
        {pesanUmum && (
          <p role="alert" className="m-0 rounded-xl bg-hapus-latar px-3.5 py-3 text-[13px] font-semibold text-hapus-teks">
            {pesanUmum}
          </p>
        )}
        <IsianForm id="akun-nama" label="Nama lengkap" wajib galat={galat.nama}>
          {(props) => (
            <input {...props} type="text" autoComplete="off" value={isi.nama} onChange={(e) => ubah({ nama: e.target.value })} className={`${KELAS_ISIAN} h-11`} />
          )}
        </IsianForm>
        <IsianForm id="akun-email" label="Email kantor" wajib galat={galat.email}>
          {(props) => (
            <input
              {...props}
              autoComplete="off"
              type="email"
              spellCheck={false}
              value={isi.email}
              onChange={(e) => ubah({ email: e.target.value })}
              className={`${KELAS_ISIAN} h-11`}
            />
          )}
        </IsianForm>
        <IsianForm
          id="akun-email-pengingat"
          label="Email pengingat (Gmail pribadi)"
          petunjuk="Pengingat kontrak dikirim otomatis ke email ini, tanpa perlu izin. Kosongkan kalau cukup ke email kantor."
          galat={galat.emailNotifikasi}
        >
          {(props) => (
            <input
              {...props}
              autoComplete="off"
              type="email"
              spellCheck={false}
              value={isi.emailNotifikasi ?? ''}
              onChange={(e) => ubah({ emailNotifikasi: e.target.value })}
              className={`${KELAS_ISIAN} h-11`}
            />
          )}
        </IsianForm>
        <div className="grid gap-4 sm:grid-cols-2">
          <IsianForm id="akun-jabatan" label="Jabatan" wajib galat={galat.jabatan}>
            {(props) => (
              <input
                {...props}
                autoComplete="off"
                type="text"
                value={isi.jabatan}
                onChange={(e) => ubah({ jabatan: e.target.value })}
                className={`${KELAS_ISIAN} h-11`}
              />
            )}
          </IsianForm>
          <IsianForm id="akun-peran" label="Peran" wajib>
            {(props) => (
              <select
                {...props}
                value={isi.peran}
                onChange={(e) => ubah({ peran: e.target.value as Peran })}
                className={`${KELAS_ISIAN} h-11`}
              >
                <option value="pengguna">Pengguna</option>
                <option value="admin">Admin</option>
              </select>
            )}
          </IsianForm>
        </div>
      </div>
    </DialogKonfirmasi>
  )
}

export default DialogTambahAkun
