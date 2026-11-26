import { describe, expect, it } from 'vitest'
import type { Akun } from '../types/kontrak'
import { GalatApi } from './api'
import { buangAkun, gantiAkunDiDaftar, isianAkunApi, perluMuatUlangAkun } from './akunApi'

const akun = (id: string, nama = `Akun ${id} Contoh`): Akun => ({
  id,
  nama,
  email: `akun${id}.contoh@bbt.go.id`,
  jabatan: 'Tim Contoh',
  peran: 'pengguna',
  aktif: true,
})

describe('isianAkunApi()', () => {
  it('merapikan spasi dan membuang email pengingat kosong', () => {
    expect(
      isianAkunApi({ nama: ' Dewi Contoh ', email: ' Dewi.Contoh@bbt.go.id ', jabatan: ' Tim Pengadaan ', peran: 'pengguna', emailNotifikasi: '  ' }),
    ).toEqual({ nama: 'Dewi Contoh', email: 'Dewi.Contoh@bbt.go.id', jabatan: 'Tim Pengadaan', peran: 'pengguna' })
  })

  it('membawa email pengingat yang diisi', () => {
    expect(
      isianAkunApi({ nama: 'Dewi Contoh', email: 'dewi.contoh@bbt.go.id', jabatan: 'Tim', peran: 'admin', emailNotifikasi: ' dewi.contoh@gmail.com ' }),
    ).toEqual({ nama: 'Dewi Contoh', email: 'dewi.contoh@bbt.go.id', jabatan: 'Tim', peran: 'admin', emailNotifikasi: 'dewi.contoh@gmail.com' })
  })
})

describe('gantiAkunDiDaftar()', () => {
  it('mengganti akun yang sama tanpa mengubah urutan', () => {
    const baru = { ...akun('2'), aktif: false }
    expect(gantiAkunDiDaftar([akun('1'), akun('2')], baru)).toEqual([akun('1'), baru])
  })

  it('menambah akun baru di akhir', () => {
    expect(gantiAkunDiDaftar([akun('1')], akun('3'))).toEqual([akun('1'), akun('3')])
  })
})

describe('buangAkun()', () => {
  it('membuang akun dengan id itu', () => {
    expect(buangAkun([akun('1'), akun('2')], '1')).toEqual([akun('2')])
  })
})

describe('perluMuatUlangAkun()', () => {
  it('404 dan bentrok keadaan akun perlu memuat ulang', () => {
    expect(perluMuatUlangAkun(new GalatApi(404, { kode: 'TIDAK_DITEMUKAN' }))).toBe(true)
    for (const kode of ['AKUN_MASIH_AKTIF', 'SUDAH_NONAKTIF', 'SUDAH_AKTIF', 'ADMIN_TERAKHIR'])
      expect(perluMuatUlangAkun(new GalatApi(409, { kode }))).toBe(true)
  })

  it('galat isian dan jaringan tidak', () => {
    expect(perluMuatUlangAkun(new GalatApi(422, { kode: 'ISIAN_TIDAK_SAH' }))).toBe(false)
    expect(perluMuatUlangAkun(new GalatApi(409, { kode: 'EMAIL_SUDAH_ADA' }))).toBe(false)
    expect(perluMuatUlangAkun(new GalatApi(0, null))).toBe(false)
    expect(perluMuatUlangAkun(new Error('x'))).toBe(false)
  })
})
