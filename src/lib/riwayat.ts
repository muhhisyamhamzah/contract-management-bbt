// Riwayat perubahan dari server (GET /api/riwayat), terbaru dulu, per halaman dengan kursor.
// Dimuat ulang setiap ada perubahan data (nomorPerubahan di useData) atau saringannya berubah.
// Pengguna biasa hanya menerima riwayat kontrak; riwayat akun hanya untuk admin (diatur server).
//
// Cara pakai:
//   const { daftar, dimuat, galat, adaLagi, muatLagi, muatUlang } = useRiwayat({ kontrakId: kontrak.id, batas: 100 })

import { useCallback, useEffect, useState } from 'react'
import type { CatatanRiwayat } from '../types/kontrak'
import { api, pesanGalat, sesiBerganti } from './api'
import { useData } from './data'
import { gabungRiwayat } from './kontrakApi'

type HalamanRiwayat = { data: CatatanRiwayat[]; berikutnya: string | null }

export type HasilRiwayat = {
  daftar: CatatanRiwayat[]
  dimuat: boolean
  galat: string
  adaLagi: boolean
  muatLagi: () => Promise<void>
  /** Memuat ulang halaman pertama, misalnya dari tombol "Coba lagi" setelah galat. */
  muatUlang: () => void
}

function alamat(kontrakId: string | undefined, batas: number, sebelum?: string): string {
  const q = new URLSearchParams({ batas: String(batas) })
  if (kontrakId) q.set('kontrakId', kontrakId)
  if (sebelum) q.set('sebelum', sebelum)
  return `/api/riwayat?${q}`
}

/** Riwayat yang tersimpan beserta saringan (kunci) yang menghasilkannya. */
export type KeadaanRiwayat = { kunci: string; daftar: CatatanRiwayat[]; berikutnya: string | null; galat: string }

/**
 * Yang boleh tampil untuk saringan sekarang. Riwayat milik saringan lain (misalnya kontrak sebelumnya saat
 * berpindah Detail) tidak pernah ditampilkan: dianggap belum dimuat.
 */
export function riwayatTerlihat(
  keadaan: KeadaanRiwayat | null,
  kunci: string,
): { daftar: CatatanRiwayat[]; dimuat: boolean; galat: string; adaLagi: boolean } {
  if (!keadaan || keadaan.kunci !== kunci) return { daftar: [], dimuat: false, galat: '', adaLagi: false }
  return {
    daftar: keadaan.daftar,
    dimuat: !keadaan.galat || keadaan.daftar.length > 0,
    galat: keadaan.galat,
    adaLagi: keadaan.berikutnya !== null,
  }
}

export function useRiwayat({ kontrakId, batas = 20 }: { kontrakId?: string; batas?: number }): HasilRiwayat {
  const { nomorPerubahan } = useData()
  const kunci = `${kontrakId ?? ''}|${batas}`
  const [keadaan, setKeadaan] = useState<KeadaanRiwayat | null>(null)
  const [cobaKe, setCobaKe] = useState(0)

  useEffect(() => {
    // Jawaban dari permintaan yang sudah basi (saringan berganti, komponen dilepas) diabaikan.
    let batal = false
    api<HalamanRiwayat>(alamat(kontrakId, batas))
      .then((h) => {
        if (!batal) setKeadaan({ kunci, daftar: h.data, berikutnya: h.berikutnya, galat: '' })
      })
      .catch((e: unknown) => {
        if (!batal && !sesiBerganti(e))
          setKeadaan((lama) =>
            lama?.kunci === kunci ? { ...lama, galat: pesanGalat(e) } : { kunci, daftar: [], berikutnya: null, galat: pesanGalat(e) },
          )
      })
    return () => {
      batal = true
    }
  }, [kontrakId, batas, kunci, nomorPerubahan, cobaKe])

  const muatLagi = useCallback(async () => {
    if (keadaan?.kunci !== kunci || !keadaan.berikutnya) return
    try {
      const h = await api<HalamanRiwayat>(alamat(kontrakId, batas, keadaan.berikutnya))
      // Saringan bisa sudah berganti selagi menunggu: halaman ini hanya digabung ke riwayat yang sama.
      setKeadaan((lama) =>
        lama?.kunci === kunci ? { ...lama, daftar: gabungRiwayat(lama.daftar, h.data), berikutnya: h.berikutnya } : lama,
      )
    } catch (e) {
      if (!sesiBerganti(e)) setKeadaan((lama) => (lama?.kunci === kunci ? { ...lama, galat: pesanGalat(e) } : lama))
    }
  }, [kontrakId, batas, kunci, keadaan])

  const muatUlang = useCallback(() => {
    // Belum ada riwayat yang tampil: kembali ke "Memuat…" selagi mencoba. Sudah ada: daftar tetap, galat dihapus.
    setKeadaan((lama) => (lama?.kunci === kunci && lama.daftar.length > 0 ? { ...lama, galat: '' } : null))
    setCobaKe((n) => n + 1)
  }, [kunci])

  return { ...riwayatTerlihat(keadaan, kunci), muatLagi, muatUlang }
}
