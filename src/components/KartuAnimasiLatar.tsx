// Kartu "Tampilan" di Profil: sakelar gelombang mozaik (WCAG 2.2.2, gerak otomatis harus bisa dihentikan).
// Berlaku untuk browser ini saja (src/lib/animasiLatar.ts). Mode "kurangi gerak" di perangkat tetap mematikan gerak.

import KartuBagian from './KartuBagian'
import { simpanAnimasiLatar, useAnimasiLatar } from '../lib/animasiLatar'

function KartuAnimasiLatar() {
  const nyala = useAnimasiLatar()
  return (
    <KartuBagian judul="Tampilan">
      <label
        className={`flex min-h-12 cursor-pointer items-center gap-3.5 rounded-xl border px-4 py-2.5 transition-[background-color,border-color] duration-150 motion-reduce:transition-none ${
          nyala ? 'border-aksi bg-lembut' : 'border-garis-input bg-white hover:bg-latar'
        }`}
      >
        <input
          type="checkbox"
          role="switch"
          checked={nyala}
          onChange={(e) => simpanAnimasiLatar(e.target.checked)}
          className="size-5 flex-none cursor-pointer accent-aksi"
        />
        <span className="flex min-w-0 flex-col">
          <span className="font-semibold text-judul">Animasi latar</span>
          <span className="text-[13px] text-teks-lembut">
            Kotak warna di bagian atas halaman bergerak seperti gelombang setiap beberapa detik. Berlaku di browser ini.
          </span>
        </span>
      </label>
    </KartuBagian>
  )
}

export default KartuAnimasiLatar
