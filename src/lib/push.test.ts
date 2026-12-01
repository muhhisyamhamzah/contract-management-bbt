import { describe, expect, it } from 'vitest'
import { kunciKeBytes, kunciSama } from './push'
import indexHtml from '../../index.html?raw'
import manifestTeks from '../../public/manifest.webmanifest?raw'

describe('kunciKeBytes()', () => {
  it('base64url tanpa padding jadi byte', () => {
    expect(Array.from(kunciKeBytes('AQID_-8'))).toEqual([1, 2, 3, 255, 239])
  })

  it('kunci publik VAPID 87 karakter jadi 65 byte', () => {
    expect(kunciKeBytes('B' + 'A'.repeat(86)).length).toBe(65)
  })
})

describe('kunciSama()', () => {
  it('sama kalau byte kunci langganan sama dengan kunci server', () => {
    expect(kunciSama(new Uint8Array([1, 2, 3, 255, 239]).buffer, 'AQID_-8')).toBe(true)
  })

  it('berbeda setelah kunci VAPID server diganti', () => {
    expect(kunciSama(new Uint8Array([1, 2, 3, 255, 238]).buffer, 'AQID_-8')).toBe(false)
    expect(kunciSama(new Uint8Array([1, 2, 3]).buffer, 'AQID_-8')).toBe(false)
  })

  it('kunci langganan tidak diketahui dianggap berbeda', () => {
    expect(kunciSama(null, 'AQID_-8')).toBe(false)
  })
})

describe('manifest web app (syarat Web Push di iPhone)', () => {
  it('index.html menautkan manifest dan manifest memakai display standalone', () => {
    expect(indexHtml).toContain('<link rel="manifest" href="/manifest.webmanifest"')
    const m = JSON.parse(manifestTeks)
    expect(m.display).toBe('standalone')
    expect(m.start_url).toBe('/')
    expect(m.name).toBe('Contract Management BBT')
    expect(m.icons.length).toBeGreaterThan(0)
  })
})
