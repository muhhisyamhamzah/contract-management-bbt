import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import './index.css'
import App from './App.tsx'
import PenyediaData from './components/PenyediaData.tsx'
import PenyediaToast from './components/Toast.tsx'

// Router data (bukan BrowserRouter) supaya useBlocker bisa dipakai: penjaga isian yang belum disimpan
// (src/lib/jagaPerubahan.ts). Daftar alamat tetap di App.tsx lewat <Routes>.
const router = createBrowserRouter([
  {
    path: '*',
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
