import { expect, it } from 'vitest'
import { riwayatTerlihat } from './riwayat'

const catatan = { id: '1', waktu: '2026-11-26T09:00:00+07:00', oleh: 'Wahyu Contoh', aksi: 'ubah' as const, rincian: 'x', kontrakId: '1' }

it('riwayat kontrak lain tidak ditampilkan saat saringan berganti (temuan tinjauan 3B)', () => {
  const keadaan = { kunci: '1|100', daftar: [catatan], berikutnya: null, galat: '' }
  expect(riwayatTerlihat(keadaan, '1|100')).toEqual({ daftar: [catatan], dimuat: true, galat: '', adaLagi: false })
  expect(riwayatTerlihat(keadaan, '2|100')).toEqual({ daftar: [], dimuat: false, galat: '', adaLagi: false })
  expect(riwayatTerlihat({ ...keadaan, galat: 'putus', daftar: [] }, '2|100').galat).toBe('')
})
