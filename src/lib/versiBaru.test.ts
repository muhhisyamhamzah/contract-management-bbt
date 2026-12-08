import { describe, expect, it } from 'vitest'
import { JEDA_MUAT_ULANG_MS, KUNCI_MUAT_ULANG, bolehMuatUlang } from './versiBaru'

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

// Tab yang dibuka sebelum deploy meminta file halaman versi lama yang sudah dihapus: "Importing a module script
// failed" (Hisyam, 8 Des 2026). Halaman dimuat ulang sekali supaya memakai versi baru, tapi tidak berulang terus
// kalau penyebabnya lain (misalnya jaringan putus).
describe('bolehMuatUlang', () => {
  it('pertama kali: boleh, dan waktunya dicatat', () => {
    const s = penyimpanan()
    expect(bolehMuatUlang(s, 1_000_000)).toBe(true)
    expect(s.getItem(KUNCI_MUAT_ULANG)).toBe('1000000')
  })

  it('gagal lagi tepat setelah dimuat ulang: tidak boleh, supaya tidak berputar', () => {
    const s = penyimpanan()
    bolehMuatUlang(s, 1_000_000)
    expect(bolehMuatUlang(s, 1_000_000 + JEDA_MUAT_ULANG_MS - 1)).toBe(false)
  })

  it('deploy berikutnya (lewat jeda): boleh lagi', () => {
    const s = penyimpanan()
    bolehMuatUlang(s, 1_000_000)
    expect(bolehMuatUlang(s, 1_000_000 + JEDA_MUAT_ULANG_MS)).toBe(true)
  })

  it('isi rusak: boleh; penyimpanan diblokir: tidak, karena tanpa catatan bisa memuat ulang terus', () => {
    const s = penyimpanan()
    s.setItem(KUNCI_MUAT_ULANG, 'bukan-angka')
    expect(bolehMuatUlang(s, 1_000_000)).toBe(true)
    const diblokir = { ...s, getItem: () => { throw new Error('diblokir') }, setItem: () => { throw new Error('diblokir') } } as Storage
    expect(bolehMuatUlang(diblokir, 1_000_000)).toBe(false)
  })
})
