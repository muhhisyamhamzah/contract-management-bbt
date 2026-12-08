// Rekap jumlah kontrak per status di Beranda, berupa pil yang bisa diklik (arah "Kavling", DESIGN.md).
// Setiap pil membuka daftar Kontrak yang sudah difilter, misalnya /kontrak?status=lewat.
// (24 Nov 2026) Setiap pil juga menampilkan total nilai kontraknya, misalnya "3 Segera habis | Rp 4,2 M" (dipisah garis tipis, bukan titik tengah).
// HP (di bawah 640px, 8 Des 2026): bukan pil yang turun satu per satu dengan lebar berbeda, tetapi Total kontrak satu baris
// penuh dan empat status dalam kotak 2×2 yang sama lebar. Nilai rupiah status turun ke baris kedua supaya muat.

import { Link } from 'react-router-dom'
import { formatRupiahSingkat } from '../lib/format'
import { TAMPILAN_STATUS } from '../lib/status'
import type { StatusKontrak } from '../types/kontrak'

/** Urutan pil: yang paling mendesak dulu. */
const URUTAN: StatusKontrak[] = ['lewat', 'segera', 'berjalan', 'selesai']

type Props = {
  jumlah: Record<StatusKontrak, number>
  /** Jumlah semua kontrak (Hisyam 19 Nov 2026), tampil paling depan dan membuka daftar tanpa filter. */
  total: number
  /** Total nilai kontrak per status. */
  nilai: Record<StatusKontrak, number>
}

function RingkasanStatus({ jumlah, total, nilai }: Props) {
  const nilaiTotal = Object.values(nilai).reduce((a, b) => a + b, 0)
  return (
    <ul aria-label="Jumlah kontrak per status" className="m-0 grid list-none grid-cols-2 gap-2 p-0 sm:flex sm:flex-wrap sm:justify-center">
      <li className="col-span-2">
        <Link
          to="/kontrak"
          className="flex min-h-11 items-center justify-center gap-2 rounded-full border border-galaxy-900 bg-white px-4 text-[14px] font-semibold text-judul no-underline transition-[background-color] duration-150 hover:bg-lembut hover:text-judul motion-reduce:transition-none"
        >
          <span className="text-[16px] font-bold">{total}</span>
          Total kontrak
          <NilaiPil nilai={nilaiTotal} />
        </Link>
      </li>
      {URUTAN.map((status) => (
        <li key={status}>
          <Link
            to={`/kontrak?status=${status}`}
            className="flex h-full min-h-11 flex-wrap content-center items-center gap-x-1.5 gap-y-0.5 rounded-2xl border border-garis bg-white px-3 py-2.5 text-left text-[14px] sm:flex-nowrap sm:gap-x-2 sm:rounded-full sm:px-4 sm:py-0 text-teks no-underline transition-[border-color] duration-150 hover:border-garis-input hover:text-teks motion-reduce:transition-none"
          >
            <span aria-hidden="true" className={`size-2.5 rounded-[3px] ${TAMPILAN_STATUS[status].kelasKotak}`} />
            <span className="text-[16px] font-bold text-judul">{jumlah[status]}</span>
            {TAMPILAN_STATUS[status].label}
            {jumlah[status] > 0 && <NilaiPil nilai={nilai[status]} turunDiHp />}
          </Link>
        </li>
      ))}
    </ul>
  )
}

/** Total nilai di ujung pil, lebih lembut dari jumlahnya. */
function NilaiPil({ nilai, turunDiHp = false }: { nilai: number; turunDiHp?: boolean }) {
  // turunDiHp: di HP pindah ke baris kedua kotak (tanpa garis pemisah), sejajar dengan teks di atasnya.
  const kelasHp = turunDiHp ? 'basis-full pl-4 sm:basis-auto sm:border-l sm:pl-2' : 'border-l pl-2'
  return (
    <span className={`border-garis text-[13px] font-normal text-teks-lembut ${kelasHp}`}>
      <span className="sr-only">, senilai </span>
      {formatRupiahSingkat(nilai)}
    </span>
  )
}

export default RingkasanStatus
