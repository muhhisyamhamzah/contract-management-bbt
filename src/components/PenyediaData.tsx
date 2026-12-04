// Penyedia data: kontrak, akun, sesi masuk, dan notifikasi yang sudah dibaca. Riwayat dimuat per halaman (useRiwayat).
// Dipasang sekali di main.tsx. Halaman membaca dan mengubah data lewat useData() (src/lib/data.ts).
//
// Masuk, sesi, profil, dan ganti kata sandi lewat backend (src/lib/api.ts). Token disimpan di sessionStorage,
// jadi memuat ulang halaman memulihkan sesi lewat GET /api/auth/saya; menutup tab berarti keluar.
// Kontrak, dokumen, dan riwayat juga dari backend (fase 3B, 26 Nov 2026): daftar kontrak dimuat setelah masuk,
// dan setiap perubahan mengganti kontrak itu dengan jawaban server (yang membawa revisi baru).
// Daftar akun (Admin) juga dari backend (fase 5): hanya dimuat untuk admin. Notifikasi dibaca disimpan per akun di backend
// (fase 6), supaya sama di HP dan laptop.

import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import {
  alamatTautan,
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
import { buangAkun, gantiAkunDiDaftar, isianAkunApi, perluMuatUlangAkun } from '../lib/akunApi'
import { bagiKiriman, idBaru } from '../lib/notifikasiApi'
import { matikanPush } from '../lib/push'
import { hasilMasukDariGalat } from '../lib/sesi'
import type { Akun, CatatanNonaktif, Dokumen, JenisDokumen, Kontrak } from '../types/kontrak'

const PESAN_SESI_BERAKHIR = 'Sesi Anda sudah berakhir. Masuk lagi untuk melanjutkan.'

/**
 * Daftar akun dan alasan nonaktif beserta pemilik sesinya (id admin). Daftar milik sesi lain tidak pernah tampil:
 * dianggap belum dimuat (pola sama dengan useRiwayat).
 */
type KeadaanAkun = { kunci: string; daftar: Akun[]; alasan: string[]; dimuat: boolean; galat: string }

type Props = {
  children: ReactNode
}

function PenyediaData({ children }: Props) {
  const [kontrak, setKontrak] = useState<Kontrak[]>([])
  const [kontrakDimuat, setKontrakDimuat] = useState(false)
  const [galatKontrak, setGalatKontrak] = useState('')
  // Naik setiap perubahan berhasil, supaya riwayat (useRiwayat) dimuat ulang.
  const [nomorPerubahan, setNomorPerubahan] = useState(0)
  const [keadaanAkun, setKeadaanAkun] = useState<KeadaanAkun | null>(null)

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
        setKeadaanAkun(null)
        setNotifikasiDibaca(new Set())
      }),
    [],
  )

  const penggunaId = pengguna?.id ?? null
  // Daftar akun hanya untuk admin (GET /api/akun menolak pengguna biasa dengan 403).
  const adminId = pengguna?.peran === 'admin' ? pengguna.id : null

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

  // Notifikasi yang sudah dibaca dimuat setelah masuk. Digabung (bukan diganti) dengan yang ditandai selagi menunggu.
  // Gagal memuat tidak ditampilkan: lonceng tetap jalan, hanya status dibaca dari perangkat lain yang belum tampak.
  useEffect(() => {
    if (penggunaId === null) return
    let batal = false
    api<string[]>('/api/notifikasi/dibaca')
      .then((ids) => {
        if (!batal) setNotifikasiDibaca((lama) => new Set([...lama, ...ids]))
      })
      .catch(() => {})
    return () => {
      batal = true
    }
  }, [penggunaId])

  /** Memuat daftar akun dan pilihan alasan nonaktif sekaligus. */
  const ambilAkun = useCallback(
    () => Promise.all([api<Akun[]>('/api/akun'), api<string[]>('/api/akun/alasan-nonaktif')]),
    [],
  )

  // Daftar akun dimuat setelah admin masuk.
  useEffect(() => {
    if (adminId === null) return
    let batal = false
    ambilAkun()
      .then(([daftar, alasan]) => {
        if (!batal) setKeadaanAkun({ kunci: adminId, daftar, alasan, dimuat: true, galat: '' })
      })
      .catch((e: unknown) => {
        if (!batal && !sesiBerganti(e)) setKeadaanAkun({ kunci: adminId, daftar: [], alasan: [], dimuat: false, galat: pesanGalat(e) })
      })
    return () => {
      batal = true
    }
  }, [adminId, ambilAkun])

  const muatUlangAkun = useCallback(async () => {
    if (adminId === null) return
    // Belum ada daftar yang tampil: kembali ke "Memuat…". Sudah ada: daftar tetap sampai jawaban baru datang.
    setKeadaanAkun((lama) => (lama?.kunci === adminId && lama.dimuat ? { ...lama, galat: '' } : null))
    try {
      const [daftar, alasan] = await ambilAkun()
      setKeadaanAkun({ kunci: adminId, daftar, alasan, dimuat: true, galat: '' })
    } catch (e) {
      if (!sesiBerganti(e))
        setKeadaanAkun((lama) =>
          lama?.kunci === adminId && lama.dimuat
            ? { ...lama, galat: pesanGalat(e) }
            : { kunci: adminId, daftar: [], alasan: [], dimuat: false, galat: pesanGalat(e) },
        )
    }
  }, [adminId, ambilAkun])

  const akunCocok = keadaanAkun !== null && keadaanAkun.kunci === adminId
  const akun = useMemo(() => (akunCocok ? keadaanAkun.daftar : []), [akunCocok, keadaanAkun])
  const alasanNonaktif = useMemo(() => (akunCocok ? keadaanAkun.alasan : []), [akunCocok, keadaanAkun])
  const akunDimuat = akunCocok && keadaanAkun.dimuat
  const galatAkun = akunCocok ? keadaanAkun.galat : ''

  /** Menyimpan jawaban server untuk satu akun (daftar Admin dan, kalau akun sendiri, pengguna yang masuk). */
  const terimaAkun = useCallback(
    (baru: Akun) => {
      setKeadaanAkun((lama) => (lama ? { ...lama, daftar: gantiAkunDiDaftar(lama.daftar, baru) } : lama))
      if (baru.id === penggunaId) setPengguna(baru)
      setNomorPerubahan((n) => n + 1)
    },
    [penggunaId],
  )

  /** Daftar akun di layar basi (admin lain baru saja mengubahnya): muat ulang, lalu lempar galatnya. */
  const tanganiGalatAkun = useCallback(
    async (e: unknown): Promise<never> => {
      if (perluMuatUlangAkun(e)) await muatUlangAkun()
      throw e
    },
    [muatUlangAkun],
  )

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

  // Keluar melepas Web Push di browser ini lebih dulu (selagi token masih ada), supaya pengingat akun ini tidak muncul
  // di komputer bersama. Ditunggu paling lama 3 detik; gagal atau lambat tetap keluar.
  const keluar = useCallback(async () => {
    await Promise.race([matikanPush(), new Promise((selesai) => setTimeout(selesai, 3000))])
    hapusToken()
    setPengguna(null)
    setPesanSesi('')
    kosongkanKontrak()
    setKeadaanAkun(null)
    setNotifikasiDibaca(new Set())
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
    return alamatTautan(t.url)
  }, [])

  const tambahAkun = useCallback(
    async (isi: IsianAkunBaru) => {
      const hasil = await api<{ akun: Akun; sandiSementara: string }>('/api/akun', 'POST', isianAkunApi(isi))
      terimaAkun(hasil.akun)
      return hasil.sandiSementara
    },
    [terimaAkun],
  )

  const resetSandi = useCallback(
    async (akunId: string) => {
      try {
        const hasil = await api<{ sandiSementara: string }>(`/api/akun/${akunId}/reset-sandi`, 'POST')
        setNomorPerubahan((n) => n + 1)
        return hasil.sandiSementara
      } catch (e) {
        return tanganiGalatAkun(e)
      }
    },
    [tanganiGalatAkun],
  )

  const ubahAktifAkun = useCallback(
    async (akunId: string, aktif: boolean, alasan?: Pick<CatatanNonaktif, 'alasan' | 'keterangan'>) => {
      const jalan = aktif
        ? api<Akun>(`/api/akun/${akunId}/aktifkan`, 'POST')
        : api<Akun>(`/api/akun/${akunId}/nonaktifkan`, 'POST', { alasan: alasan?.alasan ?? '', keterangan: alasan?.keterangan ?? '' })
      await jalan.then(terimaAkun, tanganiGalatAkun)
    },
    [terimaAkun, tanganiGalatAkun],
  )

  const hapusAkun = useCallback(
    async (akunId: string) => {
      try {
        await api<void>(`/api/akun/${akunId}`, 'DELETE')
      } catch (e) {
        return tanganiGalatAkun(e)
      }
      setKeadaanAkun((lama) => (lama ? { ...lama, daftar: buangAkun(lama.daftar, akunId) } : lama))
      setNomorPerubahan((n) => n + 1)
    },
    [tanganiGalatAkun],
  )

  const ubahEmailNotifikasi = useCallback(
    async (akunId: string, email: string) => {
      const baru = await api<Akun>(`/api/akun/${akunId}/email-notifikasi`, 'PUT', { emailNotifikasi: email.trim() }).catch(
        tanganiGalatAkun,
      )
      terimaAkun(baru)
    },
    [terimaAkun, tanganiGalatAkun],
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

  // Tampilan diubah dulu, baru dikirim. Kalau kiriman gagal, tampilan TIDAK dikembalikan dan tidak ada pesan:
  // status dibaca sifatnya ringan, dan saat halaman dimuat ulang, status dari server yang dipakai.
  const tandaiDibaca = useCallback(
    (ids: string[]) => {
      const baru = idBaru(notifikasiDibaca, ids)
      if (baru.length === 0) return
      setNotifikasiDibaca((lama) => new Set([...lama, ...baru]))
      for (const bagian of bagiKiriman(baru)) api('/api/notifikasi/dibaca', 'POST', { ids: bagian }).catch(() => {})
    },
    [notifikasiDibaca],
  )

  const nilai = useMemo<NilaiData>(
    () => ({
      kontrak,
      kontrakDimuat,
      galatKontrak,
      muatUlangKontrak,
      nomorPerubahan,
      akun,
      akunDimuat,
      galatAkun,
      muatUlangAkun,
      alasanNonaktif,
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
      akunDimuat,
      galatAkun,
      muatUlangAkun,
      alasanNonaktif,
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
