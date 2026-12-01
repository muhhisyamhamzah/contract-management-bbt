// Kartu "Notifikasi di perangkat ini" di Profil (fase 6): mengizinkan atau mematikan Web Push untuk browser ini.
// Beda dengan email pengingat (langsung aktif), notifikasi perangkat butuh izin browser, jadi diatur per perangkat.

import { useEffect, useState } from 'react'
import Ikon from './Ikon'
import KartuBagian from './KartuBagian'
import TombolProses from './TombolProses'
import { pesanGalat, sesiBerganti } from '../lib/api'
import { aktifkanPush, bacaKeadaanPush, matikanPush, type KeadaanPush } from '../lib/push'
import { KELAS_TOMBOL_KEDUA, KELAS_TOMBOL_UTAMA } from '../lib/tataLetak'
import { useToast } from '../lib/toast'

const PENJELASAN: Record<KeadaanPush, string> = {
  aktif: 'Aktif. Pengingat kontrak muncul di perangkat ini walau website tertutup.',
  mati: 'Belum aktif. Izinkan supaya pengingat kontrak muncul di perangkat ini walau website tertutup.',
  ditolak: 'Browser menolak notifikasi. Izinkan dari pengaturan situs di browser, lalu muat ulang halaman ini.',
  'tidak-didukung':
    'Browser ini belum mendukung notifikasi. Di iPhone (iOS 16.4 ke atas), buka lewat Safari, pilih Bagikan → Tambah ke Layar Utama, lalu buka dari ikon itu.',
  'server-belum': 'Notifikasi perangkat belum diaktifkan di server.',
}

function KartuNotifikasiPerangkat() {
  const tampilkanToast = useToast()
  // null = masih dibaca.
  const [keadaan, setKeadaan] = useState<KeadaanPush | null>(null)
  const [sibuk, setSibuk] = useState(false)

  useEffect(() => {
    let batal = false
    bacaKeadaanPush()
      .then((k) => {
        if (!batal) setKeadaan(k)
      })
      .catch((e: unknown) => {
        if (batal || sesiBerganti(e)) return
        setKeadaan('mati')
        tampilkanToast(pesanGalat(e))
      })
    return () => {
      batal = true
    }
  }, [tampilkanToast])

  async function aktifkan() {
    setSibuk(true)
    try {
      const k = await aktifkanPush()
      setKeadaan(k)
      if (k === 'aktif') tampilkanToast('Notifikasi diizinkan')
    } catch (e) {
      if (!sesiBerganti(e)) tampilkanToast(pesanGalat(e))
    } finally {
      setSibuk(false)
    }
  }

  async function matikan() {
    setSibuk(true)
    await matikanPush()
    setKeadaan('mati')
    setSibuk(false)
    tampilkanToast('Notifikasi dimatikan')
  }

  return (
    <KartuBagian judul="Notifikasi di perangkat ini">
      <p className="m-0 flex items-start gap-2 text-[14px] text-teks" role="status">
        <Ikon nama="pengingat" ukuran={18} className="mt-0.5 flex-none text-teks-lembut" />
        <span className="min-w-0">{keadaan === null ? 'Memeriksa izin notifikasi…' : PENJELASAN[keadaan]}</span>
      </p>
      {keadaan === 'mati' && (
        <TombolProses type="button" sibuk={sibuk} labelSibuk="Mengizinkan…" onClick={aktifkan} className={`${KELAS_TOMBOL_UTAMA} mt-4 w-full`}>
          Izinkan notifikasi
        </TombolProses>
      )}
      {keadaan === 'aktif' && (
        <TombolProses type="button" sibuk={sibuk} labelSibuk="Mematikan…" onClick={matikan} className={`${KELAS_TOMBOL_KEDUA} mt-4 w-full`}>
          Matikan
        </TombolProses>
      )}
    </KartuBagian>
  )
}

export default KartuNotifikasiPerangkat
