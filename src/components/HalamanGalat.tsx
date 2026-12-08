// Pengganti halaman galat bawaan React Router ("Unexpected Application Error! Hey developer"), yang hanya cocok untuk
// pengembang (8 Des 2026). Paling sering muncul saat file halaman versi lama sudah diganti deploy dan muat ulang
// otomatis (src/lib/versiBaru.ts) sudah dicoba: satu tombol Muat ulang biasanya cukup.

import KeadaanKosong from './KeadaanKosong'
import { KELAS_KOTAK, KELAS_TOMBOL_UTAMA, KELAS_WADAH } from '../lib/tataLetak'

function HalamanGalat() {
  return (
    <main id="konten" className={`${KELAS_WADAH} py-10`}>
      <div className={KELAS_KOTAK}>
        <KeadaanKosong
          ikon="peringatan"
          judul="Halaman tidak bisa dibuka"
          pesan="Website mungkin baru diperbarui atau koneksi sedang terputus. Muat ulang halaman untuk mencoba lagi."
          aksi={
            <button type="button" onClick={() => window.location.reload()} className={KELAS_TOMBOL_UTAMA}>
              Muat ulang
            </button>
          }
        />
      </div>
    </main>
  )
}

export default HalamanGalat
