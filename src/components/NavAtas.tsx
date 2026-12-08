// Navigasi atas: pil putih yang ikut turun saat di-scroll (arah "Kavling", DESIGN.md).
// Isi: logo BBT + nama aplikasi, menu (Beranda, Kontrak, Admin khusus admin),
// Profil (23 Nov 2026: langsung ke halaman Profil, tanpa dropdown menu akun), lonceng notifikasi, avatar,
// dan tombol "Tambah kontrak" (desktop, kecuali di halaman form).
// Logo duduk langsung di atas putih, warnanya tidak diubah.
// Menu Rekap dan Ubah data digabung ke Kontrak (18 Nov 2026): satu daftar kontrak, mengubah data lewat halaman Detail.
// Di desktop satu baris. Tablet dan laptop kecil (768–1279px): menu di baris kedua dalam pil.
// HP (di bawah 768px, 8 Des 2026): menu burger. Pil hanya berisi logo, lonceng, dan tombol menu; daftar menu dan
// "Tambah kontrak" terbuka di bawahnya. Tertutup saat menu dipilih, pindah halaman, Escape, atau klik di luar.
// HP sempit (di bawah 390px): nama aplikasi dua baris (Contract / Management), supaya lonceng dan tombol menu tetap muat.
// Tidak ada sidebar (supaya berbeda dari Sismon).

import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { usePengguna, useData } from '../lib/data'
import { inisial } from '../lib/format'
import { perluPerhatian } from '../lib/status'
import { KELAS_TOMBOL_UTAMA } from '../lib/tataLetak'
import Ikon from './Ikon'
import PanelNotifikasi from './PanelNotifikasi'

function kelasMenu({ isActive }: { isActive: boolean }) {
  return `flex min-h-11 items-center justify-center gap-1.5 rounded-full px-1 text-[13px] whitespace-nowrap no-underline transition-[background-color,color] duration-150 motion-reduce:transition-none md:text-[14px] xl:px-3 ${
    isActive
      ? 'bg-lembut font-bold text-galaxy-900 hover:text-galaxy-900'
      : 'font-medium text-teks hover:bg-latar hover:text-galaxy-900'
  }`
}

/** Menu di panel burger (HP): satu baris penuh per menu, rata kiri. */
function kelasMenuHp({ isActive }: { isActive: boolean }) {
  return `flex min-h-12 items-center gap-2 rounded-2xl px-4 text-[15px] no-underline transition-[background-color,color] duration-150 motion-reduce:transition-none ${
    isActive
      ? 'bg-lembut font-bold text-galaxy-900 hover:text-galaxy-900'
      : 'font-medium text-teks hover:bg-latar hover:text-galaxy-900'
  }`
}

/** Bulatan angka kecil di samping nama menu. */
function Jumlah({ angka }: { angka: number }) {
  if (angka <= 0) return null
  return (
    <span
      aria-hidden="true"
      className="flex h-[18px] min-w-[18px] items-center justify-center rounded-full bg-logo-emas px-1.5 text-[11px] font-bold text-galaxy-900"
    >
      {angka}
    </span>
  )
}

/**
 * Halaman form (Tambah kontrak, Ubah kontrak, Catat adendum) tidak menampilkan tombol Tambah kontrak
 * (satu tombol utama per layar).
 */
function halamanForm(path: string): boolean {
  return path === '/tambah' || path.endsWith('/ubah') || path.endsWith('/adendum')
}

function NavAtas() {
  const pengguna = usePengguna()
  const { kontrak } = useData()
  const { pathname } = useLocation()

  const jumlahKontrak = kontrak.filter((k) => perluPerhatian(k)).length

  // Menu burger (HP). Disimpan sebagai alamat saat dibuka, jadi otomatis tertutup begitu halaman berganti
  // (termasuk tombol Kembali browser) tanpa efek tambahan.
  const [bukaDi, setBukaDi] = useState<string | null>(null)
  const terbuka = bukaDi === pathname
  const tutup = () => setBukaDi(null)
  const panelMenu = useRef<HTMLDivElement>(null)
  const tombolMenu = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (!terbuka) return
    const tekanTombol = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return
      setBukaDi(null)
      tombolMenu.current?.focus()
    }
    // Menutup juga saat lonceng atau logo diketuk, supaya panel notifikasi tidak menumpuk di atas menu.
    const klikLuar = (e: PointerEvent) => {
      const sasaran = e.target as Node
      if (!panelMenu.current?.contains(sasaran) && !tombolMenu.current?.contains(sasaran)) setBukaDi(null)
    }
    document.addEventListener('keydown', tekanTombol)
    document.addEventListener('pointerdown', klikLuar)
    return () => {
      document.removeEventListener('keydown', tekanTombol)
      document.removeEventListener('pointerdown', klikLuar)
    }
  }, [terbuka])

  /** Daftar menu. `hp` = panel burger: baris penuh, dan memilih menu menutup panel. */
  const daftarMenu = (hp: boolean) => {
    const kelas = hp ? kelasMenuHp : kelasMenu
    const pilih = hp ? tutup : undefined
    return (
      <>
        <NavLink to="/" end className={kelas} onClick={pilih}>
          Beranda
        </NavLink>
        {/* Tanpa `end`: menu Kontrak tetap tersorot di halaman Detail, Ubah, dan Catat adendum. */}
        <NavLink to="/kontrak" className={kelas} onClick={pilih} aria-label={`Kontrak, ${jumlahKontrak} perlu perhatian`}>
          Kontrak
          <Jumlah angka={jumlahKontrak} />
        </NavLink>
        {pengguna.peran === 'admin' && (
          <NavLink to="/admin" className={kelas} onClick={pilih}>
            Admin
          </NavLink>
        )}
        <NavLink to="/profil" className={kelas} onClick={pilih}>
          Profil
        </NavLink>
      </>
    )
  }

  return (
    <nav
      aria-label="Navigasi utama"
      className="relative z-20 rounded-[20px] border border-garis bg-white py-2 pr-1.5 pl-3 shadow-pil md:rounded-[22px] md:pr-2 md:pl-5"
    >
      <div className="flex min-h-12 items-center gap-2 md:gap-3 xl:gap-5">
        <Link to="/" className="flex min-h-11 min-w-0 flex-initial items-center gap-2 text-judul no-underline hover:text-judul md:gap-3">
          <img
            src="/logo-bbt.png"
            alt="Badan Bank Tanah"
            width={1160}
            height={464}
            className="block h-[26px] w-auto flex-none md:h-10"
          />
          <span className="min-w-0 border-l border-garis pl-2 text-[13px] leading-[1.15] font-extrabold tracking-[-0.02em] min-[390px]:whitespace-nowrap md:pl-3 md:text-[17px]">
            Contract Management
          </span>
          <span className="sr-only">, ke Beranda</span>
        </Link>

        <div className="mx-auto hidden items-center gap-0.5 xl:flex">{daftarMenu(false)}</div>

        <div className="ml-auto flex flex-none items-center gap-0.5 md:gap-1 xl:ml-0">
          <PanelNotifikasi />
          {/* Avatar: jalan pintas ke Profil untuk mouse dan sentuh. Keyboard dan pembaca layar memakai menu "Profil",
              jadi avatar tidak menjadi tautan ganda di urutan Tab. */}
          <Link
            to="/profil"
            tabIndex={-1}
            aria-hidden="true"
            title={`Profil ${pengguna.nama}`}
            className="flex size-11 items-center justify-center rounded-full no-underline max-md:hidden"
          >
            <span className="flex size-10 items-center justify-center rounded-full bg-lembut text-[13px] font-bold text-galaxy-900 transition-[background-color] duration-150 hover:bg-garis motion-reduce:transition-none">
              {inisial(pengguna.nama)}
            </span>
          </Link>
          {!halamanForm(pathname) && (
            <Link to="/tambah" className={`${KELAS_TOMBOL_UTAMA} ml-1.5 max-md:hidden`}>
              <Ikon nama="tambah" ukuran={18} tebal={2.5} />
              Tambah kontrak
            </Link>
          )}
          {/* Tombol menu burger, hanya di HP. Angka kontrak yang perlu perhatian ikut tampil supaya tidak tersembunyi. */}
          <button
            ref={tombolMenu}
            type="button"
            aria-expanded={terbuka}
            aria-controls="menu-hp"
            aria-label={terbuka ? 'Tutup menu' : `Buka menu${jumlahKontrak > 0 ? `, ${jumlahKontrak} kontrak perlu perhatian` : ''}`}
            onClick={() => setBukaDi(terbuka ? null : pathname)}
            className="relative flex size-11 cursor-pointer items-center justify-center rounded-full border-none bg-transparent text-galaxy-900 hover:bg-latar md:hidden"
          >
            <Ikon nama={terbuka ? 'tutup' : 'menu'} ukuran={22} />
            {!terbuka && jumlahKontrak > 0 && (
              <span aria-hidden="true" className="absolute top-2 right-1.5 size-2.5 rounded-full border-2 border-white bg-logo-emas" />
            )}
          </button>
        </div>
      </div>

      {/* Tablet dan laptop kecil: satu baris kedua di dalam pil, lebar kolom sama (3 atau 4 menu) */}
      <div className="mt-1 hidden auto-cols-fr grid-flow-col gap-1 md:grid xl:hidden">{daftarMenu(false)}</div>

      {/* HP: panel menu burger di dalam pil */}
      {terbuka && (
        <div ref={panelMenu} id="menu-hp" className="mt-1.5 flex flex-col gap-1 border-t border-garis-lembut pt-2 pb-1 md:hidden">
          {daftarMenu(true)}
          {!halamanForm(pathname) && (
            <Link to="/tambah" onClick={tutup} className={`${KELAS_TOMBOL_UTAMA} mt-1.5 w-full`}>
              <Ikon nama="tambah" ukuran={18} tebal={2.5} />
              Tambah kontrak
            </Link>
          )}
        </div>
      )}
    </nav>
  )
}

export default NavAtas
