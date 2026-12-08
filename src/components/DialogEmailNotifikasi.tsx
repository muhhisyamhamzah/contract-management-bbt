// Dialog "Email pengingat": mengatur email pribadi (misalnya Gmail) yang menerima pengingat kontrak
// (permintaan atasan, 20 Nov 2026). Dibuka dari halaman Profil (akun sendiri) atau dari halaman Admin (akun siapa pun).
// Diisi: pengingat dikirim ke email kantor dan email ini. Kosong: hanya ke email kantor. Tidak perlu izin: langsung aktif setelah disimpan.
// Disimpan lewat PUT /api/akun/{id}/email-notifikasi (fase 5); dialog tetap terbuka kalau server menolak.

import { useState } from 'react'
import DialogKonfirmasi from './DialogKonfirmasi'
import IsianForm from './IsianForm'
import { cekEmailNotifikasi } from '../lib/akun'
import { pesanGalat, pesanKolom, sesiBerganti } from '../lib/api'
import { useData } from '../lib/data'
import { KELAS_ISIAN } from '../lib/tataLetak'
import { useToast } from '../lib/toast'
import type { Akun } from '../types/kontrak'

type Props = {
  /** Akun yang diatur. Kosong berarti dialog tertutup. */
  akun: Akun | null
  /** true kalau pemilik akun sendiri yang mengatur (kalimat memakai "Anda"). */
  diriSendiri?: boolean
  onTutup: () => void
}

function DialogEmailNotifikasi({ akun, diriSendiri = false, onTutup }: Props) {
  // Dipasang ulang setiap dibuka, supaya isian mulai dari email yang tersimpan.
  return akun ? <IsiDialog key={akun.id} akun={akun} diriSendiri={diriSendiri} onTutup={onTutup} /> : null
}

function IsiDialog({ akun, diriSendiri, onTutup }: { akun: Akun; diriSendiri: boolean; onTutup: () => void }) {
  const { ubahEmailNotifikasi } = useData()
  const tampilkanToast = useToast()
  const [isi, setIsi] = useState(akun.emailNotifikasi ?? '')
  const [sudahDicoba, setSudahDicoba] = useState(false)
  const [memproses, setMemproses] = useState(false)
  const [galatServer, setGalatServer] = useState<unknown>(null)
  const galat = (sudahDicoba ? cekEmailNotifikasi(isi, akun.email) : '') || pesanKolom(galatServer, 'emailNotifikasi')
  const pesanUmum = galatServer && !pesanKolom(galatServer, 'emailNotifikasi') ? pesanGalat(galatServer) : ''

  async function simpan() {
    if (memproses) return
    setSudahDicoba(true)
    if (cekEmailNotifikasi(isi, akun.email)) {
      document.getElementById('email-pengingat')?.focus()
      return
    }
    setGalatServer(null)
    setMemproses(true)
    try {
      await ubahEmailNotifikasi(akun.id, isi)
      tampilkanToast(`Email tersimpan. Pengingat dikirim ke ${isi.trim() || akun.email}`)
      onTutup()
    } catch (e) {
      if (!sesiBerganti(e)) setGalatServer(e)
    } finally {
      setMemproses(false)
    }
  }

  return (
    <DialogKonfirmasi
      terbuka
      judul="Email pengingat"
      pesan={
        <>
          Pengingat kontrak (3, 2, dan 1 bulan sebelum habis) dikirim otomatis ke email kantor dan ke email ini, tanpa perlu izin.
          {diriSendiri ? ' Anda' : ` ${akun.nama}`} tetap masuk ke website dengan email kantor <strong className="break-words">{akun.email}</strong>.
        </>
      }
      labelKonfirmasi="Simpan email"
      memproses={memproses}
      onKonfirmasi={() => void simpan()}
      onBatal={onTutup}
    >
      {pesanUmum && (
        <p role="alert" className="m-0 mb-3 rounded-xl bg-hapus-latar px-3.5 py-3 text-[13px] font-semibold text-hapus-teks">
          {pesanUmum}
        </p>
      )}
      <IsianForm
        id="email-pengingat"
        label="Email pribadi (Gmail)"
        petunjuk="Kosongkan kalau pengingat cukup dikirim ke email kantor."
        galat={galat}
      >
        {(props) => (
          <input
            {...props}
            type="email"
            // Akun orang lain (dari Admin): jangan tawarkan email admin sendiri.
            autoComplete={diriSendiri ? 'email' : 'off'}
            spellCheck={false}
            value={isi}
            onChange={(e) => {
              setIsi(e.target.value)
              setGalatServer(null)
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter') void simpan()
            }}
            className={`${KELAS_ISIAN} h-11`}
          />
        )}
      </IsianForm>
    </DialogKonfirmasi>
  )
}

export default DialogEmailNotifikasi
