import { describe, expect, it } from 'vitest'
import { alamatPengingat } from './akun'

describe('alamatPengingat', () => {
  it('hanya email kantor kalau email pribadi kosong', () => {
    expect(alamatPengingat({ email: 'wahyu@banktanah.id' })).toBe('wahyu@banktanah.id')
    expect(alamatPengingat({ email: 'wahyu@banktanah.id', emailNotifikasi: '  ' })).toBe('wahyu@banktanah.id')
  })

  it('email kantor dan email pribadi kalau pribadi diisi', () => {
    expect(alamatPengingat({ email: 'fikri@banktanah.id', emailNotifikasi: 'fikri@gmail.com' })).toBe(
      'fikri@banktanah.id dan fikri@gmail.com',
    )
  })
})
