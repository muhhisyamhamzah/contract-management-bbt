// Pilihan pendek (2–6 pilihan) yang semuanya langsung terlihat, sebagai ganti dropdown (impeccable polish,
// 1 Des 2026). Daftar dropdown bawaan macOS/Windows abu-abu dan tidak bisa diberi gaya, dan untuk pilihan sedikit
// pengguna tetap harus membuka menu dulu untuk tahu isinya. Gayanya sama dengan PilihanPerpanjangan (form ubah
// kontrak): kartu bergaris, radio bawaan browser berwarna aksi, dan latar biru muda untuk yang dipilih.
// Radio bawaan dipakai supaya panah kiri/kanan, Spasi, dan pembaca layar bekerja seperti biasa.

import { useId } from 'react'

export type ButirPilihan<T extends string> = { nilai: T; label: string; keterangan?: string }

type Props<T extends string> = {
  /** Judul grup yang terlihat (legend), misalnya "Jenis dokumen". */
  judul: string
  pilihan: ButirPilihan<T>[]
  /** Nilai terpilih. String kosong = belum ada yang dipilih. */
  nilai: T | ''
  onUbah: (nilai: T) => void
  wajib?: boolean
  /** Teks petunjuk di bawah pilihan (juga dibacakan sebagai keterangan grup). */
  petunjuk?: string
  /** Dua kolom di layar lebar, untuk pilihan berlabel pendek tanpa keterangan. */
  duaKolom?: boolean
  /** Id radio pertama, supaya fokus bisa dipindah ke grup ini saat isian salah. */
  idPertama?: string
}

function PilihanRadio<T extends string>({ judul, pilihan, nilai, onUbah, wajib = false, petunjuk, duaKolom = false, idPertama }: Props<T>) {
  const id = useId()
  const idPetunjuk = petunjuk ? `${id}-petunjuk` : undefined
  return (
    // role radiogroup: aria-required hanya dibacakan pada grup radio, bukan pada fieldset biasa (impeccable harden).
    <fieldset
      role="radiogroup"
      aria-describedby={idPetunjuk}
      aria-required={wajib || undefined}
      className="m-0 flex min-w-0 flex-col gap-1.5 border-0 p-0">
      <legend className="mb-1.5 p-0 text-[13px] font-semibold text-judul">
        {judul}
        {wajib && (
          <span className="text-hapus-teks" aria-hidden="true">
            {' '}
            *
          </span>
        )}
      </legend>
      <div className={`grid gap-2 ${duaKolom ? 'sm:grid-cols-2' : ''}`}>
        {pilihan.map((p, i) => {
          const dipilih = p.nilai === nilai
          return (
            <label
              key={p.nilai}
              className={`flex min-h-12 cursor-pointer items-center gap-3.5 rounded-xl border px-4 py-2.5 transition-[background-color,border-color] duration-150 motion-reduce:transition-none ${
                dipilih ? 'border-aksi bg-lembut' : 'border-garis-input bg-white hover:bg-latar'
              }`}
            >
              <input
                id={i === 0 ? idPertama : undefined}
                type="radio"
                name={id}
                value={p.nilai}
                checked={dipilih}
                onChange={() => onUbah(p.nilai)}
                className="size-5 flex-none cursor-pointer accent-aksi"
              />
              <span className="flex min-w-0 flex-col">
                <span className="font-semibold break-words text-judul">{p.label}</span>
                {p.keterangan && <span className="text-[13px] text-teks-lembut">{p.keterangan}</span>}
              </span>
            </label>
          )
        })}
      </div>
      {petunjuk && (
        <span id={idPetunjuk} className="text-[12px] text-teks-lembut">
          {petunjuk}
        </span>
      )}
    </fieldset>
  )
}

export default PilihanRadio
