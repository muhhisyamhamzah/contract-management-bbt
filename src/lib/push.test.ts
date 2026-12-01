import { describe, expect, it } from 'vitest'
import { kunciKeBytes } from './push'

describe('kunciKeBytes()', () => {
  it('base64url tanpa padding jadi byte', () => {
    expect(Array.from(kunciKeBytes('AQID_-8'))).toEqual([1, 2, 3, 255, 239])
  })

  it('kunci publik VAPID 87 karakter jadi 65 byte', () => {
    expect(kunciKeBytes('B' + 'A'.repeat(86)).length).toBe(65)
  })
})
