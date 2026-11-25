// Penyedia data: menyimpan kontrak, akun, riwayat perubahan, sesi masuk, dan notifikasi yang sudah dibaca.
// Dipasang sekali di main.tsx. Halaman membaca dan mengubah data lewat useData() (src/lib/data.ts).
//
// Masuk, sesi, profil, dan ganti kata sandi lewat backend (src/lib/api.ts). Token disimpan di sessionStorage,
// jadi memuat ulang halaman memulihkan sesi lewat GET /api/auth/saya; menutup tab berarti keluar.
// Kontrak, daftar akun (Admin), dan riwayat masih data contoh di memori sampai fase 3 dan 5.

import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { akunContoh, riwayatContoh } from '../data/akunContoh'
import { kontrakContoh } from '../data/kontrakContoh'
import { ambilToken, api, GalatApi, hapusToken, pesanGalat, saatSesiHabis, simpanToken } from '../lib/api'
import {
  KonteksData,
  type HasilMasuk,
  type IsiAdendum,
  type IsianAkunBaru,
  type IsianProfil,
  type NilaiData,
} from '../lib/data'
import { formatRupiah, formatTanggalSingkat } from '../lib/format'
import { hasilMasukDariGalat } from '../lib/sesi'
import { ambilVersi, dokumenBerversi, simpanVersiBerlaku } from '../lib/versiKontrak'
import type { Akun, CatatanNonaktif, CatatanRiwayat, Dokumen, Kontrak } from '../types/kontrak'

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
  const [kontrak, setKontrak] = useState<Kontrak[]>(kontrakContoh)
  const [akun, setAkun] = useState<Akun[]>(akunContoh)
  const [riwayat, setRiwayat] = useState<CatatanRiwayat[]>(riwayatContoh)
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
      }),
    [],
  )

  const namaPengguna = pengguna?.nama ?? '[Tidak diketahui]'

  const catat = useCallback(
    (isi: Omit<CatatanRiwayat, 'id' | 'waktu' | 'oleh'>) => {
      setRiwayat((lama) => [
        { id: `r-${Date.now()}-${lama.length}`, waktu: new Date().toISOString(), oleh: namaPengguna, ...isi },
        ...lama,
      ])
    },
    [namaPengguna],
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
  }, [])

  const simpanKontrak = useCallback(
    (data: Kontrak, baru: boolean) => {
      setKontrak((lama) => (baru ? [data, ...lama] : lama.map((k) => (k.id === data.id ? data : k))))
      catat({
        aksi: baru ? 'tambah' : 'ubah',
        rincian: `${baru ? 'Menambah' : 'Mengubah'} kontrak "${data.nama}"`,
        kontrakId: data.id,
      })
    },
    [catat],
  )

  const hapusKontrak = useCallback(
    (id: string) => {
      const target = kontrak.find((k) => k.id === id)
      if (!target) return
      setKontrak((lama) => lama.filter((k) => k.id !== id))
      // Nama dan nomor PKS disimpan di catatan, karena kontraknya sudah tidak ada.
      catat({ aksi: 'hapus', rincian: `Menghapus kontrak "${target.nama}" (${target.nomorPks})` })
    },
    [kontrak, catat],
  )

  const tandaiSelesai = useCallback(
    (id: string, keterangan: string) => {
      const target = kontrak.find((k) => k.id === id)
      if (!target) return
      // Kontrak yang sudah diperpanjang tetap "Sudah diperpanjang"; selain itu ditutup = tidak diperpanjang.
      const perpanjangan = target.perpanjangan === 'diperpanjang' ? 'diperpanjang' : 'tidak'
      setKontrak((lama) =>
        lama.map((k) => (k.id === id ? { ...k, ditandaiSelesai: true, keteranganSelesai: keterangan, perpanjangan } : k)),
      )
      const berubah = perpanjangan !== target.perpanjangan ? ' Status adendum menjadi Tidak diperpanjang.' : ''
      catat({ aksi: 'selesai', rincian: `Menandai selesai "${target.nama}". Keterangan: ${keterangan}.${berubah}`, kontrakId: id })
    },
    [kontrak, catat],
  )

  const bukaKembaliKontrak = useCallback(
    (id: string) => {
      const target = kontrak.find((k) => k.id === id)
      if (!target || !target.ditandaiSelesai) return
      const perpanjangan = target.perpanjangan === 'tidak' ? 'belum' : target.perpanjangan
      setKontrak((lama) =>
        lama.map((k) => (k.id === id ? { ...k, ditandaiSelesai: false, keteranganSelesai: '', perpanjangan } : k)),
      )
      catat({ aksi: 'ubah', rincian: `Membuka kembali kontrak "${target.nama}" yang sudah ditandai selesai`, kontrakId: id })
    },
    [kontrak, catat],
  )

  const tambahDokumen = useCallback(
    (kontrakId: string, dokumen: Dokumen) => {
      const target = kontrak.find((k) => k.id === kontrakId)
      if (!target) return
      setKontrak((lama) =>
        lama.map((k) => {
          if (k.id !== kontrakId) return k
          // PKS atau adendum yang diunggah di Detail (tanpa perpanjangan) juga menjadi versi baru dengan data
          // yang sama; versi sebelumnya menyimpan datanya dulu (src/lib/versiKontrak.ts).
          if (!dokumenBerversi(dokumen)) return { ...k, dokumen: [...k.dokumen, dokumen] }
          return { ...k, dokumen: [...simpanVersiBerlaku(k), { ...dokumen, versi: ambilVersi(k) }] }
        }),
      )
      catat({ aksi: 'unggah', rincian: `Mengunggah ${dokumen.nama} ke "${target.nama}"`, kontrakId })
    },
    [kontrak, catat],
  )

  const catatAdendum = useCallback(
    (kontrakId: string, isi: IsiAdendum) => {
      const target = kontrak.find((k) => k.id === kontrakId)
      if (!target) return
      setKontrak((lama) =>
        lama.map((k) => {
          if (k.id !== kontrakId) return k
          // Versi sebelum adendum disimpan dulu, lalu adendum baru menyimpan data sesudahnya (src/lib/versiKontrak.ts).
          const sesudah: Kontrak = { ...k, tanggalBerakhir: isi.tanggalBerakhir, nilai: isi.nilai, perpanjangan: 'diperpanjang' }
          const dokumenAdendum = { ...isi.dokumen, id: `${kontrakId}-adendum-${Date.now()}`, versi: ambilVersi(sesudah) }
          return { ...sesudah, dokumen: [...simpanVersiBerlaku(k), dokumenAdendum] }
        }),
      )
      const ke = target.dokumen.filter((d) => d.jenis === 'Adendum').length + 1
      const perubahanNilai =
        isi.nilai !== target.nilai ? `, nilai ${formatRupiah(target.nilai)} menjadi ${formatRupiah(isi.nilai)}` : ''
      catat({
        aksi: 'ubah',
        rincian: `Mencatat adendum ke-${ke} "${target.nama}": akhir kontrak ${formatTanggalSingkat(target.tanggalBerakhir)} menjadi ${formatTanggalSingkat(isi.tanggalBerakhir)}${perubahanNilai}`,
        kontrakId,
      })
    },
    [kontrak, catat],
  )

  const tambahAkun = useCallback(
    (isi: IsianAkunBaru) => {
      const sandi = buatSandiSementara()
      setAkun((lama) => [...lama, { ...isi, emailNotifikasi: isi.emailNotifikasi?.trim() || undefined, id: `a-${Date.now()}`, aktif: true, sandi }])
      catat({ aksi: 'akun', rincian: `Membuat akun ${isi.nama} (${isi.peran === 'admin' ? 'Admin' : 'Pengguna'})` })
      return sandi
    },
    [catat],
  )

  const resetSandi = useCallback(
    (akunId: string) => {
      const sandi = buatSandiSementara()
      const target = akun.find((a) => a.id === akunId)
      setAkun((lama) => lama.map((a) => (a.id === akunId ? { ...a, sandi } : a)))
      if (target) catat({ aksi: 'akun', rincian: `Mereset kata sandi ${target.nama}` })
      return sandi
    },
    [akun, catat],
  )

  const ubahAktifAkun = useCallback(
    (akunId: string, aktif: boolean, alasan?: Pick<CatatanNonaktif, 'alasan' | 'keterangan'>) => {
      const target = akun.find((a) => a.id === akunId)
      const nonaktif: CatatanNonaktif | undefined =
        !aktif && alasan ? { ...alasan, waktu: new Date().toISOString(), oleh: namaPengguna } : undefined
      setAkun((lama) => lama.map((a) => (a.id === akunId ? { ...a, aktif, nonaktif } : a)))
      if (!target) return
      if (aktif) {
        catat({ aksi: 'akun', rincian: `Mengaktifkan akun ${target.nama}` })
      } else {
        const ket = alasan?.keterangan ? ` (${alasan.keterangan})` : ''
        catat({ aksi: 'akun', rincian: `Menonaktifkan akun ${target.nama}. Alasan: ${alasan?.alasan ?? '-'}${ket}` })
      }
    },
    [akun, catat, namaPengguna],
  )

  const hapusAkun = useCallback(
    (akunId: string) => {
      const target = akun.find((a) => a.id === akunId)
      // Akun aktif tidak boleh dihapus langsung: harus dinonaktifkan dulu (dengan alasan).
      if (!target || target.aktif) return
      setAkun((lama) => lama.filter((a) => a.id !== akunId))
      const alasan = target.nonaktif ? ` Alasan nonaktif: ${target.nonaktif.alasan}.` : ''
      catat({ aksi: 'akun', rincian: `Menghapus akun ${target.nama} (${target.email}).${alasan}` })
    },
    [akun, catat],
  )

  const ubahEmailNotifikasi = useCallback(
    (akunId: string, email: string) => {
      const target = akun.find((a) => a.id === akunId)
      const baru = email.trim() || undefined
      setAkun((lama) => lama.map((a) => (a.id === akunId ? { ...a, emailNotifikasi: baru } : a)))
      // Email pengingat milik sendiri (halaman Profil). Belum ada endpoint-nya: hanya tersimpan di tab ini
      // sampai fase 5, hilang saat halaman dimuat ulang.
      setPengguna((p) => (p && p.id === akunId ? { ...p, emailNotifikasi: baru } : p))
      if (target)
        catat({
          aksi: 'akun',
          rincian: baru
            ? `Mengatur email pengingat ${target.nama} ke ${baru}`
            : `Mengembalikan email pengingat ${target.nama} ke email kantor`,
        })
    },
    [akun, catat],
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
      akun,
      riwayat,
      pengguna,
      sesiDimuat,
      pesanSesi,
      masuk,
      keluar,
      simpanKontrak,
      hapusKontrak,
      tandaiSelesai,
      bukaKembaliKontrak,
      tambahDokumen,
      catatAdendum,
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
      akun,
      riwayat,
      pengguna,
      sesiDimuat,
      pesanSesi,
      masuk,
      keluar,
      simpanKontrak,
      hapusKontrak,
      tandaiSelesai,
      bukaKembaliKontrak,
      tambahDokumen,
      catatAdendum,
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
