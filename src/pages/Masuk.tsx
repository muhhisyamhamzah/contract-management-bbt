// Halaman Masuk: email kantor + kata sandi, dengan pembatasan percobaan masuk.
// Pesan gagal: akun tidak ditemukan, akun nonaktif, kata sandi salah, akun dikunci sementara.
// Tidak ada "lupa kata sandi" otomatis. Panel "Lupa kata sandi?" menjelaskan dua jalan (Hisyam 18 Nov 2026):
// - pengguna: admin IT membuat kata sandi sementara lewat menu Admin;
// - admin: direset admin lain; kalau tidak ada admin lain, tim IT mengganti kata sandi langsung di database.
//
// Masuk lewat backend (POST /api/auth/masuk, fase 2, 25 Nov 2026). Batas percobaan dan lama kunci ditentukan server.
// Kotak "Akun contoh" purwarupa sudah dibuang; akun contoh fiktif hanya ada di database pengembangan (seed.py --contoh).

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import Ikon from '../components/Ikon'
import IsianForm from '../components/IsianForm'
import Mozaik from '../components/Mozaik'
import TombolProses from '../components/TombolProses'
import { useData, type HasilMasuk } from '../lib/data'
import { useJudulHalaman } from '../lib/judulHalaman'
import { KELAS_ISIAN, KELAS_TOMBOL_UTAMA } from '../lib/tataLetak'

/** Pesan kesalahan masuk yang menjelaskan cara memperbaikinya. */
function pesanGagal(hasil: Exclude<HasilMasuk, { berhasil: true }>): string {
  switch (hasil.alasan) {
    case 'tidak-ada':
      return 'Email ini belum terdaftar. Periksa ejaannya, atau minta admin membuatkan akun.'
    case 'nonaktif':
      return 'Akun ini sedang dinonaktifkan. Hubungi admin untuk mengaktifkannya lagi.'
    case 'sandi':
      return `Kata sandi salah. Sisa ${hasil.sisaPercobaan} kali percobaan sebelum akun dikunci sementara.`
    case 'terkunci':
      return `Terlalu banyak percobaan gagal. Akun dikunci sementara, coba lagi dalam ${hasil.sisaDetik} detik.`
    case 'galat':
      return hasil.pesan
  }
}

function Masuk() {
  useJudulHalaman('Masuk')
  const { pengguna, sesiDimuat, pesanSesi, masuk } = useData()
  const navigate = useNavigate()
  const location = useLocation()

  const [email, setEmail] = useState('')
  const [sandi, setSandi] = useState('')
  const [lihatSandi, setLihatSandi] = useState(false)
  const [galatKolom, setGalatKolom] = useState<{ email?: string; sandi?: string }>({})
  const [galatMasuk, setGalatMasuk] = useState('')
  // Menunggu jawaban server: kiriman kedua diabaikan supaya satu salah ketik tidak terkirim dua kali.
  const [memproses, setMemproses] = useState(false)
  // Panel bantuan lupa kata sandi (tetap terlihat, tidak hilang sendiri seperti toast).
  const [bantuanSandi, setBantuanSandi] = useState(false)
  const isianEmail = useRef<HTMLInputElement>(null)
  const isianSandi = useRef<HTMLInputElement>(null)

  // Pesan sesi ("Sesi Anda sudah berakhir…") diisi sesaat SETELAH wilayah status terpasang. Wilayah yang dipasang
  // sudah berisi teks sering tidak dibacakan pembaca layar (temuan audit 26 Nov 2026).
  const [pesanSesiTampil, setPesanSesiTampil] = useState('')
  useEffect(() => {
    const jeda = setTimeout(() => setPesanSesiTampil(sesiDimuat ? pesanSesi : ''), 150)
    return () => clearTimeout(jeda)
  }, [pesanSesi, sesiDimuat])

  const tujuan = (location.state as { dari?: string } | null)?.dari ?? '/'

  if (pengguna) return <Navigate to={tujuan} replace />

  async function kirim(event: FormEvent) {
    event.preventDefault()
    if (memproses) return
    setGalatMasuk('')

    const galat: { email?: string; sandi?: string } = {}
    if (!email.trim()) galat.email = 'Isi email kantor, misalnya nama@banktanah.id.'
    else if (!/^\S+@\S+\.\S+$/.test(email.trim())) galat.email = 'Format email belum benar, misalnya nama@banktanah.id.'
    if (!sandi) galat.sandi = 'Isi kata sandi.'
    setGalatKolom(galat)
    if (galat.email) return isianEmail.current?.focus()
    if (galat.sandi) return isianSandi.current?.focus()

    setMemproses(true)
    const hasil = await masuk(email, sandi)
    setMemproses(false)
    if (!hasil.berhasil) {
      setGalatMasuk(pesanGagal(hasil))
      if (hasil.alasan === 'sandi') {
        setSandi('')
        isianSandi.current?.focus()
      }
      return
    }
    navigate(tujuan, { replace: true })
  }

  return (
    <div className="relative flex min-h-dvh flex-col bg-latar">
      <Mozaik pendek />

      {/* Dibuat ringkas supaya seluruh halaman muat di layar laptop (1366×768) tanpa scroll (2 Des 2026).
          Jarak atas di desktop mengikuti tinggi dua baris pekat mozaik (lebar kotak ikut lebar layar), jadi teks
          tidak berada di atas kotak pekat tetapi juga tidak membuang ruang. */}
      <main className="relative z-10 mx-auto flex w-full max-w-[440px] flex-1 flex-col px-5 pt-[112px] pb-6 md:pt-[min(calc((100vw-126px)/10+16px),170px)]">
        {/* Logo dan judul: logo duduk langsung di latar terang, warnanya tidak diubah */}
        <div className="flex flex-col items-center text-center">
          <img src="/logo-bbt.png" alt="Badan Bank Tanah" width={1160} height={464} fetchPriority="high" className="block h-11 w-auto md:h-12" />
          <h1 className="m-0 mt-4 text-[30px] leading-[1.05] font-extrabold tracking-[-0.035em] text-judul md:text-[36px]">
            Contract Management
          </h1>
          <p className="m-0 mt-2 text-[15px] text-teks-lembut">
            Badan Bank Tanah. Masuk dengan email kantor Anda.
          </p>
        </div>

        {/* Kartu masuk */}
        <div className="mt-6 rounded-[20px] border border-garis bg-white p-6 text-teks md:rounded-3xl md:p-7">
          {/* Judul kartu hanya untuk pembaca layar: kalimat di atas kartu sudah berkata "Masuk dengan email kantor". */}
          <h2 className="sr-only">Masuk ke akun</h2>

          {!sesiDimuat ? (
            // Token tersimpan sedang diperiksa ke server (memuat ulang halaman).
            <p role="status" className="m-0 text-teks-lembut">
              Memeriksa sesi…
            </p>
          ) : (
            <>
              {/* Pesan sesi (sesi berakhir, server tidak bisa dihubungi) bukan kesalahan isian, jadi warnanya bukan merah.
                  Wilayah status selalu terpasang (kosong, tanpa tinggi) supaya isinya dibacakan saat muncul. */}
              <div role="status">
                {pesanSesiTampil && !galatMasuk && (
                  <div className="mb-4 flex gap-2.5 rounded-xl bg-lembut px-3.5 py-3 text-[13px] font-semibold text-aksi-tua">
                    <Ikon nama="peringatan" ukuran={18} className="flex-none" />
                    {pesanSesiTampil}
                  </div>
                )}
              </div>
              <form noValidate onSubmit={kirim} className="flex flex-col gap-3.5">
                {galatMasuk && (
                  <div role="alert" className="flex gap-2.5 rounded-xl bg-hapus-latar px-3.5 py-3 text-[13px] font-semibold text-hapus-teks">
                    <Ikon nama="peringatan" ukuran={18} className="flex-none" />
                    {galatMasuk}
                  </div>
                )}

                <IsianForm id="isian-email" label="Email kantor" wajib galat={galatKolom.email}>
                  {(props) => (
                    <span className="relative flex">
                      <Ikon nama="email" ukuran={18} className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-teks-lembut" />
                      <input
                        {...props}
                        ref={isianEmail}
                        type="email"
                        spellCheck={false}
                        autoComplete="username"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        placeholder="nama@banktanah.id"
                        className={`${KELAS_ISIAN} h-12 pl-11`}
                      />
                    </span>
                  )}
                </IsianForm>

                <IsianForm id="isian-sandi" label="Kata sandi" wajib galat={galatKolom.sandi}>
                  {(props) => (
                    <span className="relative flex">
                      <Ikon nama="kunci" ukuran={18} className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-teks-lembut" />
                      <input
                        {...props}
                        ref={isianSandi}
                        type={lihatSandi ? 'text' : 'password'}
                        autoComplete="current-password"
                        value={sandi}
                        onChange={(e) => setSandi(e.target.value)}
                        className={`${KELAS_ISIAN} h-12 pr-12 pl-11`}
                      />
                      <button
                        type="button"
                        aria-label={lihatSandi ? 'Sembunyikan kata sandi' : 'Tampilkan kata sandi'}
                        aria-pressed={lihatSandi}
                        onClick={() => setLihatSandi(!lihatSandi)}
                        className="absolute top-1/2 right-0.5 flex size-11 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full border-none bg-transparent text-teks-lembut hover:text-judul"
                      >
                        <Ikon nama={lihatSandi ? 'mataTutup' : 'mata'} ukuran={18} />
                      </button>
                    </span>
                  )}
                </IsianForm>

                <TombolProses type="submit" sibuk={memproses} labelSibuk="Memproses…" className={`${KELAS_TOMBOL_UTAMA} mt-1 w-full`}>
                  Masuk
                </TombolProses>

                <div className="-my-1.5 flex flex-col items-center gap-2">
                  <button
                    type="button"
                    aria-expanded={bantuanSandi}
                    aria-controls="bantuan-sandi"
                    onClick={() => setBantuanSandi(!bantuanSandi)}
                    className="inline-flex min-h-11 cursor-pointer items-center gap-1 border-none bg-transparent px-2 text-[13px] font-semibold text-aksi underline-offset-2 hover:underline"
                  >
                    Lupa kata sandi?
                    <Ikon
                      nama="bawah"
                      ukuran={16}
                      tebal={2.5}
                      className={`transition-transform duration-150 motion-reduce:transition-none ${bantuanSandi ? 'rotate-180' : ''}`}
                    />
                  </button>
                  {bantuanSandi && (
                    <dl id="bantuan-sandi" className="m-0 flex w-full flex-col gap-3 rounded-2xl bg-latar px-4 py-3.5 text-[13px]">
                      <div className="flex flex-col gap-0.5">
                        <dt className="font-semibold text-judul">Pengguna</dt>
                        <dd className="m-0 text-teks-lembut">
                          Hubungi admin. Admin membuatkan kata sandi sementara lewat menu Admin, lalu Anda masuk dengan kata sandi itu.
                        </dd>
                      </div>
                      <div className="flex flex-col gap-0.5">
                        <dt className="font-semibold text-judul">Admin</dt>
                        <dd className="m-0 text-teks-lembut">
                          Minta admin lain mereset kata sandi Anda. Kalau tidak ada admin lain, tim IT mengganti kata sandi langsung di
                          database.
                        </dd>
                      </div>
                    </dl>
                  )}
                </div>
              </form>
            </>
          )}
        </div>
      </main>
    </div>
  )
}

export default Masuk
