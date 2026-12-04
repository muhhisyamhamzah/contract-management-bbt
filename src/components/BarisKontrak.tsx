// Satu baris tabel di halaman Kontrak (layar lebar, mulai 1024px; dulu 1280px, diturunkan 2 Des 2026). Susunan kolom mengikuti halaman daftar kontrak
// acuan (repo contract-management, 24 Nov 2026), karena tabel dan penempatannya lebih mudah dipahami:
// Kontrak (nama + nomor PKS) | Penyedia | Berakhir | Nilai | Sisa kontrak (teks + garis) | Status | Adendum | aksi.
//
// - Nama kontrak adalah tautan asli ke Detail (bisa dibuka dengan keyboard). Klik di bagian lain baris juga
//   membuka Detail, hanya sebagai kemudahan untuk tetikus.
// - Status kontrak (pil berwarna) dan status adendum (teks + ikon) sengaja di kolom berbeda (23 Nov 2026).
// - Tombol aksi: Ubah dan Hapus. Hapus selalu lewat dialog konfirmasi di halaman Kontrak.
// - (2 Des 2026) Kotak centang di kolom pertama untuk tindakan massal (Tandai selesai, Unduh Excel).
// - 1024–1279px: kolom Penyedia dan Sisa kontrak disembunyikan supaya tabel tidak bergeser ke samping.
//   Penyedia pindah ke bawah nama kontrak, sisa waktu pindah ke bawah tanggal berakhir.
// Layar lebih kecil memakai ItemDaftarKontrak.

import { Link, useNavigate } from 'react-router-dom'
import { formatRupiah, formatRupiahSingkat, formatTanggalSingkat } from '../lib/format'
import { hitungProgres, hitungStatus, TAMPILAN_STATUS, tampilkanStatusAdendum, teksSisaHari } from '../lib/status'
import type { Kontrak } from '../types/kontrak'
import BadgeStatus from './BadgeStatus'
import Ikon from './Ikon'
import StatusAdendum from './StatusAdendum'

type Props = {
  kontrak: Kontrak
  dipilih: boolean
  onPilih: (id: string) => void
  onHapus: (kontrak: Kontrak) => void
}

/** Tombol ikon di kolom aksi. Area klik 44px (impeccable polish, 25 Nov 2026; dulu 40px): tabel ini juga tampil
 * di laptop layar sentuh dan tablet mendatar mulai 1280px, jadi aturan 44px tetap berlaku. */
const KELAS_TOMBOL_IKON =
  'flex size-11 cursor-pointer items-center justify-center rounded-full border-none bg-transparent text-teks-lembut no-underline transition-[background-color,color] duration-150 motion-reduce:transition-none'

function BarisKontrak({ kontrak, dipilih, onPilih, onHapus }: Props) {
  const navigate = useNavigate()
  const status = hitungStatus(kontrak)
  const tampilan = TAMPILAN_STATUS[status]
  const progres = hitungProgres(kontrak)
  const jumlahAdendum = kontrak.dokumen.filter((d) => d.jenis === 'Adendum').length
  const alamatDetail = `/kontrak/${kontrak.id}`

  return (
    <tr
      onClick={() => navigate(alamatDetail)}
      // Baris yang dicentang tetap bersorot saat dilewati kursor (impeccable polish, 4 Des 2026): dulu hover:bg-latar
      // menimpa bg-lembut, sehingga baris terpilih tampak tidak terpilih tepat saat ditunjuk.
      className={`group cursor-pointer border-t border-garis-lembut transition-[background-color] duration-150 motion-reduce:transition-none ${
        dipilih ? 'bg-lembut' : 'hover:bg-latar'
      }`}
    >
      {/* Kotak centang: area klik 44px (label), klik tidak membuka Detail. */}
      <td className="w-0 py-1 pr-0 pl-3" onClick={(e) => e.stopPropagation()}>
        <label className="flex size-11 cursor-pointer items-center justify-center">
          <input
            type="checkbox"
            checked={dipilih}
            onChange={() => onPilih(kontrak.id)}
            aria-label={`Pilih ${kontrak.nama}`}
            className="size-[18px] cursor-pointer accent-aksi"
          />
        </label>
      </td>
      <td className="max-w-[300px] py-3.5 pr-4 pl-2 align-middle">
        <Link
          to={alamatDetail}
          onClick={(e) => e.stopPropagation()}
          className="block text-[14px] font-semibold text-judul no-underline group-hover:text-aksi hover:text-aksi"
        >
          {kontrak.nama}
        </Link>
        {/* Nomor PKS dan jumlah file dipisah jarak, tanpa titik tengah (DESIGN.md). Ikon dokumen sudah menjadi pemisah. */}
        <span className="mt-0.5 flex flex-wrap items-center gap-x-3 text-[12px] text-teks-lembut">
          {kontrak.nomorPks}
          <span className="inline-flex items-center gap-1">
            <Ikon nama="dokumen" ukuran={13} className="flex-none" />
            {kontrak.dokumen.length} file
          </span>
        </span>
        <span className="mt-0.5 block text-[12px] text-teks xl:hidden">{kontrak.penyedia}</span>
      </td>
      <td className="hidden max-w-[200px] px-4 py-3.5 text-[13px] text-teks xl:table-cell">{kontrak.penyedia}</td>
      <td className="px-4 py-3.5 whitespace-nowrap">
        <span className="block text-[13px] font-semibold text-judul">{formatTanggalSingkat(kontrak.tanggalBerakhir)}</span>
        <span className="hidden text-[12px] text-teks-lembut xl:block">mulai {formatTanggalSingkat(kontrak.tanggalMulai)}</span>
        <span className={`block text-[12px] font-semibold xl:hidden ${status === 'berjalan' ? 'text-teks-lembut' : tampilan.kelasTeks}`}>
          {teksSisaHari(kontrak)}
        </span>
      </td>
      <td className="px-4 py-3.5 text-center text-[14px] font-bold whitespace-nowrap text-judul" title={formatRupiah(kontrak.nilai)}>
        {formatRupiahSingkat(kontrak.nilai)}
      </td>
      <td className="hidden w-[150px] px-4 py-3.5 xl:table-cell">
        <span className={`mb-1.5 block text-[12px] font-semibold whitespace-nowrap ${status === 'berjalan' ? 'text-teks' : tampilan.kelasTeks}`}>
          {teksSisaHari(kontrak)}
        </span>
        {/* Garis masa kontrak: berapa persen masa kontrak sudah dilalui. Selalu bersama teks sisa waktu di atasnya. */}
        <span
          role="img"
          aria-label={`Masa kontrak sudah berjalan ${progres} persen`}
          className="block h-1.5 overflow-hidden rounded-full bg-garis-lembut"
        >
          <span className={`block h-full rounded-full ${tampilan.kelasBar}`} style={{ width: `${progres}%` }} />
        </span>
      </td>
      <td className="px-4 py-3.5">
        <BadgeStatus status={status} />
      </td>
      <td className="px-4 py-3.5">
        {tampilkanStatusAdendum(kontrak) ? (
          <StatusAdendum perpanjangan={kontrak.perpanjangan} />
        ) : (
          <span className="text-[13px] text-teks-lembut">
            <span aria-hidden="true">–</span>
            <span className="sr-only">Belum perlu diputuskan</span>
          </span>
        )}
        {jumlahAdendum > 0 && <span className="mt-0.5 block text-[12px] text-teks-lembut">{jumlahAdendum} adendum</span>}
      </td>
      <td className="py-3.5 pr-4 pl-2" onClick={(e) => e.stopPropagation()}>
        <span className="flex justify-end gap-0.5">
          <Link
            to={`/kontrak/${kontrak.id}/ubah`}
            aria-label={`Ubah ${kontrak.nama}`}
            title="Ubah"
            className={`${KELAS_TOMBOL_IKON} hover:bg-lembut hover:text-judul`}
          >
            <Ikon nama="pensil" ukuran={17} />
          </Link>
          <button
            type="button"
            onClick={() => onHapus(kontrak)}
            aria-label={`Hapus ${kontrak.nama}`}
            title="Hapus"
            className={`${KELAS_TOMBOL_IKON} hover:bg-hapus-latar hover:text-hapus-teks`}
          >
            <Ikon nama="sampah" ukuran={17} />
          </button>
        </span>
      </td>
    </tr>
  )
}

export default BarisKontrak
