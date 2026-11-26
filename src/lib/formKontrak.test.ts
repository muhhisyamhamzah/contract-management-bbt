import { describe, expect, it } from 'vitest'
import type { Kontrak } from '../types/kontrak'
import { dariKontrak, gabungUbahan } from './formKontrak'
import { ubahanKontrak } from './kontrakApi'

const A0: Kontrak = {
  id: '5',
  nama: 'Jasa Contoh Kebersihan',
  penyedia: 'PT Contoh Bersih',
  nomorPks: '001/CONTOH/PKS/2026',
  tanggalPks: '2026-01-10',
  tanggalMulai: '2026-02-01',
  tanggalBerakhir: '2027-01-31',
  nilai: 150000000,
  ketentuan: { pengakhiran: '', denda: '', jaminan: '', keterangan: '' },
  perpanjangan: 'belum',
  dokumen: [],
  ditandaiSelesai: false,
  keteranganSelesai: '',
  revisi: 4,
}
// Orang lain (A) mengubah nama dan denda; revisi naik.
const A1: Kontrak = { ...A0, nama: 'Nama Baru dari A', ketentuan: { ...A0.ketentuan, denda: 'Denda dari A' }, revisi: 5 }

describe('gabungUbahan() setelah kontrak diubah orang lain (temuan tinjauan 3B)', () => {
  it('memakai data terbaru untuk kolom yang tidak diubah pengguna dan mempertahankan ubahan pengguna', () => {
    const dataB = { ...dariKontrak(A0), nilai: '200000000' }
    const { data, bentrok } = gabungUbahan(A0, dataB, A1)
    expect(data.nama).toBe('Nama Baru dari A')
    expect(data.ketentuan.denda).toBe('Denda dari A')
    expect(data.nilai).toBe('200000000')
    expect(bentrok).toEqual([])
  })

  it('simpan ulang sesudahnya hanya mengirim kolom milik pengguna dengan revisi terbaru', () => {
    const dataB = { ...dariKontrak(A0), nilai: '200000000' }
    const { data } = gabungUbahan(A0, dataB, A1)
    expect(ubahanKontrak(A1, data)).toEqual({ revisi: 5, nilai: 200000000 })
  })

  it('menandai kolom yang diubah kedua orang sebagai bentrok, dan ubahan pengguna yang dipakai', () => {
    const dataB = { ...dariKontrak(A0), nama: 'Nama dari B' }
    const { data, bentrok } = gabungUbahan(A0, dataB, A1)
    expect(data.nama).toBe('Nama dari B')
    expect(bentrok).toEqual(['nama'])
  })

  it('file PKS baru yang dipilih pengguna tetap ada', () => {
    const f = { nama: 'PKS B.pdf', ukuran: 3 }
    const { data } = gabungUbahan(A0, { ...dariKontrak(A0), filePks: f }, A1)
    expect(data.filePks).toBe(f)
  })
})
