// Tombol yang menunggu server (Simpan, Masuk, Unggah, Hapus di dialog). Selama menunggu, tombol TIDAK diberi
// `disabled`: tombol disabled kehilangan fokus, sehingga pengguna keyboard dan pembaca layar terlempar ke awal
// halaman atau keluar dari dialog (WCAG 2.4.3, temuan audit 26 Nov 2026). Sebagai gantinya tombol diberi
// aria-disabled dan klik diabaikan. Teks sibuk (misalnya "Menyimpan…") juga dibacakan lewat wilayah status
// yang selalu terpasang, karena pergantian teks tombol saja tidak diumumkan (WCAG 4.1.3).
//
// Penanganan kirim (submit) tetap harus menolak kiriman kedua sendiri (if (menyimpan) return), karena Enter di
// kotak isian mengirim formulir tanpa melewati tombol.

import type { ButtonHTMLAttributes, ReactNode } from 'react'

type Props = Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'children'> & {
  sibuk: boolean
  /** Teks tombol selama sibuk, juga dibacakan pembaca layar. */
  labelSibuk: string
  children: ReactNode
}

function TombolProses({ sibuk, labelSibuk, children, onClick, className = '', ...lain }: Props) {
  return (
    <>
      <button
        {...lain}
        aria-disabled={sibuk || undefined}
        onClick={(e) => {
          if (sibuk) {
            e.preventDefault()
            return
          }
          onClick?.(e)
        }}
        className={`${className} aria-disabled:cursor-wait aria-disabled:opacity-60`}
      >
        {sibuk ? labelSibuk : children}
      </button>
      <span role="status" className="sr-only">
        {sibuk ? labelSibuk : ''}
      </span>
    </>
  )
}

export default TombolProses
