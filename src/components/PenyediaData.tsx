// Penyedia data: kontrak, akun, sesi masuk, dan notifikasi yang sudah dibaca. Riwayat dimuat per halaman (useRiwayat).
// Dipasang sekali di main.tsx. Halaman membaca dan mengubah data lewat useData() (src/lib/data.ts).
//
// Masuk, sesi, profil, dan ganti kata sandi lewat backend (src/lib/api.ts). Token disimpan di sessionStorage,
// jadi memuat ulang halaman memulihkan sesi lewat GET /api/auth/saya; menutup tab berarti keluar.
// Kontrak, dokumen, dan riwayat juga dari backend (fase 3B, 26 Nov 2026): daftar kontrak dimuat setelah masuk,
// dan setiap perubahan mengganti kontrak itu dengan jawaban server (yang membawa revisi baru).
// Daftar akun (Admin) dan notifikasi dibaca masih data contoh di memori sampai fase 5 dan 6.

import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { akunContoh } from '../data/akunContoh'
import {
  ambilToken,
  api,
  BATAS_TUNGGU_UNGGAH_MS,
  GalatApi,
  hapusToken,
  pesanGalat,
  saatSesiHabis,
  sesiBerganti,
  simpanToken,
} from '../lib/api'
import {
  KonteksData,
  type HasilMasuk,
  type IsianAkunBaru,
  type IsianProfil,
  type NilaiData,
} from '../lib/data'
import {
  formDataAdendum,
  formDataDokumen,
  formDataKontrak,
  gantiDiDaftar,
  perluMuatUlang,
  unggahLaluSegarkan,
  type IsianAdendumApi,
  type IsianKontrakApi,
  type UbahanKontrak,
} from '../lib/kontrakApi'
import { hasilMasukDariGalat } from '../lib/sesi'
import type { Akun, CatatanNonaktif, Dokumen, JenisDokumen, Kontrak } from '../types/kontrak'

const PESAN_SESI_BERAKHIR = 'Sesi Anda sudah berakhir. Masuk lagi untuk melanjutkan.'

/** Kata sandi sementara 10 karakter, tanpa huruf yang mirip (0/O, 1/l). */
function buatSandiSementara(): string {
  const huruf = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789'
  const acak = new Uint32Array(10)
  crypto.getRandomValues(acak)
  return Array.from(acak, (n) => huruf[n % huruf.length]).join('')
}

type Props = {
  children: ReactNode
}

function PenyediaData({ children }: Props) {
  const [kontrak, setKontrak] = useState<Kontrak[]>([])
  const [kontrakDimuat, setKontrakDimuat] = useState(false)
  const [galatKontrak, setGalatKontrak] = useState('')
  // Naik setiap perubahan berhasil, supaya riwayat (useRiwayat) dimuat ulang.
  const [nomorPerubahan, setNomorPerubahan] = useState(0)
  const [akun, setAkun] = useState<Akun[]>(akunContoh)

  /** Daftar kontrak milik sesi lama dibuang (keluar atau sesi habis). */
  function kosongkanKontrak() {
    setKontrak([])
    setKontrakDimuat(false)
    setGalatKontrak('')
  }
  const [pengguna, setPengguna] = useState<Akun | null>(null)
  // Belum ada token: tidak ada sesi yang perlu diperiksa.
  const [sesiDimuat, setSesiDimuat] = useState(() => ambilToken() === null)
  const [pesanSesi, setPesanSesi] = useState('')
  const [notifikasiDibaca, setNotifikasiDibaca] = useState<ReadonlySet<string>>(new Set())

  // Memulihkan sesi dari token tersimpan (memuat ulang halaman).
  useEffect(() => {
    if (ambilToken() === null) return
    // StrictMode memasang efek dua kali; hasil dari pemasangan yang sudah dibersihkan diabaikan.
    let batal = false
    api<Akun>('/api/auth/saya')
      .then((akunSaya) => {
        if (!batal) setPengguna(akunSaya)
      })
      .catch((e: unknown) => {
        // 401 sudah ditangani pendengar sesi habis di bawah; SESI_BERGANTI berarti sudah ada sesi lain.
        const diam = e instanceof GalatApi && (e.status === 401 || e.kode === 'SESI_BERGANTI')
        if (!batal && !diam) setPesanSesi(pesanGalat(e))
      })
      .finally(() => {
        if (!batal) setSesiDimuat(true)
      })
    return () => {
      batal = true
    }
  }, [])

  // Token ditolak server (kedaluwarsa, sandi diganti di perangkat lain, akun dinonaktifkan): kembali ke Masuk.
  useEffect(
    () =>
      saatSesiHabis(() => {
        setPengguna(null)
        setPesanSesi(PESAN_SESI_BERAKHIR)
        kosongkanKontrak()
      }),
    [],
  )

  const namaPengguna = pengguna?.nama ?? '[Tidak diketahui]'
  const penggunaId = pengguna?.id ?? null

  const muatUlangKontrak = useCallback(async () => {
    setGalatKontrak('')
    try {
      const daftar = await api<Kontrak[]>('/api/kontrak')
      setKontrak(daftar)
      setKontrakDimuat(true)
    } catch (e) {
      if (!sesiBerganti(e)) setGalatKontrak(pesanGalat(e))
    }
  }, [])

  // Daftar kontrak dimuat setelah masuk. Dikosongkan saat keluar atau sesi habis (kosongkanKontrak).
  useEffect(() => {
    if (penggunaId === null) return
    let batal = false
    api<Kontrak[]>('/api/kontrak')
      .then((daftar) => {
        if (batal) return
        setKontrak(daftar)
        setKontrakDimuat(true)
      })
      .catch((e: unknown) => {
        if (!batal && !sesiBerganti(e)) setGalatKontrak(pesanGalat(e))
      })
    return () => {
      batal = true
    }
  }, [penggunaId])

  /** Menyimpan jawaban server untuk satu kontrak dan menandai ada perubahan (riwayat dimuat ulang). */
  const terima = useCallback((baru: Kontrak) => {
    setKontrak((lama) => gantiDiDaftar(lama, baru))
    setNomorPerubahan((n) => n + 1)
    return baru
  }, [])

  /** Data di layar basi (diubah, dihapus, atau sudah/belum selesai oleh orang lain): muat ulang daftar, lalu lempar. */
  const tanganiGalat = useCallback(
    async (e: unknown): Promise<never> => {
      if (perluMuatUlang(e)) await muatUlangKontrak()
      throw e
    },
    [muatUlangKontrak],
  )

  const masuk = useCallback(async (email: string, sandi: string): Promise<HasilMasuk> => {
    // Token lama dibuang dulu, supaya salah sandi tidak dianggap "sesi berakhir".
    hapusToken()
    try {
      const hasil = await api<{ token: string; akun: Akun }>('/api/auth/masuk', 'POST', { email: email.trim(), sandi })
      simpanToken(hasil.token)
      setPengguna(hasil.akun)
      setPesanSesi('')
      return { berhasil: true }
    } catch (e) {
      return hasilMasukDariGalat(e)
    }
  }, [])

  const keluar = useCallback(() => {
    hapusToken()
    setPengguna(null)
    setPesanSesi('')
    kosongkanKontrak()
  }, [])

  const tambahKontrak = useCallback(
    (isi: IsianKontrakApi, filePks: File, kunci: string) =>
      api<Kontrak>('/api/kontrak', 'POST', formDataKontrak(isi, filePks), { kunci, batasMs: BATAS_TUNGGU_UNGGAH_MS }).then(
        terima,
      ),
    [terima],
  )

  const ubahKontrak = useCallback(
    (id: string, ubahan: UbahanKontrak) =>
      api<Kontrak>(`/api/kontrak/${id}`, 'PATCH', ubahan).then(terima, tanganiGalat),
    [terima, tanganiGalat],
  )

  const gantiPks = useCallback(
    (id: string, ubahan: UbahanKontrak, filePks: File) =>
      api<Kontrak>(`/api/kontrak/${id}/pks`, 'POST', formDataKontrak(ubahan, filePks), {
        batasMs: BATAS_TUNGGU_UNGGAH_MS,
      }).then(terima, tanganiGalat),
    [terima, tanganiGalat],
  )

  const hapusKontrak = useCallback(async (id: string) => {
    await api<void>(`/api/kontrak/${id}`, 'DELETE')
    setKontrak((lama) => lama.filter((k) => k.id !== id))
    setNomorPerubahan((n) => n + 1)
  }, [])

  const tandaiSelesai = useCallback(
    (id: string, keterangan: string) =>
      api<Kontrak>(`/api/kontrak/${id}/selesai`, 'POST', { keterangan }).then(terima, tanganiGalat),
    [terima, tanganiGalat],
  )

  const bukaKembaliKontrak = useCallback(
    (id: string) => api<Kontrak>(`/api/kontrak/${id}/buka-kembali`, 'POST').then(terima, tanganiGalat),
    [terima, tanganiGalat],
  )

  const tambahDokumen = useCallback(
    async (kontrakId: string, file: File, jenis: JenisDokumen, kunci: string) => {
      try {
        // Revisi kontrak ikut naik dan dokumen bisa memberi versi baru: ambil kontrak terbaru. Kalau hanya
        // penyegaran itu yang gagal, unggahan tetap berhasil (daftar dimuat ulang nanti), supaya tidak diunggah dua kali.
        return await unggahLaluSegarkan(
          () =>
            api<Dokumen>(`/api/kontrak/${kontrakId}/dokumen`, 'POST', formDataDokumen(file, jenis), {
              kunci,
              batasMs: BATAS_TUNGGU_UNGGAH_MS,
            }),
          async () => terima(await api<Kontrak>(`/api/kontrak/${kontrakId}`)),
          () => {
            setNomorPerubahan((n) => n + 1)
            void muatUlangKontrak()
          },
        )
      } catch (e) {
        return tanganiGalat(e)
      }
    },
    [terima, tanganiGalat, muatUlangKontrak],
  )

  const catatAdendum = useCallback(
    (kontrakId: string, isi: IsianAdendumApi, file: File, kunci: string) =>
      api<Kontrak>(`/api/kontrak/${kontrakId}/adendum`, 'POST', formDataAdendum(isi, file), {
        kunci,
        batasMs: BATAS_TUNGGU_UNGGAH_MS,
      }).then(terima, tanganiGalat),
    [terima, tanganiGalat],
  )

  const tautanDokumen = useCallback(async (dokumenId: string, unduh: boolean) => {
    const t = await api<{ url: string; berlakuSampai: string }>(`/api/dokumen/${dokumenId}/tautan?unduh=${unduh}`)
    return t.url
  }, [])

  const tambahAkun = useCallback(
    (isi: IsianAkunBaru) => {
      const sandi = buatSandiSementara()
      setAkun((lama) => [...lama, { ...isi, emailNotifikasi: isi.emailNotifikasi?.trim() || undefined, id: `a-${Date.now()}`, aktif: true, sandi }])
      return sandi
    },
    [],
  )

  const resetSandi = useCallback(
    (akunId: string) => {
      const sandi = buatSandiSementara()
      setAkun((lama) => lama.map((a) => (a.id === akunId ? { ...a, sandi } : a)))
      return sandi
    },
    [],
  )

  const ubahAktifAkun = useCallback(
    (akunId: string, aktif: boolean, alasan?: Pick<CatatanNonaktif, 'alasan' | 'keterangan'>) => {
      const nonaktif: CatatanNonaktif | undefined =
        !aktif && alasan ? { ...alasan, waktu: new Date().toISOString(), oleh: namaPengguna } : undefined
      setAkun((lama) => lama.map((a) => (a.id === akunId ? { ...a, aktif, nonaktif } : a)))
    },
    [namaPengguna],
  )

  const hapusAkun = useCallback(
    (akunId: string) => {
      const target = akun.find((a) => a.id === akunId)
      // Akun aktif tidak boleh dihapus langsung: harus dinonaktifkan dulu (dengan alasan).
      if (!target || target.aktif) return
      setAkun((lama) => lama.filter((a) => a.id !== akunId))
    },
    [akun],
  )

  const ubahEmailNotifikasi = useCallback(
    (akunId: string, email: string) => {
      const baru = email.trim() || undefined
      setAkun((lama) => lama.map((a) => (a.id === akunId ? { ...a, emailNotifikasi: baru } : a)))
      // Email pengingat milik sendiri (halaman Profil). Belum ada endpoint-nya: hanya tersimpan di tab ini
      // sampai fase 5, hilang saat halaman dimuat ulang.
      setPengguna((p) => (p && p.id === akunId ? { ...p, emailNotifikasi: baru } : p))
    },
    [],
  )

  // Riwayat ubah profil dan ganti sandi dicatat oleh backend, bukan di riwayat contoh.
  const ubahProfil = useCallback(async (isi: IsianProfil) => {
    const akunBaru = await api<Akun>('/api/auth/saya', 'PATCH', { nama: isi.nama.trim(), jabatan: isi.jabatan.trim() })
    setPengguna(akunBaru)
  }, [])

  const gantiSandi = useCallback(async (sandiLama: string, sandiBaru: string) => {
    const hasil = await api<{ token: string }>('/api/auth/ganti-sandi', 'POST', { sandiLama, sandiBaru })
    simpanToken(hasil.token)
  }, [])

  const tandaiDibaca = useCallback((ids: string[]) => {
    setNotifikasiDibaca((lama) => new Set([...lama, ...ids]))
  }, [])

  const nilai = useMemo<NilaiData>(
    () => ({
      kontrak,
      kontrakDimuat,
      galatKontrak,
      muatUlangKontrak,
      nomorPerubahan,
      akun,
      pengguna,
      sesiDimuat,
      pesanSesi,
      masuk,
      keluar,
      tambahKontrak,
      ubahKontrak,
      gantiPks,
      hapusKontrak,
      tandaiSelesai,
      bukaKembaliKontrak,
      tambahDokumen,
      catatAdendum,
      tautanDokumen,
      tambahAkun,
      resetSandi,
      ubahAktifAkun,
      hapusAkun,
      ubahEmailNotifikasi,
      ubahProfil,
      gantiSandi,
      notifikasiDibaca,
      tandaiDibaca,
    }),
    [
      kontrak,
      kontrakDimuat,
      galatKontrak,
      muatUlangKontrak,
      nomorPerubahan,
      akun,
      pengguna,
      sesiDimuat,
      pesanSesi,
      masuk,
      keluar,
      tambahKontrak,
      ubahKontrak,
      gantiPks,
      hapusKontrak,
      tandaiSelesai,
      bukaKembaliKontrak,
      tambahDokumen,
      catatAdendum,
      tautanDokumen,
      tambahAkun,
      resetSandi,
      ubahAktifAkun,
      hapusAkun,
      ubahEmailNotifikasi,
      ubahProfil,
      gantiSandi,
      notifikasiDibaca,
      tandaiDibaca,
    ],
  )

  return <KonteksData.Provider value={nilai}>{children}</KonteksData.Provider>
}

export default PenyediaData
