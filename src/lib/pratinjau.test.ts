import { describe, expect, it } from 'vitest'
import { bisaDipratinjau } from './pratinjau'

describe('bisaDipratinjau()', () => {
  it('PDF dan gambar yang ditampilkan server bisa dipratinjau', () => {
    for (const tipe of ['application/pdf', 'image/png', 'image/jpeg', 'image/gif', 'image/webp'])
      expect(bisaDipratinjau({ nama: 'Contoh', tipeIsi: tipe })).toBe(true)
  })

  it('file bernama .pdf yang isinya bukan PDF tidak dipratinjau (server mengirimnya sebagai unduhan)', () => {
    expect(bisaDipratinjau({ nama: 'Contoh.pdf', tipeIsi: 'application/octet-stream' })).toBe(false)
  })

  it('SVG tidak dipratinjau walau gambar', () => {
    expect(bisaDipratinjau({ nama: 'Contoh.svg', tipeIsi: 'image/svg+xml' })).toBe(false)
  })

  it('tipe dengan parameter dan huruf besar tetap dikenali', () => {
    expect(bisaDipratinjau({ nama: 'Contoh', tipeIsi: 'Application/PDF; charset=binary' })).toBe(true)
  })
})
