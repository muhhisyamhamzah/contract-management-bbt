import { describe, expect, it } from 'vitest'
import { samakanIsianTanggal } from './isianTanggal'

// Safari mengosongkan ketikan tahun yang belum selesai kalau nilai kotak tanggal ditulis ulang saat diketik
// (Hisyam, 8 Des 2026: "31/12/202" lalu angka 6 membuat tahun kembali ke 0202).
describe('samakanIsianTanggal', () => {
  it('tidak menulis ke kotak yang sedang diketik', () => {
    const kotak = { value: '0202-12-31' }
    expect(samakanIsianTanggal(kotak, '0202-12-31', true)).toBe(false)
    expect(samakanIsianTanggal(kotak, '2025-01-01', true)).toBe(false)
    expect(kotak.value).toBe('0202-12-31')
  })

  it('menyamakan kotak yang tidak difokus, misalnya saat data kontrak lama dimuat', () => {
    const kotak = { value: '' }
    expect(samakanIsianTanggal(kotak, '2026-12-31', false)).toBe(true)
    expect(kotak.value).toBe('2026-12-31')
  })

  it('tidak menulis kalau nilainya sudah sama', () => {
    const kotak = { value: '2026-12-31' }
    expect(samakanIsianTanggal(kotak, '2026-12-31', false)).toBe(false)
  })

  it('mengosongkan kotak saat nilai dikosongkan dari luar (misalnya filter dihapus)', () => {
    const kotak = { value: '2026-01-01' }
    expect(samakanIsianTanggal(kotak, '', false)).toBe(true)
    expect(kotak.value).toBe('')
  })
})
