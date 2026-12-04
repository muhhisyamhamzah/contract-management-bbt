// Halaman Kontrak: semua kontrak (termasuk yang selesai) dalam satu tabel.
// Gabungan halaman Kontrak (dikelompokkan per tahap pengingat) dan Rekap, 18 Nov 2026: satu daftar saja,
// supaya pengguna tidak menebak harus membuka yang mana. Klik baris membuka halaman Detail kontrak.
//
// Susunan mengikuti halaman daftar kontrak acuan (repo contract-management, 24 Nov 2026), karena tabel dan
// penempatannya lebih mudah dipahami:
//   1. Toolbar satu baris: kotak cari, Urutkan, Filter (24 Nov 2026), Unduh Excel.
//   2. Chip status dengan ikon dan jumlah, lalu baris "Filter aktif" (chip filter tambahan yang bisa dihapus).
//   3. Panel tabel: kepala "N kontrak, total nilai", tabel (mulai 1024px, sejak 2 Des 2026; dulu 1280px) atau daftar
//      bertumpuk (di bawahnya), lalu pembagian halaman.
// (2 Des 2026) Tombol "/" langsung ke kotak cari. Kotak centang di tabel untuk tindakan massal: Tandai selesai
// (satu keterangan untuk semua, dikirim per kontrak sehingga riwayat tercatat per kontrak) dan Unduh Excel.
// Tombol "Tambah kontrak" tetap di navigasi atas (satu tombol utama per layar), tidak diulang di toolbar.
//
// Filter, kata kunci, urutan, dan halaman disimpan di alamat, misalnya /kontrak?status=lewat&q=hukum&urut=nilai&hal=2.
// Jadi pil ringkasan di Beranda bisa langsung membuka daftar terfilter, dan tombol Back mengembalikan filter sebelumnya.

import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import BarisKontrak from '../components/BarisKontrak'
import ChipFilter from '../components/ChipFilter'
import DialogKonfirmasi from '../components/DialogKonfirmasi'
import DialogUnduhExcel from '../components/DialogUnduhExcel'
import Ikon from '../components/Ikon'
import ItemDaftarKontrak from '../components/ItemDaftarKontrak'
import KeadaanKosong from '../components/KeadaanKosong'
import KepalaHalaman from '../components/KepalaHalaman'
import MenuDropdown from '../components/MenuDropdown'
import PanelFilterKontrak from '../components/PanelFilterKontrak'
import PenomoranHalaman from '../components/PenomoranHalaman'
import { pesanGalat, sesiBerganti } from '../lib/api'
import { useData } from '../lib/data'
import {
  bacaFilter,
  bacaHalaman,
  bacaPerHalaman,
  bacaUrutan,
  LABEL_URUTAN,
  PILIHAN_PER_HALAMAN,
  saringDanUrutkan,
  URUTAN_FILTER,
  type FilterStatus,
  type Urutan,
} from '../lib/daftarKontrak'
import { bacaFilterKontrak, chipFilterAktif, cocokFilterKontrak, PARAMETER_FILTER } from '../lib/filterKontrak'
import { formatRupiahSingkat } from '../lib/format'
import { useJudulHalaman } from '../lib/judulHalaman'
import { hitungJumlahPerStatus, TAMPILAN_STATUS } from '../lib/status'
import { KELAS_ISIAN, KELAS_KOTAK, KELAS_TAUTAN_AKSI, KELAS_TOMBOL_KEDUA, KELAS_WADAH } from '../lib/tataLetak'
import { useToast } from '../lib/toast'
import type { Kontrak as DataKontrak } from '../types/kontrak'

/**
 * Judul kolom tabel (layar lebar). Urutannya sama dengan sel di BarisKontrak.
 * `urut`: judul kolom ini bisa diklik untuk mengurutkan (2 Des 2026), sama dengan pilihan di menu Urutkan.
 */
/** `hanyaXl`: kolom disembunyikan di 1024–1279px (isinya pindah ke kolom lain, lihat BarisKontrak). */
const JUDUL_KOLOM: { label: string; kelas?: string; urut?: Urutan; hanyaXl?: boolean }[] = [
  { label: 'Kontrak', kelas: 'pl-2 pr-4', urut: 'nama' },
  { label: 'Penyedia', hanyaXl: true },
  { label: 'Berakhir', urut: 'berakhir' },
  { label: 'Nilai', kelas: 'px-4 text-center', urut: 'nilai' },
  { label: 'Sisa kontrak', hanyaXl: true },
  { label: 'Status' },
  { label: 'Adendum' },
]

function Kontrak() {
  // Dialog Unduh Excel (impeccable distill, 4 Des 2026): tombol di toolbar membuka pilihan bawaan (semua kontrak),
  // tombol di bilah tindakan massal membuka dialog dengan kontrak yang dicentang. Dulu keduanya sama persis.
  const [unduhExcel, setUnduhExcel] = useState<'semua' | 'pilihan' | null>(null)
  const [akanDihapus, setAkanDihapus] = useState<DataKontrak | null>(null)
  const [menghapus, setMenghapus] = useState(false)
  // Kontrak yang dicentang (id). Yang tersaring keluar tetap diingat, tapi tidak ikut tindakan massal.
  const [pilihan, setPilihan] = useState<Set<string>>(() => new Set())
  // Daftar kontrak di dialog Tandai selesai massal, dibekukan saat dialog dibuka (impeccable harden, 4 Des 2026).
  // Dulu dihitung ulang setiap render, jadi judul, daftar, dan tombol mengecil selama diproses
  // (sampai "Tandai 0 kontrak selesai?"). null = dialog tertutup.
  const [daftarSelesai, setDaftarSelesai] = useState<{ kontrak: DataKontrak[]; dilewati: number } | null>(null)
  const [jumlahDiproses, setJumlahDiproses] = useState(0)
  const [keteranganMassal, setKeteranganMassal] = useState('')
  const [memprosesMassal, setMemprosesMassal] = useState(false)
  const kotakCari = useRef<HTMLInputElement>(null)
  const centangHalaman = useRef<HTMLInputElement>(null)
  useJudulHalaman('Kontrak')
  const { kontrak, hapusKontrak, tandaiSelesai } = useData()
  const tampilkanToast = useToast()
  const [parameter, setParameter] = useSearchParams()

  const filter = bacaFilter(parameter.get('status'))
  const kataKunci = parameter.get('q') ?? ''
  // Isi kotak cari disimpan di state sendiri, alamat diperbarui 250 ms setelah berhenti mengetik
  // (impeccable harden, 24 Nov 2026). Dulu kotak diikat langsung ke alamat yang diperbarui sedikit terlambat,
  // sehingga huruf yang diketik cepat tertimpa: "contoh" menjadi "ch".
  const [teksCari, setTeksCari] = useState(kataKunci)
  const [kataKunciLalu, setKataKunciLalu] = useState(kataKunci)
  const [cariTerkirim, setCariTerkirim] = useState(kataKunci)
  const jedaCari = useRef<number | undefined>(undefined)
  // Alamat berubah dari luar (tombol Back, tautan dari Beranda): kotak cari ikut. Perubahan dari ketikan sendiri diabaikan,
  // supaya huruf yang diketik saat alamat belum selesai diperbarui tidak hilang.
  if (kataKunci !== kataKunciLalu) {
    setKataKunciLalu(kataKunci)
    if (kataKunci !== cariTerkirim) {
      setTeksCari(kataKunci)
      setCariTerkirim(kataKunci)
    }
  }
  const urutan = bacaUrutan(parameter.get('urut'))
  const perHalaman = bacaPerHalaman(parameter.get('per'))
  // Filter tambahan (24 Nov 2026): adendum, tanggal berakhir (termasuk ?bulan= dari Beranda), nilai, riwayat adendum, BAST.
  const filterTambahan = bacaFilterKontrak(parameter)
  const chipAktif = chipFilterAktif(filterTambahan)
  // Fokus setelah chip "Filter aktif" dihapus (impeccable harden, 24 Nov 2026): tanpa ini chip yang difokus
  // hilang dan fokus jatuh ke awal halaman. Nilainya urutan chip yang dihapus; null = tidak ada yang perlu dipindah.
  const barisChip = useRef<HTMLDivElement>(null)
  const fokusSetelahHapus = useRef<number | null>(null)

  const jumlah = hitungJumlahPerStatus(kontrak)
  const hasil = saringDanUrutkan(kontrak, filter, kataKunci, urutan).filter((k) => cocokFilterKontrak(k, filterTambahan))
  const totalNilai = hasil.reduce((total, k) => total + k.nilai, 0)
  const jumlahHalaman = Math.max(1, Math.ceil(hasil.length / perHalaman))
  const halaman = bacaHalaman(parameter.get('hal'), jumlahHalaman)
  const tampil = hasil.slice((halaman - 1) * perHalaman, halaman * perHalaman)

  const terpilih = hasil.filter((k) => pilihan.has(k.id))
  const bisaSelesai = terpilih.filter((k) => !k.ditandaiSelesai)
  const jumlahDipilihDiHalaman = tampil.filter((k) => pilihan.has(k.id)).length
  const semuaHalamanDipilih = tampil.length > 0 && jumlahDipilihDiHalaman === tampil.length

  // Kotak "pilih semua" setengah tercentang kalau baru sebagian baris di halaman ini yang dipilih.
  useEffect(() => {
    if (centangHalaman.current) centangHalaman.current.indeterminate = jumlahDipilihDiHalaman > 0 && !semuaHalamanDipilih
  })

  // Tombol "/" langsung ke kotak cari, kecuali sedang mengetik di kotak isian lain atau dialog terbuka.
  useEffect(() => {
    function tekan(e: KeyboardEvent) {
      if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) return
      const sasaran = e.target as HTMLElement
      if (sasaran.closest('input, textarea, select, [contenteditable="true"], dialog[open]')) return
      e.preventDefault()
      kotakCari.current?.focus()
    }
    window.addEventListener('keydown', tekan)
    return () => window.removeEventListener('keydown', tekan)
  }, [])

  function ubahPilihan(id: string) {
    setPilihan((lama) => {
      const baru = new Set(lama)
      if (baru.has(id)) baru.delete(id)
      else baru.add(id)
      return baru
    })
  }

  function pilihSemuaDiHalaman() {
    setPilihan((lama) => {
      const baru = new Set(lama)
      for (const k of tampil) {
        if (semuaHalamanDipilih) baru.delete(k.id)
        else baru.add(k.id)
      }
      return baru
    })
  }

  /** Tandai selesai satu per satu (backend belum punya endpoint massal). Yang gagal tetap tercentang. */
  async function tandaiSelesaiMassal() {
    if (memprosesMassal || !daftarSelesai) return
    setMemprosesMassal(true)
    const gagal: string[] = []
    try {
      for (const [urutan, k] of daftarSelesai.kontrak.entries()) {
        setJumlahDiproses(urutan + 1)
        try {
          await tandaiSelesai(k.id, keteranganMassal.trim())
        } catch (e) {
          if (sesiBerganti(e)) return
          gagal.push(k.id)
        }
      }
    } finally {
      setMemprosesMassal(false)
    }
    const berhasil = daftarSelesai.kontrak.length - gagal.length
    setPilihan(new Set(gagal))
    setDaftarSelesai(null)
    setKeteranganMassal('')
    tampilkanToast(
      gagal.length === 0
        ? `${berhasil} kontrak ditandai selesai.`
        : `${berhasil} kontrak ditandai selesai, ${gagal.length} gagal. Yang gagal masih tercentang, coba lagi.`,
    )
  }

  /**
   * Mengubah satu parameter di alamat. Nilai kosong atau bawaan dihapus supaya alamat tetap rapi.
   * Mengubah cari, filter, urutan, atau jumlah per halaman selalu kembali ke halaman 1.
   */
  function ubahParameter(nama: string, nilai: string, bawaan: string) {
    setParameter(
      (lama) => {
        const baru = new URLSearchParams(lama)
        if (!nilai || nilai === bawaan) baru.delete(nama)
        else baru.set(nama, nilai)
        if (nama !== 'hal') baru.delete('hal')
        return baru
      },
      // Mengetik di pencarian tidak menambah riwayat Back untuk setiap huruf.
      { replace: nama === 'q' },
    )
  }

  /** Mengubah beberapa parameter sekaligus (panel Filter). null atau kosong = dihapus. Selalu kembali ke halaman 1. */
  function ubahBanyakParameter(perubahan: Record<string, string | null>) {
    setParameter((lama) => {
      const baru = new URLSearchParams(lama)
      for (const [nama, nilai] of Object.entries(perubahan)) {
        if (nilai) baru.set(nama, nilai)
        else baru.delete(nama)
      }
      baru.delete('hal')
      return baru
    })
  }

  // Setelah chip hilang: fokus ke chip yang kini menempati posisinya (atau chip terakhir),
  // dan ke tombol Filter kalau tidak ada chip tersisa.
  useEffect(() => {
    const urutan = fokusSetelahHapus.current
    if (urutan === null) return
    fokusSetelahHapus.current = null
    const chip = barisChip.current?.querySelectorAll<HTMLButtonElement>('[data-chip-filter]')
    const tujuan = chip && chip.length > 0 ? chip[Math.min(urutan, chip.length - 1)] : document.getElementById('tombol-filter-kontrak')
    tujuan?.focus()
  }, [chipAktif.length])

  // Ringkasan jumlah untuk pembaca layar, dibacakan setelah pengguna berhenti mengetik,
  // bukan setiap huruf (impeccable harden, 24 Nov 2026).
  const ringkasan = `${hasil.length} kontrak${kataKunci ? ` untuk “${kataKunci}”` : ''}`
  const [ringkasanDibacakan, setRingkasanDibacakan] = useState(ringkasan)
  useEffect(() => {
    const jeda = window.setTimeout(() => setRingkasanDibacakan(ringkasan), 700)
    return () => window.clearTimeout(jeda)
  }, [ringkasan])

  function kirimCari(nilai: string) {
    window.clearTimeout(jedaCari.current)
    setCariTerkirim(nilai)
    ubahParameter('q', nilai, '')
  }

  function ketikCari(nilai: string) {
    setTeksCari(nilai)
    window.clearTimeout(jedaCari.current)
    jedaCari.current = window.setTimeout(() => kirimCari(nilai), 250)
  }

  useEffect(() => () => window.clearTimeout(jedaCari.current), [])

  function hapusFilterTambahan() {
    ubahBanyakParameter(Object.fromEntries(PARAMETER_FILTER.map((nama) => [nama, null])))
  }

  function labelFilter(f: FilterStatus) {
    return f === 'semua' ? 'Semua' : TAMPILAN_STATUS[f].label
  }

  async function hapus() {
    if (!akanDihapus || menghapus) return
    setMenghapus(true)
    try {
      await hapusKontrak(akanDihapus.id)
      setAkanDihapus(null)
      tampilkanToast('Kontrak dihapus.')
    } catch (e) {
      if (!sesiBerganti(e)) tampilkanToast(pesanGalat(e))
    } finally {
      setMenghapus(false)
    }
  }

  const adaFilterLain = filter !== 'semua' || chipAktif.length > 0
  const adaFilter = adaFilterLain || kataKunci !== ''

  return (
    <>
      <KepalaHalaman
        judul="Kontrak"
        keterangan="Semua kontrak, dari yang paling cepat habis. Klik kontrak untuk melihat detail, mengubah data, atau mencatat adendum."
      />
      <DialogUnduhExcel
        terbuka={unduhExcel !== null}
        kontrakTerpilih={unduhExcel === 'pilihan' ? terpilih.map((k) => k.id) : undefined}
        onTutup={() => setUnduhExcel(null)}
      />

      <main id="konten" className={`${KELAS_WADAH} flex flex-col gap-4 pb-4`}>
        {/* 1. Toolbar: cari, urutkan, unduh Excel dalam satu baris (di HP turun bertumpuk). */}
        <div className="flex flex-wrap items-center gap-2.5">
          <label className="flex h-12 min-w-[260px] flex-1 items-center gap-3 rounded-full border border-garis-input bg-white pr-1.5 pl-5 shadow-pil focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-aksi">
            <Ikon nama="cari" ukuran={20} className="flex-none text-teks-lembut" />
            <span className="sr-only">Cari kontrak</span>
            <input
              ref={kotakCari}
              type="search"
              aria-keyshortcuts="/"
              value={teksCari}
              onChange={(event) => ketikCari(event.target.value)}
              name="q"
              autoComplete="off"
              spellCheck={false}
              placeholder="Cari nama, penyedia, atau nomor PKS"
              // Garis fokus digambar oleh label pembungkus (focus-within), supaya seluruh kotak tersorot.
              className="min-w-0 flex-1 border-none bg-transparent text-[15px] text-teks outline-none focus-visible:outline-none [&::-webkit-search-cancel-button]:hidden"
            />
            {/* Petunjuk tombol "/" (layar 768px ke atas; hilang saat kotak cari sedang dipakai). */}
            {!teksCari && (
              <kbd
                aria-hidden="true"
                title="Tekan / untuk mencari"
                className="mr-3 hidden h-6 min-w-6 flex-none items-center justify-center rounded-md border border-garis-input bg-latar px-1.5 font-sans text-[12px] font-semibold text-teks-lembut md:flex [label:focus-within_&]:hidden"
              >
                /
              </kbd>
            )}
            {teksCari && (
              <button
                type="button"
                aria-label="Hapus kata kunci"
                onClick={() => {
                  setTeksCari('')
                  kirimCari('')
                }}
                className="flex size-11 flex-none cursor-pointer items-center justify-center rounded-full border-none bg-transparent text-teks-lembut hover:bg-latar hover:text-judul"
              >
                <Ikon nama="tutup" ukuran={18} />
              </button>
            )}
          </label>

          <MenuDropdown
            isiTombol={
              <>
                <Ikon nama="urutkan" ukuran={15} tebal={2.5} />
                <span>
                  <span className="text-teks-lembut">Urutkan: </span>
                  {LABEL_URUTAN[urutan]}
                </span>
              </>
            }
            kelasTombol={`${KELAS_TOMBOL_KEDUA} h-12 text-[13px]`}
            judul="Urutkan berdasarkan"
            item={(Object.keys(LABEL_URUTAN) as Urutan[]).map((u) => ({
              label: LABEL_URUTAN[u],
              terpilih: urutan === u,
              onPilih: () => ubahParameter('urut', u, 'berakhir'),
            }))}
          />

          <PanelFilterKontrak
            filter={filterTambahan}
            jumlahAktif={chipAktif.length}
            onUbah={ubahBanyakParameter}
            onHapusSemua={hapusFilterTambahan}
          />

          {kontrak.length > 0 && (
            <button type="button" onClick={() => setUnduhExcel('semua')} className={`${KELAS_TOMBOL_KEDUA} h-12`}>
              <Ikon nama="unduh" ukuran={17} /> Unduh Excel
            </button>
          )}
        </div>

        {/* 2. Chip status, dengan ikon yang sama dengan badge di tabel. */}
        <div role="group" aria-label="Filter status" className="flex flex-wrap gap-x-2">
          {URUTAN_FILTER.map((f) => (
            <ChipFilter
              key={f}
              label={labelFilter(f)}
              jumlah={f === 'semua' ? kontrak.length : jumlah[f]}
              aktif={filter === f}
              onPilih={() => ubahParameter('status', f, 'semua')}
              ikon={f === 'semua' ? undefined : TAMPILAN_STATUS[f].ikon}
              kelasIkon={f === 'semua' ? undefined : TAMPILAN_STATUS[f].kelasTeks}
            />
          ))}
        </div>

        {/* Filter tambahan yang aktif: satu chip per filter, masing-masing bisa dihapus. */}
        {chipAktif.length > 0 && (
          <div ref={barisChip} className="-mt-1 flex flex-wrap items-center gap-x-2 gap-y-1">
            <span className="text-[13px] text-teks-lembut">Filter aktif:</span>
            {chipAktif.map((chip, urutan) => (
              <button
                key={chip.label}
                type="button"
                data-chip-filter
                onClick={() => {
                  fokusSetelahHapus.current = urutan
                  ubahBanyakParameter(Object.fromEntries(chip.parameter.map((nama) => [nama, null])))
                }}
                aria-label={`Hapus filter ${chip.label}`}
                className="group flex min-h-11 flex-none cursor-pointer items-center border-none bg-transparent p-0"
              >
                <span className="flex h-[34px] items-center gap-1.5 rounded-full border border-galaxy-900 bg-lembut pr-2.5 pl-3.5 text-[13px] font-semibold text-galaxy-900 group-hover:bg-white">
                  {chip.label}
                  <Ikon nama="tutup" ukuran={14} tebal={2.5} className="flex-none" />
                </span>
              </button>
            ))}
            {chipAktif.length > 1 && (
              <button
                type="button"
                onClick={() => {
                  fokusSetelahHapus.current = 0
                  hapusFilterTambahan()
                }}
                className={KELAS_TAUTAN_AKSI}
              >
                Hapus semua
              </button>
            )}
          </div>
        )}

        {/* 3. Panel tabel */}
        <div className={`${KELAS_KOTAK} overflow-clip`}>
          <span aria-live="polite" className="sr-only">
            {ringkasanDibacakan}
          </span>
          {/* Bilah tindakan massal menggantikan kepala panel selama ada kontrak yang dicentang, HANYA mulai 1024px
              (impeccable adapt, 4 Des 2026): kotak centang hanya ada di tabel. Dulu bilah ikut tampil di daftar HP
              (misalnya jendela dipersempit atau di-zoom setelah mencentang), tanpa cara melihat kontrak mana yang dipilih.
              Pilihan tetap diingat dan bilah muncul lagi saat layar kembali lebar. */}
          {terpilih.length > 0 && (
            <div
              role="region"
              aria-label="Tindakan untuk kontrak yang dipilih"
              className="hidden flex-wrap items-center gap-x-2 gap-y-1 border-b border-garis bg-lembut px-5 py-1.5 md:px-6 lg:flex"
            >
              <span className="mr-auto text-[13px] text-teks">
                <span className="font-semibold text-judul">{terpilih.length}</span> kontrak dipilih, total nilai{' '}
                <span className="font-semibold text-judul">{formatRupiahSingkat(terpilih.reduce((t, k) => t + k.nilai, 0))}</span>
              </span>
              <button
                type="button"
                onClick={() => setDaftarSelesai({ kontrak: bisaSelesai, dilewati: terpilih.length - bisaSelesai.length })}
                disabled={bisaSelesai.length === 0}
                title={bisaSelesai.length === 0 ? 'Semua kontrak yang dipilih sudah selesai' : undefined}
                className={`${KELAS_TOMBOL_KEDUA} h-11 text-[13px] disabled:cursor-not-allowed disabled:text-teks-lembut disabled:hover:bg-white`}
              >
                <Ikon nama="centangLingkaran" ukuran={16} /> Tandai selesai
              </button>
              <button type="button" onClick={() => setUnduhExcel('pilihan')} className={`${KELAS_TOMBOL_KEDUA} h-11 text-[13px]`}>
                <Ikon nama="unduh" ukuran={16} /> Unduh Excel
              </button>
              <button type="button" onClick={() => setPilihan(new Set())} className={KELAS_TAUTAN_AKSI}>
                Batal pilih
              </button>
            </div>
          )}
          <p className={`m-0 border-b border-garis px-5 py-3.5 text-[13px] text-teks-lembut md:px-6 ${terpilih.length > 0 ? 'lg:hidden' : ''}`}>
            <span className="font-semibold text-judul">{hasil.length}</span> kontrak
            {kataKunci && <> untuk “{kataKunci}”</>}
            {hasil.length > 0 && (
              <>
                , total nilai <span className="font-semibold text-judul">{formatRupiahSingkat(totalNilai)}</span>
                <span className="hidden lg:inline">. Centang kontrak untuk menandai selesai atau mengunduh beberapa sekaligus.</span>
              </>
            )}
          </p>

          {hasil.length > 0 ? (
            <>
              {/* Layar lebar: tabel asli */}
              <table className="hidden w-full border-collapse text-left lg:table">
                <thead>
                  <tr className="text-[12px] font-semibold text-teks-lembut">
                    <th scope="col" className="w-0 py-1 pr-0 pl-3">
                      <label className="flex size-11 cursor-pointer items-center justify-center">
                        <input
                          ref={centangHalaman}
                          type="checkbox"
                          checked={semuaHalamanDipilih}
                          onChange={pilihSemuaDiHalaman}
                          aria-label={semuaHalamanDipilih ? 'Batalkan pilihan di halaman ini' : `Pilih ${tampil.length} kontrak di halaman ini`}
                          className="size-[18px] cursor-pointer accent-aksi"
                        />
                      </label>
                    </th>
                    {JUDUL_KOLOM.map((k) => {
                      const aktif = k.urut !== undefined && urutan === k.urut
                      return (
                        <th
                          key={k.label}
                          scope="col"
                          // Nilai diurutkan dari terbesar; nama dan tanggal berakhir dari awal.
                          aria-sort={aktif ? (k.urut === 'nilai' ? 'descending' : 'ascending') : undefined}
                          className={`py-1 font-semibold ${k.kelas ?? 'px-4'} ${k.hanyaXl ? 'hidden xl:table-cell' : ''}`}
                        >
                          {k.urut ? (
                            // Tinggi 44px (impeccable polish, 4 Des 2026; dulu 32px). Jarak atas-bawah sel dikecilkan ke py-1
                            // supaya kepala tabel tidak bertambah tinggi (sama dengan kotak centang di kolom pertama).
                            <button
                              type="button"
                              title={`Urutkan: ${LABEL_URUTAN[k.urut]}`}
                              onClick={() => ubahParameter('urut', k.urut as Urutan, 'berakhir')}
                              className={`-mx-2 inline-flex min-h-11 cursor-pointer items-center gap-1 rounded-full border-none bg-transparent px-2 text-[12px] font-semibold hover:bg-latar hover:text-judul ${
                                aktif ? 'text-judul' : 'text-teks-lembut'
                              }`}
                            >
                              {k.label}
                              {/* Kolom aktif: panah arah urutan. Kolom lain: ikon urutkan, tanda bisa diklik. */}
                              <Ikon
                                nama={aktif ? 'bawah' : 'urutkan'}
                                ukuran={aktif ? 14 : 12}
                                tebal={2.5}
                                className={aktif && k.urut !== 'nilai' ? 'rotate-180' : ''}
                              />
                            </button>
                          ) : (
                            k.label
                          )}
                        </th>
                      )
                    })}
                    <th scope="col" className="py-1 pr-4 pl-2">
                      <span className="sr-only">Aksi</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {tampil.map((k) => (
                    <BarisKontrak key={k.id} kontrak={k} dipilih={pilihan.has(k.id)} onPilih={ubahPilihan} onHapus={setAkanDihapus} />
                  ))}
                </tbody>
              </table>

              {/* Di bawah 1024px: daftar bertumpuk */}
              <ul className="m-0 list-none p-0 lg:hidden">
                {tampil.map((k) => (
                  <ItemDaftarKontrak key={k.id} kontrak={k} />
                ))}
              </ul>

              {hasil.length > PILIHAN_PER_HALAMAN[0] && (
                <PenomoranHalaman
                  halaman={halaman}
                  jumlahHalaman={jumlahHalaman}
                  perHalaman={perHalaman}
                  onUbahHalaman={(h) => ubahParameter('hal', String(h), '1')}
                  onUbahPerHalaman={(n) => ubahParameter('per', String(n), String(PILIHAN_PER_HALAMAN[0]))}
                />
              )}
            </>
          ) : kontrak.length === 0 ? (
            <KeadaanKosong
              ikon="kontrak"
              judul="Belum ada kontrak"
              pesan="Kontrak yang dicatat akan muncul di sini, lengkap dengan data dan dokumennya."
              aksi={
                <Link to="/tambah" className={KELAS_TOMBOL_KEDUA}>
                  <Ikon nama="tambah" ukuran={16} tebal={2.5} /> Tambah kontrak pertama
                </Link>
              }
            />
          ) : (
            <KeadaanKosong
              ikon="cari"
              judul="Tidak ada kontrak yang cocok"
              // Pesan dan tombol mengikuti penyebab hasil kosong: kata kunci, filter, atau keduanya
              // (impeccable clarify, 25 Nov 2026). Dulu selalu "Coba kata kunci lain", juga saat tidak ada kata kunci.
              pesan={
                kataKunci && !adaFilterLain
                  ? 'Coba kata kunci lain, misalnya sebagian nama penyedia atau nomor PKS.'
                  : kataKunci
                    ? 'Coba kata kunci lain, atau kurangi filter yang dipilih.'
                    : 'Tidak ada kontrak yang memenuhi semua filter yang dipilih. Coba kurangi filternya.'
              }
              aksi={
                adaFilter && (
                  <button type="button" onClick={() => setParameter({}, { replace: true })} className={KELAS_TOMBOL_KEDUA}>
                    {kataKunci && !adaFilterLain ? 'Hapus pencarian' : kataKunci ? 'Hapus pencarian dan filter' : 'Hapus semua filter'}
                  </button>
                )
              }
            />
          )}
        </div>
      </main>

      <DialogKonfirmasi
        terbuka={akanDihapus !== null}
        judul="Hapus kontrak ini?"
        pesan={
          akanDihapus &&
          `"${akanDihapus.nama}" (${akanDihapus.nomorPks}) beserta semua dokumennya akan dihapus permanen. Tindakan ini tidak bisa dibatalkan, tapi tetap tercatat di riwayat perubahan.`
        }
        labelKonfirmasi="Hapus permanen"
        bahaya
        memproses={menghapus}
        labelMemproses="Menghapus…"
        onKonfirmasi={hapus}
        onBatal={() => setAkanDihapus(null)}
      />

      <DialogKonfirmasi
        terbuka={daftarSelesai !== null}
        judul={`Tandai ${daftarSelesai?.kontrak.length ?? 0} kontrak selesai?`}
        pesan={`Kontrak ditutup dan pengingatnya berhenti. Status adendum "Belum diproses" dan "Sedang diproses" menjadi "Tidak diperpanjang". Keterangan yang sama dipakai untuk semua kontrak dan dicatat di riwayat masing-masing. Kalau salah tutup, kontrak bisa dibuka kembali dari Detail.${
          daftarSelesai?.dilewati ? ` ${daftarSelesai.dilewati} kontrak yang sudah selesai dilewati.` : ''
        }`}
        labelKonfirmasi={`Tandai ${daftarSelesai?.kontrak.length ?? 0} selesai`}
        // Kemajuan per kontrak, karena dikirim satu per satu (belum ada endpoint massal).
        labelMemproses={`Memproses ${jumlahDiproses} dari ${daftarSelesai?.kontrak.length ?? 0}…`}
        konfirmasiNonaktif={!keteranganMassal.trim()}
        memproses={memprosesMassal}
        onKonfirmasi={tandaiSelesaiMassal}
        onBatal={() => setDaftarSelesai(null)}
      >
        <ul className="m-0 mb-3 flex max-h-40 list-none flex-col gap-1 overflow-y-auto rounded-2xl bg-latar px-4 py-2.5 text-[13px] text-judul">
          {daftarSelesai?.kontrak.map((k) => (
            <li key={k.id}>
              {k.nama} <span className="text-teks-lembut">({k.nomorPks})</span>
            </li>
          ))}
        </ul>
        <label htmlFor="isian-keterangan-selesai-massal" className="text-[13px] font-semibold text-judul">
          Keterangan <span className="text-hapus-teks">*</span>
        </label>
        <textarea
          id="isian-keterangan-selesai-massal"
          aria-describedby={keteranganMassal.trim() ? undefined : 'petunjuk-keterangan-selesai-massal'}
          value={keteranganMassal}
          onChange={(e) => setKeteranganMassal(e.target.value)}
          rows={3}
          className={`${KELAS_ISIAN} mt-1.5 py-2.5`}
        />
        {!keteranganMassal.trim() && (
          <span id="petunjuk-keterangan-selesai-massal" className="mt-1 block text-[12px] text-teks-lembut">
            Isi keterangan untuk melanjutkan.
          </span>
        )}
      </DialogKonfirmasi>
    </>
  )
}

export default Kontrak
