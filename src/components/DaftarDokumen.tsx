// Dokumen kontrak di Detail: daftar pilihan (dropdown) bernomor dari dokumen paling lama ke paling baru,
// misalnya 1. PKS awal, 2. Adendum 1, ... 6. Adendum 5 (Hisyam 18 Nov 2026), ditambah tombol unggah.
// Memilih dokumen menampilkannya di pratinjau. PKS lama tidak pernah dihapus, jadi riwayatnya tetap ada.
// Semua jenis file boleh diunggah. File dikirim ke server (fase 3B); jenisnya ditebak dari nama file lalu dipastikan
// pengguna di dialog unggah.

import { useId, useRef, useState } from 'react'
import { urutkanDokumen } from '../lib/daftarKontrak'
import { formatTanggalSingkat } from '../lib/format'
import { KELAS_ISIAN, KELAS_TAUTAN_AKSI } from '../lib/tataLetak'
import type { Dokumen, JenisDokumen } from '../types/kontrak'
import DialogKonfirmasi from './DialogKonfirmasi'
import Ikon from './Ikon'

type Props = {
  daftar: Dokumen[]
  /** Mengunggah file ke server. Toast berhasil/galat diurus pemanggil setelah server menjawab. */
  onUnggah: (file: File, jenis: JenisDokumen) => Promise<void>
  /** Sedang mengunggah: klik tombol unggah diabaikan (fokus tetap di tombol; status dibacakan dialog unggah). */
  mengunggah: boolean
  /** Dipanggil saat dokumen lain dipilih untuk dipratinjau. */
  onPilih: (id: string) => void
  /** Dokumen yang sedang dipratinjau. */
  terpilihId?: string
}

/** Sebutan dokumen di daftar: PKS pertama = "PKS awal", PKS berikutnya = "PKS pengganti". */
function sebutan(dokumen: Dokumen, sudahAdaPks: boolean): string {
  if (dokumen.jenis === 'PKS utama') return sudahAdaPks ? 'PKS pengganti' : 'PKS awal'
  return dokumen.jenis
}

/** Menebak jenis dokumen dari nama file, sebagai pilihan awal di dialog unggah (pengguna tetap memastikan). */
function tebakJenis(nama: string): JenisDokumen {
  const kecil = nama.toLowerCase()
  if (kecil.includes('adendum') || kecil.includes('addendum')) return 'Adendum'
  if (kecil.includes('bast')) return 'BAST'
  return 'Lainnya'
}

const JENIS: JenisDokumen[] = ['BAST', 'Lainnya', 'Adendum', 'PKS utama']

function DaftarDokumen({ daftar, onUnggah, mengunggah, onPilih, terpilihId }: Props) {
  const urut = urutkanDokumen(daftar)
  const masukanFile = useRef<HTMLInputElement>(null)
  const id = useId()

  // File yang dipilih menunggu konfirmasi jenisnya. PKS dan adendum menjadi versi baru yang tidak bisa dihapus,
  // jadi jenis tidak boleh hanya ditebak dari nama file.
  const [menunggu, setMenunggu] = useState<{ file: File; jenis: JenisDokumen } | null>(null)

  function pilihFile(file: File | undefined) {
    if (!file) return
    setMenunggu({ file, jenis: tebakJenis(file.name) })
  }

  async function unggah() {
    if (!menunggu) return
    await onUnggah(menunggu.file, menunggu.jenis)
    setMenunggu(null)
  }

  const berversi = menunggu?.jenis === 'PKS utama' || menunggu?.jenis === 'Adendum'

  return (
    <div className="flex flex-col gap-3">
      {urut.length > 0 && (
        <div className="flex flex-col gap-1.5">
          <label htmlFor={`${id}-pilih`} className="text-[13px] font-semibold text-judul">
            Dokumen kontrak <span className="font-normal text-teks-lembut">({urut.length} file, urut dari yang paling lama)</span>
          </label>
          <select
            id={`${id}-pilih`}
            value={terpilihId}
            onChange={(e) => onPilih(e.target.value)}
            className={`${KELAS_ISIAN} h-12 font-semibold`}
          >
            {urut.map((dokumen, i) => {
              const sudahAdaPks = urut.slice(0, i).some((d) => d.jenis === 'PKS utama')
              return (
                <option key={dokumen.id} value={dokumen.id}>
                  {i + 1}. {dokumen.nama} ({sebutan(dokumen, sudahAdaPks)}, {formatTanggalSingkat(dokumen.tanggal)})
                </option>
              )
            })}
          </select>
        </div>
      )}

      <div>
        <input
          ref={masukanFile}
          id={id}
          type="file"
          className="sr-only"
          tabIndex={-1}
          aria-hidden="true"
          onChange={(e) => {
            pilihFile(e.target.files?.[0])
            e.target.value = ''
          }}
        />
        <button
          type="button"
          aria-disabled={mengunggah || undefined}
          onClick={() => {
            if (!mengunggah) masukanFile.current?.click()
          }}
          className={`${KELAS_TAUTAN_AKSI} aria-disabled:cursor-wait aria-disabled:opacity-60`}
        >
          <Ikon nama="unggah" ukuran={16} tebal={2.5} /> {mengunggah ? 'Mengunggah…' : 'Unggah file tambahan (adendum, BAST)'}
        </button>
      </div>

      <DialogKonfirmasi
        terbuka={menunggu !== null}
        judul="Unggah dokumen?"
        pesan={menunggu ? `${menunggu.file.name} akan ditambahkan ke daftar dokumen kontrak ini.` : undefined}
        labelKonfirmasi="Unggah"
        memproses={mengunggah}
        labelMemproses="Mengunggah…"
        onKonfirmasi={() => void unggah()}
        onBatal={() => setMenunggu(null)}
      >
        <label htmlFor={`${id}-jenis`} className="text-[13px] font-semibold text-judul">
          Jenis dokumen
        </label>
        <select
          id={`${id}-jenis`}
          value={menunggu?.jenis ?? 'Lainnya'}
          onChange={(e) => setMenunggu((lama) => (lama ? { ...lama, jenis: e.target.value as JenisDokumen } : lama))}
          aria-describedby={berversi ? `${id}-jenis-petunjuk` : undefined}
          className={`${KELAS_ISIAN} mt-1.5 h-12`}
        >
          {JENIS.map((j) => (
            <option key={j} value={j}>
              {j}
            </option>
          ))}
        </select>
        {berversi && (
          <span id={`${id}-jenis-petunjuk`} className="mt-1.5 block text-[12px] text-teks-lembut">
            PKS dan adendum menjadi versi data kontrak yang baru dan tidak bisa dihapus. Adendum yang memperpanjang kontrak
            dicatat lewat tombol Catat adendum.
          </span>
        )}
      </DialogKonfirmasi>
    </div>
  )
}

export default DaftarDokumen
