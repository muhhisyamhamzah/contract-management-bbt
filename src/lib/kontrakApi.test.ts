import { describe, expect, it } from 'vitest'
import type { CatatanRiwayat, Kontrak } from '../types/kontrak'
import { DATA_AWAL, dariKontrak } from './formKontrak'
import {
  adaUbahan,
  buatKunci,
  formDataAdendum,
  formDataDokumen,
  formDataKontrak,
  gabungRiwayat,
  gantiDiDaftar,
  isianBaru,
  ubahanKontrak,
} from './kontrakApi'

const LAMA: Kontrak = {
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

describe('isianBaru()', () => {
  it('men-trim teks, mengubah nilai ke angka, tanpa perpanjangan', () => {
    const i = isianBaru({
      ...DATA_AWAL,
      nama: '  Jasa Contoh  ',
      penyedia: ' PT Contoh ',
      nomorPks: ' 9/CONTOH ',
      tanggalPks: '2026-01-01',
      tanggalMulai: '2026-01-02',
      tanggalBerakhir: '2026-12-31',
      nilai: '1500000',
      perpanjangan: 'proses',
      ketentuan: { pengakhiran: ' a ', denda: '', jaminan: '', keterangan: '' },
    })
    expect(i).toEqual({
      nama: 'Jasa Contoh',
      penyedia: 'PT Contoh',
      nomorPks: '9/CONTOH',
      tanggalPks: '2026-01-01',
      tanggalMulai: '2026-01-02',
      tanggalBerakhir: '2026-12-31',
      nilai: 1500000,
      ketentuan: { pengakhiran: 'a', denda: '', jaminan: '', keterangan: '' },
    })
    expect('perpanjangan' in i).toBe(false)
  })
})

describe('ubahanKontrak()', () => {
  it('hanya berisi yang berubah dan selalu membawa revisi', () => {
    const u = ubahanKontrak(LAMA, { ...dariKontrak(LAMA), nilai: String(LAMA.nilai + 1), nama: ` ${LAMA.nama} ` })
    expect(u).toEqual({ revisi: 4, nilai: LAMA.nilai + 1 })
    expect(adaUbahan(u)).toBe(true)
  })

  it('mengirim ketentuan utuh kalau satu bagian berubah', () => {
    const data = dariKontrak(LAMA)
    const u = ubahanKontrak(LAMA, { ...data, ketentuan: { ...data.ketentuan, denda: ' Denda contoh ' } })
    expect(u).toEqual({ revisi: 4, ketentuan: { pengakhiran: '', denda: 'Denda contoh', jaminan: '', keterangan: '' } })
  })

  it('tanpa perubahan hanya berisi revisi', () => {
    const u = ubahanKontrak(LAMA, dariKontrak(LAMA))
    expect(u).toEqual({ revisi: 4 })
    expect(adaUbahan(u)).toBe(false)
  })

  it('menyertakan perpanjangan dan tanggal yang berubah', () => {
    const u = ubahanKontrak(LAMA, { ...dariKontrak(LAMA), perpanjangan: 'proses', tanggalBerakhir: '2027-06-30' })
    expect(u).toEqual({ revisi: 4, perpanjangan: 'proses', tanggalBerakhir: '2027-06-30' })
  })
})

describe('FormData', () => {
  const file = new File(['isi'], 'PKS Contoh.pdf', { type: 'application/pdf' })

  it('formDataKontrak berisi data JSON dan file', () => {
    const fd = formDataKontrak({ a: 1 }, file)
    expect(fd.get('data')).toBe('{"a":1}')
    expect((fd.get('filePks') as File).name).toBe('PKS Contoh.pdf')
    expect(formDataKontrak({ a: 1 }).get('filePks')).toBeNull()
  })

  it('formDataAdendum dan formDataDokumen memakai nama bagian yang diminta backend', () => {
    const isi = { revisi: 2, tanggalAdendum: '2026-11-26', tanggalBerakhir: '2027-12-31', nilai: 5 }
    const a = formDataAdendum(isi, file)
    expect(JSON.parse(a.get('data') as string)).toEqual(isi)
    expect((a.get('file') as File).name).toBe('PKS Contoh.pdf')
    const d = formDataDokumen(file, 'BAST')
    expect(d.get('jenis')).toBe('BAST')
    expect((d.get('file') as File).name).toBe('PKS Contoh.pdf')
  })
})

it('buatKunci unik', () => {
  expect(buatKunci()).not.toBe(buatKunci())
})

it('gantiDiDaftar mengganti sesuai id atau menambah di depan', () => {
  const lain = { ...LAMA, id: '6' }
  const baru = { ...LAMA, nama: 'Baru' }
  expect(gantiDiDaftar([lain, LAMA], baru)).toEqual([lain, baru])
  expect(gantiDiDaftar([lain], baru)).toEqual([baru, lain])
})

it('gabungRiwayat tanpa ganda dan urut id menurun sebagai angka', () => {
  const r = (id: string): CatatanRiwayat => ({ id, waktu: '2026-11-26T09:00:00+07:00', oleh: 'Wahyu Contoh', aksi: 'ubah', rincian: id })
  expect(gabungRiwayat([r('10'), r('9')], [r('9'), r('8')]).map((x) => x.id)).toEqual(['10', '9', '8'])
})
