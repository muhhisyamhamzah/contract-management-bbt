// Dialog "Tinggalkan halaman ini?" saat pengguna pindah halaman dengan isian yang belum disimpan.
// Pasangan useJagaPerubahan (src/lib/jagaPerubahan.ts).

import type { Blocker } from 'react-router-dom'
import DialogKonfirmasi from './DialogKonfirmasi'

function DialogTinggalkanHalaman({ penahan }: { penahan: Blocker }) {
  return (
    <DialogKonfirmasi
      terbuka={penahan.state === 'blocked'}
      judul="Tinggalkan halaman ini?"
      pesan="Isian yang belum disimpan akan hilang."
      labelKonfirmasi="Tinggalkan"
      labelBatal="Tetap di sini"
      bahaya
      onKonfirmasi={() => penahan.proceed?.()}
      onBatal={() => penahan.reset?.()}
    />
  )
}

export default DialogTinggalkanHalaman
