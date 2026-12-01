import { describe, expect, it } from 'vitest'
import { alamatPratinjau, bisaDipratinjau } from './pratinjau'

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

describe('alamatPratinjau()', () => {
  it('PDF: toolbar dan panel thumbnail disembunyikan, halaman selebar kotak', () => {
    expect(alamatPratinjau('https://r2.contoh/kontrak/1/a?X-Amz-Signature=abc', 'application/pdf')).toBe(
      'https://r2.contoh/kontrak/1/a?X-Amz-Signature=abc#toolbar=0&navpanes=0&view=FitH',
    )
  })

  it('gambar tidak diubah', () => {
    expect(alamatPratinjau('http://localhost:8000/api/berkas/2?tanda=x', 'image/png')).toBe('http://localhost:8000/api/berkas/2?tanda=x')
  })

  it('tipe PDF dengan parameter tetap dikenali', () => {
    expect(alamatPratinjau('/api/berkas/1', 'Application/PDF; charset=binary')).toBe('/api/berkas/1#toolbar=0&navpanes=0&view=FitH')
  })
})
