// Riwayat perubahan dari server (GET /api/riwayat), terbaru dulu, per halaman dengan kursor.
// Dimuat ulang setiap ada perubahan data (nomorPerubahan di useData) atau saringannya berubah.
// Pengguna biasa hanya menerima riwayat kontrak; riwayat akun hanya untuk admin (diatur server).
//
// Cara pakai:
//   const { daftar, dimuat, galat, adaLagi, muatLagi } = useRiwayat({ kontrakId: kontrak.id, batas: 100 })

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
}

function alamat(kontrakId: string | undefined, batas: number, sebelum?: string): string {
  const q = new URLSearchParams({ batas: String(batas) })
  if (kontrakId) q.set('kontrakId', kontrakId)
  if (sebelum) q.set('sebelum', sebelum)
  return `/api/riwayat?${q}`
}

export function useRiwayat({ kontrakId, batas = 20 }: { kontrakId?: string; batas?: number }): HasilRiwayat {
  const { nomorPerubahan } = useData()
  const [daftar, setDaftar] = useState<CatatanRiwayat[]>([])
  const [berikutnya, setBerikutnya] = useState<string | null>(null)
  const [dimuat, setDimuat] = useState(false)
  const [galat, setGalat] = useState('')

  useEffect(() => {
    // Jawaban dari permintaan yang sudah basi (saringan berganti, komponen dilepas) diabaikan.
    let batal = false
    api<HalamanRiwayat>(alamat(kontrakId, batas))
      .then((h) => {
        if (batal) return
        setDaftar(h.data)
        setBerikutnya(h.berikutnya)
        setGalat('')
        setDimuat(true)
      })
      .catch((e: unknown) => {
        if (!batal && !sesiBerganti(e)) setGalat(pesanGalat(e))
      })
    return () => {
      batal = true
    }
  }, [kontrakId, batas, nomorPerubahan])

  const muatLagi = useCallback(async () => {
    if (!berikutnya) return
    try {
      const h = await api<HalamanRiwayat>(alamat(kontrakId, batas, berikutnya))
      setDaftar((lama) => gabungRiwayat(lama, h.data))
      setBerikutnya(h.berikutnya)
    } catch (e) {
      if (!sesiBerganti(e)) setGalat(pesanGalat(e))
    }
  }, [kontrakId, batas, berikutnya])

  return { daftar, dimuat, galat, adaLagi: berikutnya !== null, muatLagi }
}
