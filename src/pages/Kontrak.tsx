// Halaman Kontrak: semua kontrak (termasuk yang selesai) dalam satu tabel.
// Gabungan halaman Kontrak (dikelompokkan per tahap pengingat) dan Rekap, 18 Nov 2026: satu daftar saja,
// supaya pengguna tidak menebak harus membuka yang mana. Klik baris membuka halaman Detail kontrak.
//
// Susunan mengikuti halaman daftar kontrak acuan (repo contract-management, 24 Nov 2026), karena tabel dan
// penempatannya lebih mudah dipahami:
//   1. Toolbar satu baris: kotak cari, Urutkan, Filter (24 Nov 2026), Unduh Excel.
//   2. Chip status dengan ikon dan jumlah, lalu baris "Filter aktif" (chip filter tambahan yang bisa dihapus).
//   3. Panel tabel: kepala "N kontrak, total nilai", tabel (mulai 1280px) atau daftar bertumpuk (di bawahnya),
//      lalu pembagian halaman.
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
import { KELAS_KOTAK, KELAS_TAUTAN_AKSI, KELAS_TOMBOL_KEDUA, KELAS_WADAH } from '../lib/tataLetak'
import { useToast } from '../lib/toast'
import type { Kontrak as DataKontrak } from '../types/kontrak'

/** Judul kolom tabel (layar lebar). Urutannya sama dengan sel di BarisKontrak. */
const JUDUL_KOLOM: { label: string; kelas?: string }[] = [
  { label: 'Kontrak', kelas: 'pl-6 pr-4' },
  { label: 'Penyedia' },
  { label: 'Berakhir' },
  { label: 'Nilai', kelas: 'px-4 text-center' },
  { label: 'Sisa kontrak' },
  { label: 'Status' },
  { label: 'Adendum' },
]

function Kontrak() {
  const [unduhExcel, setUnduhExcel] = useState(false)
  const [akanDihapus, setAkanDihapus] = useState<DataKontrak | null>(null)
  const [menghapus, setMenghapus] = useState(false)
  useJudulHalaman('Kontrak')
  const { kontrak, hapusKontrak } = useData()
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
      <DialogUnduhExcel terbuka={unduhExcel} onTutup={() => setUnduhExcel(false)} />

      <main id="konten" className={`${KELAS_WADAH} flex flex-col gap-4 pb-4`}>
        {/* 1. Toolbar: cari, urutkan, unduh Excel dalam satu baris (di HP turun bertumpuk). */}
        <div className="flex flex-wrap items-center gap-2.5">
          <label className="flex h-12 min-w-[260px] flex-1 items-center gap-3 rounded-full border border-garis-input bg-white pr-1.5 pl-5 shadow-pil focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-aksi">
            <Ikon nama="cari" ukuran={20} className="flex-none text-teks-lembut" />
            <span className="sr-only">Cari kontrak</span>
            <input
              type="search"
              value={teksCari}
              onChange={(event) => ketikCari(event.target.value)}
              name="q"
              autoComplete="off"
              spellCheck={false}
              placeholder="Cari nama, penyedia, atau nomor PKS"
              // Garis fokus digambar oleh label pembungkus (focus-within), supaya seluruh kotak tersorot.
              className="min-w-0 flex-1 border-none bg-transparent text-[15px] text-teks outline-none focus-visible:outline-none [&::-webkit-search-cancel-button]:hidden"
            />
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
            <button type="button" onClick={() => setUnduhExcel(true)} className={`${KELAS_TOMBOL_KEDUA} h-12`}>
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
          <p className="m-0 border-b border-garis px-5 py-3.5 text-[13px] text-teks-lembut md:px-6">
            <span className="font-semibold text-judul">{hasil.length}</span> kontrak
            {kataKunci && <> untuk “{kataKunci}”</>}
            {hasil.length > 0 && (
              <>
                , total nilai <span className="font-semibold text-judul">{formatRupiahSingkat(totalNilai)}</span>
              </>
            )}
          </p>

          {hasil.length > 0 ? (
            <>
              {/* Layar lebar: tabel asli */}
              <table className="hidden w-full border-collapse text-left xl:table">
                <thead>
                  <tr className="text-[12px] font-semibold text-teks-lembut">
                    {JUDUL_KOLOM.map((k) => (
                      <th key={k.label} scope="col" className={`py-3 font-semibold ${k.kelas ?? 'px-4'}`}>
                        {k.label}
                      </th>
                    ))}
                    <th scope="col" className="py-3 pr-4 pl-2">
                      <span className="sr-only">Aksi</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {tampil.map((k) => (
                    <BarisKontrak key={k.id} kontrak={k} onHapus={setAkanDihapus} />
                  ))}
                </tbody>
              </table>

              {/* Di bawah 1280px: daftar bertumpuk */}
              <ul className="m-0 list-none p-0 xl:hidden">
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
    </>
  )
}

export default Kontrak
