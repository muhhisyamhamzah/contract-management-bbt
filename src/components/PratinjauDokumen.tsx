// Panel pratinjau dokumen di Detail kontrak (gaya referensi dari Hisyam, 18 Nov 2026):
// nama file + ukuran, tombol "Buka di tab baru" dan "Unduh", lalu file ditampilkan langsung di halaman.
// Semua jenis file boleh diunggah, tapi browser hanya bisa menampilkan PDF dan gambar (<iframe> bawaan,
// tanpa library tambahan). File lain (Word, Excel, dll.) cukup diunduh.
//
// File diambil dari server lewat tautan bertanda tangan yang berlaku 10 menit (fase 3B). Tautan diminta baru setiap
// kali dokumen dibuka, dan lagi saat "Buka di tab baru" atau "Unduh" diklik, supaya tidak pernah kedaluwarsa.

import { useEffect, useState } from 'react'
import { pesanGalat, sesiBerganti } from '../lib/api'
import { formatTanggalSingkat, formatUkuranFile } from '../lib/format'
import { KELAS_TOMBOL_KEDUA } from '../lib/tataLetak'
import { useToast } from '../lib/toast'
import type { Dokumen } from '../types/kontrak'
import Ikon from './Ikon'

/** Jenis file yang bisa ditampilkan langsung oleh browser. SVG tidak: server mengirimnya sebagai unduhan. */
const BISA_DIPRATINJAU = /\.(pdf|png|jpe?g|gif|webp)$/i

type Props = {
  dokumen: Dokumen | undefined
  /** Meminta tautan file yang baru dari server. `unduh` = tautan untuk mengunduh (lampiran). */
  ambilTautan: (dokumenId: string, unduh: boolean) => Promise<string>
}

type KeadaanPratinjau = { id: string; url: string; galat: string }

function PratinjauDokumen({ dokumen, ambilTautan }: Props) {
  const tampilkanToast = useToast()
  const [pratinjau, setPratinjau] = useState<KeadaanPratinjau | null>(null)
  const [cobaLagi, setCobaLagi] = useState(0)

  const dokumenId = dokumen?.id
  const bisaDilihat = dokumen ? BISA_DIPRATINJAU.test(dokumen.nama) : false

  // Tautan pratinjau diminta setiap kali dokumen yang dipilih berganti.
  useEffect(() => {
    if (!dokumenId || !bisaDilihat) return
    let batal = false
    ambilTautan(dokumenId, false)
      .then((url) => {
        if (!batal) setPratinjau({ id: dokumenId, url, galat: '' })
      })
      .catch((e: unknown) => {
        if (!batal && !sesiBerganti(e)) setPratinjau({ id: dokumenId, url: '', galat: pesanGalat(e) })
      })
    return () => {
      batal = true
    }
  }, [dokumenId, bisaDilihat, ambilTautan, cobaLagi])

  if (!dokumen) {
    return (
      <div className="flex min-h-[320px] items-center justify-center rounded-2xl border border-dashed border-garis-input bg-latar p-6 text-center text-teks-lembut">
        Belum ada dokumen.
      </div>
    )
  }

  // Hanya keadaan milik dokumen yang sedang dipilih yang dipakai (yang lama diabaikan saat berganti dokumen).
  const milikIni = pratinjau?.id === dokumen.id ? pratinjau : null

  async function bukaTab() {
    if (!dokumen) return
    // Tab dibuka langsung saat diklik (sebelum menunggu server), supaya tidak diblokir browser.
    const tab = window.open('', '_blank')
    if (tab) tab.opener = null
    try {
      const url = await ambilTautan(dokumen.id, false)
      if (tab) tab.location.href = url
      else window.location.href = url
    } catch (e) {
      tab?.close()
      if (!sesiBerganti(e)) tampilkanToast(pesanGalat(e))
    }
  }

  async function unduh() {
    if (!dokumen) return
    try {
      const tautan = document.createElement('a')
      // Server mengirim file sebagai lampiran (attachment) dengan nama aslinya.
      tautan.href = await ambilTautan(dokumen.id, true)
      tautan.rel = 'noreferrer'
      document.body.append(tautan)
      tautan.click()
      tautan.remove()
    } catch (e) {
      if (!sesiBerganti(e)) tampilkanToast(pesanGalat(e))
    }
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="m-0 text-[16px] font-bold break-words text-judul">{dokumen.nama}</p>
          <p className="m-0 mt-0.5 text-[13px] text-teks-lembut">
            {dokumen.jenis}, {formatUkuranFile(dokumen.ukuran)}, diunggah {formatTanggalSingkat(dokumen.tanggal)}
          </p>
        </div>
        <div className="flex flex-none gap-2">
          <button
            type="button"
            onClick={bukaTab}
            aria-label={`Buka ${dokumen.nama} di tab baru`}
            className={`${KELAS_TOMBOL_KEDUA} w-11 px-0`}
          >
            <Ikon nama="bukaTab" ukuran={18} />
          </button>
          <button type="button" onClick={unduh} className={KELAS_TOMBOL_KEDUA}>
            <Ikon nama="unduh" ukuran={18} />
            Unduh
          </button>
        </div>
      </div>

      {!bisaDilihat ? (
        <div className="flex min-h-[240px] flex-col items-center justify-center gap-2 rounded-2xl border border-dashed border-garis-input bg-latar p-6 text-center">
          <Ikon nama="dokumen" ukuran={32} className="text-aksi" />
          <p className="m-0 font-semibold text-judul">Jenis file ini tidak bisa ditampilkan di halaman</p>
          <p className="m-0 max-w-[44ch] text-[14px] text-teks-lembut">Unduh file untuk membukanya.</p>
        </div>
      ) : milikIni?.url ? (
        <iframe
          title={`Pratinjau ${dokumen.nama}`}
          src={milikIni.url}
          className="h-[70vh] min-h-[420px] w-full rounded-2xl border border-garis bg-latar"
        />
      ) : milikIni?.galat ? (
        <div
          role="alert"
          className="flex min-h-[240px] flex-col items-center justify-center gap-3 rounded-2xl border border-dashed border-garis-input bg-latar p-6 text-center"
        >
          <p className="m-0 max-w-[44ch] font-semibold text-hapus-teks">{milikIni.galat}</p>
          <button type="button" onClick={() => setCobaLagi((n) => n + 1)} className={KELAS_TOMBOL_KEDUA}>
            Coba lagi
          </button>
        </div>
      ) : (
        <p
          role="status"
          className="m-0 flex min-h-[420px] items-center justify-center rounded-2xl border border-dashed border-garis-input bg-latar p-6 text-teks-lembut"
        >
          Memuat pratinjau…
        </p>
      )}
    </div>
  )
}

export default PratinjauDokumen
