// Kotak pilihan (select) dengan panah sendiri (impeccable polish, 1 Des 2026). Panah bawaan browser kecil, menempel di
// tepi kanan, dan bentuknya beda di tiap browser. Di sini panah bawaan dimatikan (appearance-none) dan diganti ikon
// "bawah" dari Ikon.tsx dengan jarak lega dari tepi. Daftar pilihan yang terbuka tetap bawaan browser, jadi keyboard,
// pembaca layar, dan pemilih di HP tetap bekerja seperti biasa.
//
// Pakai seperti <select>: semua atribut diteruskan. `className` untuk tinggi dan teks kotak (misalnya "h-12");
// `lebarIsi` untuk kotak yang lebarnya mengikuti isi (misalnya "Tampilkan 10 per halaman"), bukan selebar form.

import type { SelectHTMLAttributes } from 'react'
import Ikon from './Ikon'
import { KELAS_ISIAN } from '../lib/tataLetak'

type Props = SelectHTMLAttributes<HTMLSelectElement> & {
  lebarIsi?: boolean
}

function KotakPilihan({ className = '', lebarIsi = false, children, ...lain }: Props) {
  const kelasIsian = lebarIsi ? KELAS_ISIAN.replace('w-full ', '') : KELAS_ISIAN
  return (
    <span className={`relative ${lebarIsi ? 'inline-flex' : 'flex w-full min-w-0'}`}>
      <select {...lain} className={`${kelasIsian} cursor-pointer appearance-none pr-11 ${className}`}>
        {children}
      </select>
      <Ikon
        nama="bawah"
        ukuran={18}
        tebal={2.5}
        className="pointer-events-none absolute top-1/2 right-3.5 -translate-y-1/2 text-teks-lembut"
      />
    </span>
  )
}

export default KotakPilihan
