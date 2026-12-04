import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  API_URL,
  alamatApi,
  alamatTautan,
  BATAS_TUNGGU_UNGGAH_MS,
  GalatApi,
  PESAN_TANPA_SERVER,
  PESAN_WAKTU_HABIS,
  ambilToken,
  api,
  hapusToken,
  pesanGalat,
  pesanGalatUnggah,
  pesanKolom,
  saatSesiHabis,
  sesiBerganti,
  simpanToken,
} from './api'

/** sessionStorage tiruan (lingkungan uji node tidak punya sessionStorage). */
function penyimpananPalsu() {
  const isi = new Map<string, string>()
  return {
    getItem: (k: string) => isi.get(k) ?? null,
    setItem: (k: string, v: string) => void isi.set(k, v),
    removeItem: (k: string) => void isi.delete(k),
  }
}

function jawabJson(status: number, badan: unknown) {
  return new Response(JSON.stringify(badan), { status, headers: { 'Content-Type': 'application/json' } })
}

let fetchPalsu: ReturnType<typeof vi.fn>

beforeEach(() => {
  vi.stubGlobal('sessionStorage', penyimpananPalsu())
  fetchPalsu = vi.fn()
  vi.stubGlobal('fetch', fetchPalsu)
})

afterEach(() => {
  hapusToken()
  vi.unstubAllGlobals()
})

describe('api()', () => {
  it('mengirim token sebagai Bearer kalau sudah masuk', async () => {
    simpanToken('tkn-contoh')
    fetchPalsu.mockResolvedValue(jawabJson(200, { status: 'ok' }))
    await api('/api/cek')
    const [alamat, opsi] = fetchPalsu.mock.calls[0]
    expect(alamat).toBe(`${API_URL}/api/cek`)
    expect(opsi.headers.Authorization).toBe('Bearer tkn-contoh')
  })

  it('tidak mengirim Authorization kalau belum masuk', async () => {
    fetchPalsu.mockResolvedValue(jawabJson(200, { status: 'ok' }))
    await api('/api/cek')
    expect(fetchPalsu.mock.calls[0][1].headers.Authorization).toBeUndefined()
  })

  it('mengirim isi sebagai JSON dengan Content-Type', async () => {
    fetchPalsu.mockResolvedValue(jawabJson(200, {}))
    const isi = { email: 'contoh@banktanah.id', sandi: 'x' }
    await api('/api/auth/masuk', 'POST', isi)
    const opsi = fetchPalsu.mock.calls[0][1]
    expect(opsi.method).toBe('POST')
    expect(opsi.headers['Content-Type']).toBe('application/json')
    expect(JSON.parse(opsi.body)).toEqual(isi)
  })

  it('mengembalikan isi jawaban yang berhasil', async () => {
    fetchPalsu.mockResolvedValue(jawabJson(200, { status: 'ok' }))
    await expect(api('/api/cek')).resolves.toEqual({ status: 'ok' })
  })

  it('membaca galat backend menjadi GalatApi', async () => {
    fetchPalsu.mockResolvedValue(jawabJson(401, { detail: 'Kata sandi salah.', kode: 'SANDI_SALAH', sisaPercobaan: 3 }))
    const e = await api('/api/auth/masuk', 'POST', {}).catch((x) => x)
    expect(e).toBeInstanceOf(GalatApi)
    expect(e).toMatchObject({ status: 401, kode: 'SANDI_SALAH', message: 'Kata sandi salah.', sisaPercobaan: 3, kolom: {} })
  })

  it('membaca kolom dari galat isian 422', async () => {
    fetchPalsu.mockResolvedValue(
      jawabJson(422, {
        detail: 'Periksa lagi isian yang ditandai.',
        kode: 'ISIAN_TIDAK_SAH',
        kolom: { sandiLama: 'Kata sandi saat ini salah.' },
      }),
    )
    const e = await api('/api/auth/ganti-sandi', 'POST', {}).catch((x) => x)
    expect(pesanKolom(e, 'sandiLama')).toBe('Kata sandi saat ini salah.')
    expect(pesanKolom(e, 'nama')).toBe('')
  })

  it('membaca sisaDetik dari galat 423', async () => {
    fetchPalsu.mockResolvedValue(jawabJson(423, { detail: 'Dikunci.', kode: 'TERKUNCI', sisaDetik: 120 }))
    const e = await api('/api/auth/masuk', 'POST', {}).catch((x) => x)
    expect(e).toMatchObject({ status: 423, kode: 'TERKUNCI', sisaDetik: 120 })
  })

  it('gagal jaringan menjadi GalatApi status 0 dengan pesan tanpa server', async () => {
    fetchPalsu.mockRejectedValue(new TypeError('Failed to fetch'))
    const e = await api('/api/cek').catch((x) => x)
    expect(e).toBeInstanceOf(GalatApi)
    expect(e).toMatchObject({ status: 0, kode: 'TANPA_SERVER', message: PESAN_TANPA_SERVER })
  })

  it('jawaban galat bukan JSON memberi pesan umum', async () => {
    fetchPalsu.mockResolvedValue(new Response('<html>Bad Gateway</html>', { status: 502 }))
    const e = await api('/api/cek').catch((x) => x)
    expect(e).toMatchObject({
      status: 502,
      kode: 'GALAT_SERVER',
      message: 'Terjadi galat di server (502). Coba lagi sebentar lagi.',
    })
  })

  it('401 saat membawa token: token dihapus dan pendengar sesi habis dipanggil sekali', async () => {
    simpanToken('tkn-lama')
    const dengar = vi.fn()
    const berhenti = saatSesiHabis(dengar)
    fetchPalsu.mockResolvedValue(jawabJson(401, { detail: 'Sesi berakhir.', kode: 'PERLU_MASUK' }))
    await api('/api/auth/saya').catch(() => {})
    expect(ambilToken()).toBeNull()
    expect(dengar).toHaveBeenCalledTimes(1)
    berhenti()
  })

  it('401 tanpa token (salah sandi saat masuk) tidak memanggil pendengar sesi habis', async () => {
    const dengar = vi.fn()
    const berhenti = saatSesiHabis(dengar)
    fetchPalsu.mockResolvedValue(jawabJson(401, { detail: 'Kata sandi salah.', kode: 'SANDI_SALAH', sisaPercobaan: 4 }))
    await api('/api/auth/masuk', 'POST', {}).catch(() => {})
    expect(dengar).not.toHaveBeenCalled()
    berhenti()
  })

  it('pendengar yang sudah berhenti tidak dipanggil lagi', async () => {
    const dengar = vi.fn()
    saatSesiHabis(dengar)()
    simpanToken('tkn-lama')
    fetchPalsu.mockResolvedValue(jawabJson(401, { detail: 'Sesi berakhir.', kode: 'PERLU_MASUK' }))
    await api('/api/auth/saya').catch(() => {})
    expect(dengar).not.toHaveBeenCalled()
  })
})

describe('sesi berganti dan batas waktu (tinjauan akhir)', () => {
  it('jawaban yang tiba setelah token berganti (misalnya Keluar) dibuang dengan kode SESI_BERGANTI', async () => {
    simpanToken('tkn-a')
    let selesai!: (r: Response) => void
    fetchPalsu.mockReturnValue(new Promise<Response>((r) => (selesai = r)))
    const janji = api('/api/auth/ganti-sandi', 'POST', {}).catch((x) => x)
    hapusToken() // pengguna menekan Keluar selagi permintaan berjalan
    selesai(jawabJson(200, { token: 'tkn-baru-milik-sesi-lama' }))
    const e = await janji
    expect(e).toBeInstanceOf(GalatApi)
    expect((e as GalatApi).kode).toBe('SESI_BERGANTI')
    expect(sesiBerganti(e)).toBe(true)
    expect(sesiBerganti(new GalatApi(401, { kode: 'PERLU_MASUK' }))).toBe(false)
    expect(ambilToken()).toBeNull()
  })

  it('401 untuk token lama setelah orang lain masuk tidak memanggil pendengar sesi habis dan tidak menghapus token baru', async () => {
    simpanToken('tkn-lama')
    const dengar = vi.fn()
    const berhenti = saatSesiHabis(dengar)
    let selesai!: (r: Response) => void
    fetchPalsu.mockReturnValue(new Promise<Response>((r) => (selesai = r)))
    const janji = api('/api/auth/saya').catch((x) => x)
    simpanToken('tkn-orang-lain')
    selesai(jawabJson(401, { detail: 'Sesi berakhir.', kode: 'PERLU_MASUK' }))
    const e = await janji
    expect((e as GalatApi).kode).toBe('SESI_BERGANTI')
    expect(dengar).not.toHaveBeenCalled()
    expect(ambilToken()).toBe('tkn-orang-lain')
    berhenti()
  })

  it('setiap permintaan membawa signal batas waktu', async () => {
    fetchPalsu.mockResolvedValue(jawabJson(200, {}))
    await api('/api/cek')
    expect(fetchPalsu.mock.calls[0][1].signal).toBeInstanceOf(AbortSignal)
  })

  it('server yang tidak menjawab sampai batas waktu menjadi GalatApi WAKTU_HABIS', async () => {
    fetchPalsu.mockRejectedValue(new DOMException('signal timed out', 'TimeoutError'))
    const e = await api('/api/auth/saya').catch((x) => x)
    expect(e).toMatchObject({ status: 0, kode: 'WAKTU_HABIS', message: PESAN_WAKTU_HABIS })
  })
})

describe('token', () => {
  it('disimpan di sessionStorage', () => {
    simpanToken('tkn-a')
    expect(sessionStorage.getItem('cm-bbt-token')).toBe('tkn-a')
    expect(ambilToken()).toBe('tkn-a')
  })

  it('sessionStorage yang melempar galat tidak membuat aplikasi gagal; token tetap tersimpan di memori', () => {
    const rusak = () => {
      throw new Error('penyimpanan tidak tersedia')
    }
    vi.stubGlobal('sessionStorage', { getItem: rusak, setItem: rusak, removeItem: rusak })
    simpanToken('tkn-memori')
    expect(ambilToken()).toBe('tkn-memori')
    hapusToken()
    expect(ambilToken()).toBeNull()
  })
})

describe('pesanGalat()', () => {
  it('memberi pesan GalatApi, Error biasa, dan cadangan untuk nilai lain', () => {
    expect(pesanGalat(new GalatApi(401, { detail: 'Akun ini nonaktif.', kode: 'AKUN_NONAKTIF' }))).toBe('Akun ini nonaktif.')
    expect(pesanGalat(new Error('x'))).toBe('x')
    expect(pesanGalat('aneh')).toBe('Terjadi galat. Coba lagi.')
  })
})

describe('unggahan, Idempotency-Key, dan batas tunggu (fase 3B)', () => {
  it('FormData dikirim tanpa Content-Type dan apa adanya', async () => {
    const isi = new FormData()
    isi.append('data', '{}')
    fetchPalsu.mockResolvedValue(jawabJson(201, {}))
    await api('/api/kontrak', 'POST', isi)
    const opsi = fetchPalsu.mock.calls[0][1]
    expect(opsi.body).toBe(isi)
    expect(opsi.headers['Content-Type']).toBeUndefined()
  })

  it('opsi.kunci menjadi header Idempotency-Key', async () => {
    fetchPalsu.mockResolvedValue(jawabJson(201, {}))
    await api('/api/kontrak', 'POST', new FormData(), { kunci: 'kunci-1' })
    expect(fetchPalsu.mock.calls[0][1].headers['Idempotency-Key']).toBe('kunci-1')
  })

  it('batas tunggu unggahan memakai opsi.batasMs', async () => {
    const timeout = vi.spyOn(AbortSignal, 'timeout')
    fetchPalsu.mockResolvedValue(jawabJson(200, {}))
    await api('/api/x', 'POST', new FormData(), { batasMs: BATAS_TUNGGU_UNGGAH_MS })
    expect(BATAS_TUNGGU_UNGGAH_MS).toBe(300_000)
    expect(timeout).toHaveBeenCalledWith(300_000)
    timeout.mockRestore()
  })

  it('MASIH_DIPROSES dengan kunci diulang dengan kunci yang sama sampai berhasil', async () => {
    vi.useFakeTimers()
    try {
      fetchPalsu
        .mockResolvedValueOnce(jawabJson(409, { detail: 'diproses', kode: 'MASIH_DIPROSES' }))
        .mockResolvedValueOnce(jawabJson(201, { id: '7' }))
      const janji = api('/api/kontrak', 'POST', new FormData(), { kunci: 'k-1' })
      await vi.advanceTimersByTimeAsync(1500)
      await expect(janji).resolves.toEqual({ id: '7' })
      expect(fetchPalsu.mock.calls.map((c) => c[1].headers['Idempotency-Key'])).toEqual(['k-1', 'k-1'])
    } finally {
      vi.useRealTimers()
    }
  })

  it('MASIH_DIPROSES diulang paling banyak 3 kali lalu galatnya dilempar', async () => {
    vi.useFakeTimers()
    try {
      fetchPalsu.mockImplementation(async () => jawabJson(409, { detail: 'diproses', kode: 'MASIH_DIPROSES' }))
      const janji = api('/api/kontrak', 'POST', new FormData(), { kunci: 'k-1' }).catch((x) => x)
      await vi.advanceTimersByTimeAsync(1500 * 4)
      const e = await janji
      expect(e).toBeInstanceOf(GalatApi)
      expect((e as GalatApi).kode).toBe('MASIH_DIPROSES')
      expect(fetchPalsu).toHaveBeenCalledTimes(4)
    } finally {
      vi.useRealTimers()
    }
  })

  it('MASIH_DIPROSES tanpa kunci tidak diulang', async () => {
    fetchPalsu.mockResolvedValue(jawabJson(409, { detail: 'diproses', kode: 'MASIH_DIPROSES' }))
    const e = await api('/api/x', 'POST', {}).catch((x) => x)
    expect((e as GalatApi).kode).toBe('MASIH_DIPROSES')
    expect(fetchPalsu).toHaveBeenCalledTimes(1)
  })

  it('pesanGalatUnggah memakai detail 413 dari server', () => {
    const e = new GalatApi(413, { detail: 'Ukuran file melebihi 25 MB.', kode: 'BERKAS_TERLALU_BESAR' })
    expect(pesanGalatUnggah(e)).toBe('Ukuran file melebihi 25 MB.')
    expect(pesanGalatUnggah(new GalatApi(0, null))).toBe(PESAN_TANPA_SERVER)
  })
})

// Alamat backend seperti Sismon (4 Des 2026): VITE_API_URL kosong di .env.production = backend di alamat yang sama
// dengan halaman, jadi alamat website bisa diganti tim IT tanpa build ulang.
describe('alamat backend', () => {
  it('tidak diisi (pengembangan): localhost:8000', () => {
    expect(alamatApi(undefined)).toBe('http://localhost:8000')
  })

  it('diisi kosong (server kantor): alamat yang sama dengan halaman', () => {
    expect(alamatApi('')).toBe('')
  })

  it('diisi alamat: garis miring di akhir dibuang', () => {
    expect(alamatApi('https://api.contoh.id/')).toBe('https://api.contoh.id')
  })

  it('tautan file berupa jalur mendapat alamat backend, tautan lengkap (R2) dibiarkan', () => {
    expect(alamatTautan('/api/berkas/7?tanda=x')).toBe(`${API_URL}/api/berkas/7?tanda=x`)
    expect(alamatTautan('https://r2.contoh/berkas?x=1')).toBe('https://r2.contoh/berkas?x=1')
  })
})
