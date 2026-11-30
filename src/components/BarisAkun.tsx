// Satu baris di daftar akun (halaman Admin): inisial, nama, jabatan, email, status, Reset sandi, dan menu.
// Akun nonaktif menampilkan kapan, oleh siapa, dan alasannya dinonaktifkan (Hisyam 19 Nov 2026).
// Menu akun nonaktif: Aktifkan akun atau Hapus akun (permanen). Akun aktif harus dinonaktifkan dulu.

import { alamatPengingat } from '../lib/akun'
import { formatWaktu, inisial } from '../lib/format'
import type { Akun } from '../types/kontrak'
import MenuDropdown from './MenuDropdown'
import Ikon from './Ikon'

type Props = {
  akun: Akun
  /** true kalau ini akun admin yang sedang masuk (tidak boleh menonaktifkan diri sendiri). */
  diriSendiri: boolean
  /** true selagi akun nonaktif ini sedang diaktifkan lagi di server. */
  mengaktifkan?: boolean
  onResetSandi: () => void
  onUbahAktif: () => void
  /** Hanya dipanggil untuk akun nonaktif. */
  onHapus: () => void
  onAturEmail: () => void
}

function BarisAkun({ akun, diriSendiri, mengaktifkan = false, onResetSandi, onUbahAktif, onHapus, onAturEmail }: Props) {
  const admin = akun.peran === 'admin'

  return (
    <li className="flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-garis-lembut py-4 last:border-b-0">
      <span
        aria-hidden="true"
        className={`flex size-11 flex-none items-center justify-center rounded-full text-[14px] font-bold ${
          admin ? 'bg-galaxy-900 text-logo-emas' : 'bg-lembut text-aksi'
        }`}
      >
        {inisial(akun.nama)}
      </span>
      <span className="flex min-w-0 flex-1 flex-col gap-0.5">
        <span className="font-semibold text-judul">
          {akun.nama}
          {diriSendiri && <span className="font-normal text-teks-lembut"> (Anda)</span>}
        </span>
        <span className="text-[13px] text-teks-lembut">{akun.jabatan}</span>
        <span className="text-[13px] break-all text-teks-lembut">{akun.email}</span>
        {akun.aktif && (
          <span className="flex items-start gap-1.5 text-[13px] text-teks-lembut">
            <Ikon nama="email" ukuran={14} className="mt-0.5 flex-none" />
            <span className="break-all">
              Pengingat ke {akun.emailNotifikasi ? alamatPengingat(akun) : 'email kantor'}
            </span>
          </span>
        )}
        {!akun.aktif && akun.nonaktif && (
          <span className="mt-1.5 flex flex-col gap-0.5 rounded-xl bg-latar px-3 py-2 text-[13px]">
            <span className="text-teks">
              <span className="font-semibold text-judul">Alasan:</span> {akun.nonaktif.alasan}
              {akun.nonaktif.keterangan && <> ({akun.nonaktif.keterangan})</>}
            </span>
            <span className="text-teks-lembut">
              Dinonaktifkan {formatWaktu(akun.nonaktif.waktu)} oleh {akun.nonaktif.oleh}
            </span>
          </span>
        )}
      </span>

      <span className="flex flex-none items-center gap-2 max-sm:w-full max-sm:pl-15">
        {/* aria-live: perubahan Nonaktif → Mengaktifkan… → Aktif dibacakan pembaca layar. */}
        <span
          aria-live="polite"
          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[12px] font-semibold ${
            akun.aktif ? 'bg-berjalan-latar text-berjalan-teks' : 'bg-selesai-latar text-selesai-teks'
          }`}
        >
          <span aria-hidden="true" className={`size-1.5 rounded-full ${akun.aktif ? 'bg-berjalan' : 'bg-selesai'}`} />
          {akun.aktif ? 'Aktif' : mengaktifkan ? 'Mengaktifkan…' : 'Nonaktif'}
        </span>
        <button
          type="button"
          onClick={onResetSandi}
          className="flex min-h-11 cursor-pointer items-center gap-1.5 rounded-full border-none bg-transparent px-3 text-[13px] font-semibold whitespace-nowrap text-aksi hover:bg-lembut"
        >
          <Ikon nama="kunci" ukuran={15} />
          Reset sandi<span className="sr-only"> {akun.nama}</span>
        </button>
        <MenuDropdown
            labelTombol={`Menu akun ${akun.nama}`}
            isiTombol={<Ikon nama="titikTiga" ukuran={20} />}
            kelasTombol="flex size-11 cursor-pointer items-center justify-center rounded-full border-none bg-transparent text-teks-lembut hover:bg-latar hover:text-judul"
            lebar={200}
            item={
              diriSendiri
                ? [{ label: 'Atur email pengingat', onPilih: onAturEmail }]
                : akun.aktif
                ? [
                    { label: 'Atur email pengingat', onPilih: onAturEmail },
                    { label: 'Nonaktifkan akun', bahaya: true, onPilih: onUbahAktif },
                  ]
                : [
                    { label: 'Aktifkan akun', onPilih: onUbahAktif },
                    { label: 'Hapus akun', bahaya: true, onPilih: onHapus },
                  ]
            }
          />
      </span>
    </li>
  )
}

export default BarisAkun
