// Dialog "Contoh email pengingat" (halaman Profil, 21 Nov 2026): menguji isi pengingat sebelum backend ada.
// Menampilkan email yang akan diterima akun ini: tujuan (email kantor, ditambah email pengingat kalau diisi), subjek, dan daftar
// kontrak yang sama dengan isi lonceng. Tampilannya meniru email HTML dari backend (9 Des 2026); dialog ini tidak mengirim email.

import { Link } from 'react-router-dom'
import BadgeStatus from './BadgeStatus'
import DialogKonfirmasi from './DialogKonfirmasi'
import { alamatPengingat } from '../lib/akun'
import { useData } from '../lib/data'
import { formatTanggal } from '../lib/format'
import { NAMA_APLIKASI } from '../lib/judulHalaman'
import { susunNotifikasi } from '../lib/notifikasi'
import type { Akun } from '../types/kontrak'

type Props = {
  /** Akun penerima. null = dialog tertutup. */
  akun: Akun | null
  onTutup: () => void
}

function DialogContohEmail({ akun, onTutup }: Props) {
  const { kontrak } = useData()
  if (!akun) return null

  const daftar = susunNotifikasi(kontrak)
  const subjek =
    daftar.length > 0 ? `Pengingat kontrak: ${daftar.length} kontrak perlu diurus` : 'Pengingat kontrak: tidak ada yang perlu diurus'

  return (
    <DialogKonfirmasi
      terbuka
      lebar
      judul="Contoh email pengingat"
      pesan="Begini email yang diterima saat pengingat 3, 2, atau 1 bulan keluar. Isinya sama dengan lonceng notifikasi hari ini."
      labelKonfirmasi="Tutup"
      tanpaBatal
      onKonfirmasi={onTutup}
      onBatal={onTutup}
    >
      <div className="flex flex-col rounded-2xl border border-garis">
        <dl className="m-0 flex flex-col gap-1.5 border-b border-garis-lembut px-4 py-3 text-[13px]">
          {[
            ['Dari', NAMA_APLIKASI],
            ['Kepada', alamatPengingat(akun)],
            ['Subjek', subjek],
          ].map(([label, isi]) => (
            <div key={label} className="flex gap-3">
              <dt className="w-14 flex-none text-teks-lembut">{label}</dt>
              <dd className="m-0 min-w-0 font-semibold break-words text-judul">{isi}</dd>
            </div>
          ))}
        </dl>
        {/* Isi email: sama dengan versi HTML dari backend (susun_email_html, 9 Des 2026). */}
        <div className="flex flex-col bg-latar p-3 sm:p-4">
          <div className="flex flex-col rounded-xl border border-garis bg-white">
            <div className="border-b border-garis-lembut px-4 py-3">
              <img src="/logo-bbt.png" alt="Badan Bank Tanah" width={120} height={48} className="block h-12 w-[120px]" />
            </div>
            <div className="flex flex-col gap-3 px-4 py-4 text-[14px] text-teks">
              <p className="m-0 text-[20px] font-bold text-judul">Pengingat kontrak</p>
              <p className="m-0">Halo {akun.nama},</p>
              {daftar.length > 0 ? (
                <>
                  <p className="m-0">
                    Ada <strong>{daftar.length} kontrak perlu diurus</strong>. Kontrak berikut perlu diperpanjang,
                    diadendum, atau ditandai selesai:
                  </p>
                  <ul className="m-0 flex list-none flex-col gap-2.5 p-0">
                    {daftar.map((n) => (
                      <li key={n.id} className="flex flex-col items-start gap-1.5 rounded-xl border border-garis px-3.5 py-3">
                        <BadgeStatus status={n.jenis === 'lewat' ? 'lewat' : 'segera'}>{n.judul}</BadgeStatus>
                        <span className="text-teks">{n.isi}</span>
                        <span className="text-[13px] text-teks-lembut">
                          {n.jenis === 'lewat' ? 'Berakhir' : 'Tanggal pengingat'}: {formatTanggal(n.tanggal)}
                        </span>
                        <Link
                          to={`/kontrak/${n.kontrakId}`}
                          onClick={onTutup}
                          className="font-semibold text-aksi hover:text-aksi-tua"
                        >
                          Lihat detail kontrak →
                        </Link>
                      </li>
                    ))}
                  </ul>
                </>
              ) : (
                <p className="m-0">Belum ada kontrak yang perlu diurus.</p>
              )}
              <p className="m-0 text-teks-lembut">Masuk dengan email kantor untuk melihat rinciannya.</p>
              <Link
                to="/"
                onClick={onTutup}
                className="self-start rounded-lg bg-aksi px-4 py-2.5 font-bold text-white hover:bg-aksi-tua"
              >
                Buka {NAMA_APLIKASI}
              </Link>
            </div>
          </div>
          <p className="m-0 mt-3 text-center text-[12px] text-teks-lembut">
            Email ini dikirim otomatis oleh {NAMA_APLIKASI}. Mohon tidak membalas email ini.
          </p>
        </div>
      </div>
      <p className="m-0 mt-3 flex items-start gap-2 rounded-xl bg-latar px-3.5 py-2.5 text-[13px] text-teks-lembut">
        Email sungguhan dikirim otomatis setiap hari kerja pukul 08.30, kalau ada kontrak yang 3, 2, atau 1 bulan lagi
        habis.
      </p>
    </DialogKonfirmasi>
  )
}

export default DialogContohEmail
