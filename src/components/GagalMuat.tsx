// Pesan saat data gagal dimuat dari server, dengan tombol "Coba lagi" supaya pengguna tidak perlu memuat ulang
// seluruh halaman (temuan audit 26 Nov 2026). Gaya sama dengan galat daftar kontrak di TataLetakWebsite.

import { KELAS_TOMBOL_KEDUA } from '../lib/tataLetak'

type Props = {
  /** Kalimat pembuka, misalnya "Riwayat belum bisa dimuat." */
  judul: string
  /** Pesan galat dari server atau jaringan. */
  pesan: string
  onCobaLagi: () => void
  kelas?: string
}

function GagalMuat({ judul, pesan, onCobaLagi, kelas = '' }: Props) {
  return (
    <div role="alert" className={`flex flex-col items-center gap-3 py-4 text-center ${kelas}`}>
      <p className="m-0 max-w-[52ch] font-semibold text-hapus-teks">
        {judul} {pesan}
      </p>
      <button type="button" onClick={onCobaLagi} className={KELAS_TOMBOL_KEDUA}>
        Coba lagi
      </button>
    </div>
  )
}

export default GagalMuat
