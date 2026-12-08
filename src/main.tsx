import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import './index.css'
import App from './App.tsx'
import HalamanGalat from './components/HalamanGalat.tsx'
import PenyediaData from './components/PenyediaData.tsx'
import PenyediaToast from './components/Toast.tsx'
import { bolehMuatUlang } from './lib/versiBaru.ts'

// File halaman versi lama sudah diganti deploy (tab dibuka sebelum update): muat ulang sekali ke versi baru.
// preventDefault mencegah Vite melempar galat ke halaman. Lihat src/lib/versiBaru.ts.
window.addEventListener('vite:preloadError', (event) => {
  if (bolehMuatUlang(window.sessionStorage, Date.now())) {
    event.preventDefault()
    window.location.reload()
  }
})

// Router data (bukan BrowserRouter) supaya useBlocker bisa dipakai: penjaga isian yang belum disimpan
// (src/lib/jagaPerubahan.ts). Daftar alamat tetap di App.tsx lewat <Routes>.
const router = createBrowserRouter([
  {
    path: '*',
    errorElement: <HalamanGalat />,
    element: (
      <PenyediaData>
        <PenyediaToast>
          <App />
        </PenyediaToast>
      </PenyediaData>
    ),
  },
])

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <RouterProvider router={router} />
  </StrictMode>,
)
