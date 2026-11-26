// Jendela konfirmasi sebelum aksi penting: simpan, tandai selesai, hapus, nonaktifkan akun, keluar.
// Memakai elemen <dialog> bawaan browser: fokus otomatis terkunci di dalam dialog,
// dan tombol Escape menutupnya (dianggap Batal).

import { useEffect, useId, useRef, type ReactNode } from 'react'
import TombolProses from './TombolProses'

type Props = {
  terbuka: boolean
  judul: string
  pesan?: ReactNode
  /** Isi tambahan di bawah pesan, misalnya kotak isian keterangan atau ringkasan. */
  children?: ReactNode
  /** Teks tombol konfirmasi, misalnya "Hapus". */
  labelKonfirmasi: string
  /** Teks tombol batal. Bawaan "Batal". */
  labelBatal?: string
  /** true kalau aksinya berbahaya (menghapus): tombol konfirmasi merah. */
  bahaya?: boolean
  /** Tombol konfirmasi dimatikan, misalnya selama keterangan wajib belum diisi. */
  konfirmasiNonaktif?: boolean
  /** Dialog lebih lebar, untuk ringkasan. */
  lebar?: boolean
  /** Tanpa tombol Batal (dialog informasi, misalnya kartu kata sandi sementara). */
  tanpaBatal?: boolean
  /**
   * Sedang menunggu server: klik kedua tombol dan Escape diabaikan, tombol konfirmasi berteks "Menyimpan…" (dibacakan).
   * Tombol tidak dibuat disabled supaya fokus tetap di dalam dialog (lihat TombolProses).
   */
  memproses?: boolean
  /** Teks tombol konfirmasi selama memproses. Bawaan "Menyimpan…". */
  labelMemproses?: string
  onKonfirmasi: () => void
  onBatal: () => void
}

function DialogKonfirmasi({
  terbuka,
  judul,
  pesan,
  children,
  labelKonfirmasi,
  labelBatal = 'Batal',
  bahaya = false,
  konfirmasiNonaktif = false,
  lebar = false,
  tanpaBatal = false,
  memproses = false,
  labelMemproses = 'Menyimpan…',
  onKonfirmasi,
  onBatal,
}: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const id = useId()

  // Elemen yang fokus saat dialog dibuka (biasanya tombol pemicunya).
  const pemicu = useRef<Element | null>(null)

  // Buka atau tutup <dialog> mengikuti nilai "terbuka".
  useEffect(() => {
    const el = dialog.current
    if (!el) return
    if (terbuka && !el.open) {
      pemicu.current = document.activeElement
      el.showModal()
    }
    if (!terbuka && el.open) {
      el.close()
      // Browser mengembalikan fokus ke pemicu. Tapi pemicu bisa sudah hilang (misalnya "Tandai selesai" berganti
      // "Buka kembali" setelah berhasil), sehingga fokus jatuh ke <body> dan pengguna keyboard mulai lagi dari atas
      // halaman (temuan harden 26 Nov 2026). Cadangannya: judul halaman, sama dengan tautan "Lewati ke konten".
      requestAnimationFrame(() => {
        // Fokus yang masih tertinggal di tombol dialog yang sudah tertutup juga dianggap hilang.
        const aktif = document.activeElement
        if (aktif && aktif !== document.body && !el.contains(aktif)) return
        const p = pemicu.current
        // Pemicu dari menu titik tiga sudah tertutup saat dialog dibuka, sehingga yang tercatat <body>: lewati.
        const tujuan = p instanceof HTMLElement && p !== document.body && p.isConnected ? p : null
        if (tujuan) return tujuan.focus()
        const judul = document.querySelector<HTMLElement>('h1')
        if (!judul) return
        judul.setAttribute('tabindex', '-1')
        judul.focus()
      })
    }
  }, [terbuka])

  return (
    <dialog
      ref={dialog}
      aria-labelledby={`${id}-judul`}
      aria-describedby={pesan ? `${id}-pesan` : undefined}
      // Escape atau tombol kembali di HP: dianggap Batal.
      onCancel={(event) => {
        event.preventDefault()
        if (!memproses) onBatal()
      }}
      className={`m-auto w-[calc(100%-32px)] rounded-3xl border-none bg-white p-6 text-teks shadow-toast backdrop:bg-galaxy-900/55 ${
        lebar ? 'max-w-[520px]' : 'max-w-[420px]'
      }`}
    >
      <h2 id={`${id}-judul`} className="m-0 text-[20px] text-judul">
        {judul}
      </h2>
      {pesan && (
        <p id={`${id}-pesan`} className="m-0 mt-2 text-[14px] leading-normal text-teks-lembut">
          {pesan}
        </p>
      )}
      {children && <div className="mt-4">{children}</div>}
      <div className={`mt-6 grid gap-2.5 ${tanpaBatal ? 'grid-cols-1' : 'grid-cols-2'}`}>
        {!tanpaBatal && (
          <button
            type="button"
            onClick={() => {
              if (!memproses) onBatal()
            }}
            aria-disabled={memproses || undefined}
            className="h-12 cursor-pointer rounded-full border border-garis-input bg-white font-semibold text-judul aria-disabled:cursor-wait aria-disabled:opacity-60"
          >
            {labelBatal}
          </button>
        )}
        <TombolProses
          type="button"
          onClick={onKonfirmasi}
          disabled={konfirmasiNonaktif}
          sibuk={memproses}
          labelSibuk={labelMemproses}
          className={`h-12 cursor-pointer rounded-full border-none font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50 ${
            bahaya ? 'bg-hapus' : 'bg-galaxy-900 hover:bg-aksi aria-disabled:hover:bg-galaxy-900'
          }`}
        >
          {labelKonfirmasi}
        </TombolProses>
      </div>
    </dialog>
  )
}

export default DialogKonfirmasi
