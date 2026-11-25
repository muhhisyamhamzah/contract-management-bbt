import { describe, expect, it } from 'vitest'
import { GalatApi, PESAN_TANPA_SERVER } from './api'
import { hasilMasukDariGalat } from './sesi'

const galat = (status: number, badan: object) => new GalatApi(status, badan)

describe('hasilMasukDariGalat()', () => {
  it('AKUN_TIDAK_DITEMUKAN menjadi tidak-ada', () => {
    expect(hasilMasukDariGalat(galat(401, { detail: 'Akun tidak ditemukan.', kode: 'AKUN_TIDAK_DITEMUKAN' }))).toEqual({
      berhasil: false,
      alasan: 'tidak-ada',
    })
  })

  it('AKUN_NONAKTIF menjadi nonaktif', () => {
    expect(hasilMasukDariGalat(galat(401, { detail: 'Akun nonaktif.', kode: 'AKUN_NONAKTIF' }))).toEqual({
      berhasil: false,
      alasan: 'nonaktif',
    })
  })

  it('SANDI_SALAH membawa sisaPercobaan', () => {
    expect(hasilMasukDariGalat(galat(401, { detail: 'Salah.', kode: 'SANDI_SALAH', sisaPercobaan: 4 }))).toEqual({
      berhasil: false,
      alasan: 'sandi',
      sisaPercobaan: 4,
    })
  })

  it('TERKUNCI membawa sisaDetik', () => {
    expect(hasilMasukDariGalat(galat(423, { detail: 'Dikunci.', kode: 'TERKUNCI', sisaDetik: 300 }))).toEqual({
      berhasil: false,
      alasan: 'terkunci',
      sisaDetik: 300,
    })
  })

  it('SANDI_SALAH tanpa sisaPercobaan angka menjadi galat dengan detail backend', () => {
    expect(hasilMasukDariGalat(galat(401, { detail: 'Kata sandi salah.', kode: 'SANDI_SALAH' }))).toEqual({
      berhasil: false,
      alasan: 'galat',
      pesan: 'Kata sandi salah.',
    })
  })

  it('TERKUNCI tanpa sisaDetik angka menjadi galat dengan detail backend', () => {
    expect(hasilMasukDariGalat(galat(423, { detail: 'Akun dikunci.', kode: 'TERKUNCI' }))).toEqual({
      berhasil: false,
      alasan: 'galat',
      pesan: 'Akun dikunci.',
    })
  })

  it('galat jaringan menjadi galat dengan pesan tanpa server', () => {
    expect(hasilMasukDariGalat(new GalatApi(0, null))).toEqual({ berhasil: false, alasan: 'galat', pesan: PESAN_TANPA_SERVER })
  })

  it('nilai yang bukan GalatApi menjadi galat dengan pesan cadangan', () => {
    expect(hasilMasukDariGalat(new Error('x'))).toEqual({ berhasil: false, alasan: 'galat', pesan: 'x' })
  })
})
