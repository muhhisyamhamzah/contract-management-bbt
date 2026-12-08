// Kotak tanggal untuk semua form dan filter. Isinya tidak dikendalikan React (defaultValue), supaya Safari tidak
// kehilangan ketikan tahun; perubahan dari luar (data dimuat, filter dihapus) disamakan saat kotak tidak difokus.
// Lihat src/lib/isianTanggal.ts.

import { useEffect, useRef, useState, type InputHTMLAttributes } from 'react'
import { samakanIsianTanggal } from '../lib/isianTanggal'

type Props = Omit<InputHTMLAttributes<HTMLInputElement>, 'type' | 'value' | 'defaultValue' | 'onChange'> & {
  value: string
  onChange: (nilai: string) => void
}

function IsianTanggal({ value, onChange, onBlur, ...props }: Props) {
  const ref = useRef<HTMLInputElement>(null)
  // Nilai awal dipakai sekali. defaultValue yang berubah tiap render juga ditulis ulang oleh React.
  const [awal] = useState(value)
  const terbaru = useRef(value)

  useEffect(() => {
    terbaru.current = value
    const kotak = ref.current
    if (kotak) samakanIsianTanggal(kotak, value, document.activeElement === kotak)
  }, [value])

  return (
    <input
      {...props}
      ref={ref}
      type="date"
      defaultValue={awal}
      onChange={(e) => onChange(e.target.value)}
      onBlur={(e) => {
        // Nilai yang berubah dari luar selama kotak difokus disamakan begitu fokus pindah.
        samakanIsianTanggal(e.currentTarget, terbaru.current, false)
        onBlur?.(e)
      }}
    />
  )
}

export default IsianTanggal
