// Pilihan dokumen kontrak di Detail (impeccable polish, 1 Des 2026). Tetap berbentuk dropdown bernomor dari dokumen
// paling lama (keputusan Hisyam 18 Nov 2026), tapi tidak lagi memakai <select>: daftar bawaan macOS/Windows besar,
// abu-abu, dan tidak bisa diberi gaya. Polanya disclosure seperti MenuDropdown (tombol + daftar tombol biasa), jadi
// Tab, Enter, dan pembaca layar bekerja seperti biasa. Tambahan: panah atas/bawah, Home, dan End berpindah pilihan;
// Escape dan klik di luar menutup panel (usePopover).

import { useEffect, useId, useRef, type KeyboardEvent } from 'react'
import { formatTanggalSingkat } from '../lib/format'
import { usePopover } from '../lib/popover'
import type { Dokumen } from '../types/kontrak'
import Ikon from './Ikon'

export type PilihanDokumen = { dokumen: Dokumen; nomor: number; sebutan: string }

type Props = {
  pilihan: PilihanDokumen[]
  terpilihId?: string
  onPilih: (id: string) => void
}

function Keterangan({ p }: { p: PilihanDokumen }) {
  return (
    <span className="block text-[13px] font-normal text-teks-lembut">
      {p.sebutan}, {formatTanggalSingkat(p.dokumen.tanggal)}
    </span>
  )
}

function PilihDokumen({ pilihan, terpilihId, onPilih }: Props) {
  const { terbuka, setTerbuka, wadah, tombol } = usePopover()
  const id = useId()
  const daftar = useRef<HTMLUListElement>(null)
  const terpilih = pilihan.find((p) => p.dokumen.id === terpilihId) ?? pilihan.at(-1)

  // Saat dibuka, fokus langsung ke dokumen yang sedang dipilih.
  useEffect(() => {
    if (terbuka) daftar.current?.querySelector<HTMLButtonElement>('[aria-current="true"]')?.focus()
  }, [terbuka])

  function pilih(dokumenId: string) {
    setTerbuka(false)
    tombol.current?.focus()
    onPilih(dokumenId)
  }

  function pindahFokus(e: KeyboardEvent<HTMLUListElement>) {
    const tombolDaftar = [...(daftar.current?.querySelectorAll<HTMLButtonElement>('button') ?? [])]
    const sekarang = tombolDaftar.indexOf(document.activeElement as HTMLButtonElement)
    const tujuan = {
      ArrowDown: Math.min(sekarang + 1, tombolDaftar.length - 1),
      ArrowUp: Math.max(sekarang - 1, 0),
      Home: 0,
      End: tombolDaftar.length - 1,
    }[e.key]
    if (tujuan === undefined) return
    e.preventDefault()
    tombolDaftar[tujuan]?.focus()
  }

  if (!terpilih) return null

  return (
    <div ref={wadah} className="relative flex flex-col gap-1.5">
      <span id={`${id}-label`} className="text-[13px] font-semibold text-judul">
        Dokumen kontrak{' '}
        <span className="font-normal text-teks-lembut">({pilihan.length} file, urut dari yang paling lama)</span>
      </span>
      <button
        ref={tombol}
        type="button"
        aria-expanded={terbuka}
        aria-controls={`${id}-panel`}
        aria-labelledby={`${id}-label ${id}-isi`}
        onClick={() => setTerbuka(!terbuka)}
        className="flex min-h-14 w-full min-w-0 cursor-pointer items-center gap-3 rounded-xl border border-garis-input bg-white py-2 pr-3.5 pl-2.5 text-left text-teks hover:bg-latar"
      >
        <span
          aria-hidden="true"
          className="flex size-8 flex-none items-center justify-center rounded-lg bg-lembut text-[13px] font-bold text-judul"
        >
          {terpilih.nomor}
        </span>
        <span id={`${id}-isi`} className="min-w-0 flex-1">
          {/* Kotak nomor hanya visual; urutan dibacakan lewat teks ini (impeccable harden, 1 Des 2026). */}
          <span className="sr-only">
            Dokumen {terpilih.nomor} dari {pilihan.length}:{' '}
          </span>
          <span className="block truncate text-[14px] font-semibold text-judul">{terpilih.dokumen.nama}</span>
          <Keterangan p={terpilih} />
        </span>
        <Ikon
          nama="bawah"
          ukuran={18}
          tebal={2.5}
          className={`flex-none text-teks-lembut motion-safe:transition-transform motion-reduce:transition-none ${terbuka ? 'rotate-180' : ''}`}
        />
      </button>

      {terbuka && (
        <ul
          ref={daftar}
          id={`${id}-panel`}
          aria-labelledby={`${id}-label`}
          onKeyDown={pindahFokus}
          className="absolute top-[calc(100%+6px)] right-0 left-0 z-30 m-0 flex max-h-80 list-none flex-col gap-0.5 overflow-y-auto overscroll-contain rounded-2xl border border-garis bg-white p-1.5 shadow-menu"
        >
          {pilihan.map((p) => {
            const aktif = p.dokumen.id === terpilih.dokumen.id
            return (
              <li key={p.dokumen.id}>
                <button
                  type="button"
                  aria-current={aktif}
                  onClick={() => pilih(p.dokumen.id)}
                  className={`flex min-h-14 w-full cursor-pointer items-center gap-3 rounded-xl border-none px-2.5 py-2 text-left focus-visible:outline-offset-[-2px] ${
                    aktif ? 'bg-lembut' : 'bg-white hover:bg-latar'
                  }`}
                >
                  <span
                    aria-hidden="true"
                    className={`flex size-8 flex-none items-center justify-center rounded-lg text-[13px] font-bold ${
                      aktif ? 'bg-white text-judul' : 'bg-latar text-teks-lembut'
                    }`}
                  >
                    {p.nomor}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="sr-only">{p.nomor}. </span>
                    <span className="block truncate text-[14px] font-semibold text-judul">{p.dokumen.nama}</span>
                    <Keterangan p={p} />
                  </span>
                  {aktif && <Ikon nama="centang" ukuran={18} tebal={2.5} className="flex-none text-aksi" />}
                </button>
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}

export default PilihDokumen
