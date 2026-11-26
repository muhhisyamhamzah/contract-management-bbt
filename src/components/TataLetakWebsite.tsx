// Kerangka semua halaman setelah masuk: tautan "Lewati ke konten" untuk pengguna keyboard,
// isi halaman (navigasi pil + judul + konten), dan kaki halaman.
// Kepala halaman (dengan navigasi atas) digambar oleh tiap halaman lewat <KepalaHalaman>, karena judulnya berbeda.
// Halaman ini juga melindungi rute: yang belum masuk diarahkan ke /masuk.

import { Suspense, useEffect } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useData } from '../lib/data'
import Mozaik from './Mozaik'
import { KELAS_TOMBOL_KEDUA, KELAS_WADAH } from '../lib/tataLetak'

function TataLetakWebsite() {
  const { pengguna, sesiDimuat, kontrakDimuat, galatKontrak, muatUlangKontrak } = useData()
  const location = useLocation()

  // Pindah halaman: mulai dari atas, atau langsung ke bagian yang dituju (misalnya #ketentuan).
  useEffect(() => {
    if (location.hash) {
      document.getElementById(location.hash.slice(1))?.scrollIntoView({ block: 'start' })
    } else {
      window.scrollTo({ top: 0 })
    }
  }, [location.pathname, location.hash])

  // Token tersimpan masih diperiksa ke server: jangan dulu dialihkan ke Masuk.
  if (!sesiDimuat) {
    return (
      <p role="status" className={`${KELAS_WADAH} m-0 py-24 text-center text-teks-lembut`}>
        Memeriksa sesi…
      </p>
    )
  }

  if (!pengguna) {
    // Setelah masuk, pengguna dikembalikan ke halaman yang tadi ingin dibuka.
    return <Navigate to="/masuk" replace state={{ dari: location.pathname + location.search }} />
  }

  return (
    <div className="relative flex min-h-dvh flex-col bg-latar">
      {/* Latar mozaik kavling di semua halaman (60% atas layar, lalu memudar). */}
      <Mozaik />
      {/* Melompat ke judul halaman (h1), bukan ke <main>: judul dan tombol utama (misalnya Tandai selesai,
          Tambah akun) berada di kepala halaman, di atas <main>, jadi dulu ikut terlewati (impeccable harden,
          19 Nov 2026). Tanpa JavaScript, href="#konten" tetap jadi cadangan. */}
      <a
        href="#konten"
        onClick={(event) => {
          const judul = document.querySelector<HTMLElement>('h1')
          if (!judul) return
          event.preventDefault()
          judul.setAttribute('tabindex', '-1')
          judul.focus()
        }}
        className="sr-only z-50 rounded-full bg-white px-4 py-3 font-semibold text-aksi shadow-menu focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
      >
        Lewati ke konten
      </a>

      <div className="relative flex flex-1 flex-col">
        {/* Halaman dimuat saat dibuka (React.lazy di App.tsx). Selama memuat, tampil penanda singkat. */}
        <Suspense
          fallback={
            <p role="status" className={`${KELAS_WADAH} m-0 py-24 text-center text-teks-lembut`}>
              Memuat halaman…
            </p>
          }
        >
          {kontrakDimuat ? (
            <Outlet />
          ) : galatKontrak ? (
            // Daftar kontrak gagal dimuat (server mati atau lambat): jangan tampilkan "Kontrak tidak ditemukan".
            <div role="alert" className={`${KELAS_WADAH} flex flex-col items-center gap-4 py-24 text-center`}>
              <p className="m-0 max-w-[520px] font-semibold text-hapus-teks">{galatKontrak}</p>
              <button type="button" onClick={() => void muatUlangKontrak()} className={KELAS_TOMBOL_KEDUA}>
                Coba lagi
              </button>
            </div>
          ) : (
            <p role="status" className={`${KELAS_WADAH} m-0 py-24 text-center text-teks-lembut`}>
              Memuat data kontrak…
            </p>
          )}
        </Suspense>
      </div>

      <footer className={`${KELAS_WADAH} mt-auto pt-10`}>
        <div className="flex flex-wrap justify-between gap-2 border-t border-garis-lembut py-7 text-[12px] text-teks-lembut">
          <span>Contract Management, Badan Bank Tanah</span>
          <span>Versi 0.3. Masuk lewat server; data kontrak masih contoh.</span>
        </div>
      </footer>
    </div>
  )
}

export default TataLetakWebsite
