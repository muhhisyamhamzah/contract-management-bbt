import { describe, expect, it } from 'vitest'
import { bacaAnimasiLatar, KUNCI_ANIMASI_LATAR, simpanAnimasiLatar } from './animasiLatar'

function penyimpanan(): Storage {
  const isi = new Map<string, string>()
  return {
    getItem: (k) => isi.get(k) ?? null,
    setItem: (k, v) => void isi.set(k, v),
    removeItem: (k) => void isi.delete(k),
    clear: () => isi.clear(),
    key: () => null,
    get length() {
      return isi.size
    },
  }
}

describe('animasi latar', () => {
  it('bawaan menyala', () => {
    expect(bacaAnimasiLatar(penyimpanan())).toBe(true)
  })

  it('mati tersimpan, lalu menyala lagi', () => {
    const s = penyimpanan()
    simpanAnimasiLatar(false, s)
    expect(s.getItem(KUNCI_ANIMASI_LATAR)).toBe('mati')
    expect(bacaAnimasiLatar(s)).toBe(false)
    simpanAnimasiLatar(true, s)
    expect(bacaAnimasiLatar(s)).toBe(true)
  })

  it('penyimpanan yang tidak bisa dipakai (mode privat) dianggap menyala', () => {
    const rusak = { getItem: () => { throw new Error('diblokir') } } as unknown as Storage
    expect(bacaAnimasiLatar(rusak)).toBe(true)
  })
})
