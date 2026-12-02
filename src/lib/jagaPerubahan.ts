// Penjaga isian yang belum disimpan (2 Des 2026). Dipakai form Tambah/Ubah kontrak dan Catat adendum.
// - Pindah halaman di dalam website (menu, tombol Kembali/Batal, tombol back browser): ditahan, lalu
//   DialogTinggalkanHalaman bertanya dulu. Butuh router data (createBrowserRouter di main.tsx).
// - Menutup tab atau memuat ulang: peringatan bawaan browser (beforeunload). Teksnya diatur browser.
// Pindah ke /masuk (sesi berakhir) tidak ditahan: isian memang tidak bisa disimpan tanpa masuk lagi.

import { useEffect, useRef } from 'react'
import { useBlocker, type Blocker } from 'react-router-dom'

export function useJagaPerubahan(adaPerubahan: boolean): { penahan: Blocker; izinkanPindah: () => void } {
  // Dinyalakan tepat sebelum pindah setelah simpan berhasil, supaya pindah ke Detail tidak ditanya.
  const izin = useRef(false)

  const penahan = useBlocker(
    ({ currentLocation, nextLocation }) =>
      adaPerubahan &&
      !izin.current &&
      currentLocation.pathname !== nextLocation.pathname &&
      nextLocation.pathname !== '/masuk',
  )

  useEffect(() => {
    if (!adaPerubahan) return
    const tahan = (e: BeforeUnloadEvent) => e.preventDefault()
    window.addEventListener('beforeunload', tahan)
    return () => window.removeEventListener('beforeunload', tahan)
  }, [adaPerubahan])

  return {
    penahan,
    izinkanPindah: () => {
      izin.current = true
    },
  }
}
