import { describe, expect, it } from 'vitest'
import { bagiKiriman, idBaru, MAKS_ID_PER_KIRIMAN } from './notifikasiApi'

describe('idBaru()', () => {
  it('hanya id yang belum dibaca, tanpa ganda', () => {
    expect(idBaru(new Set(['a']), ['a', 'b', 'b', 'c'])).toEqual(['b', 'c'])
  })

  it('kosong kalau semua sudah dibaca', () => {
    expect(idBaru(new Set(['a']), ['a'])).toEqual([])
  })
})

describe('bagiKiriman()', () => {
  it('dipotong per batas backend (500 id per kiriman)', () => {
    const ids = Array.from({ length: MAKS_ID_PER_KIRIMAN + 1 }, (_, i) => `${i}-lewat-2026-11-01`)
    const bagian = bagiKiriman(ids)
    expect(bagian.map((b) => b.length)).toEqual([500, 1])
    expect(bagian.flat()).toEqual(ids)
  })

  it('kosong tidak menghasilkan kiriman', () => {
    expect(bagiKiriman([])).toEqual([])
  })
})
