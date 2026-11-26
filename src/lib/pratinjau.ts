// Keputusan pratinjau dokumen di website, disamakan dengan server (backend/app/routers/dokumen.py,
// JENIS_TAMPIL_LANGSUNG): yang dinilai tipe isi file, bukan akhiran nama. File bernama .pdf yang isinya bukan PDF
// dikirim server sebagai unduhan, jadi tidak boleh dicoba ditampilkan di pratinjau.

/** Tipe isi yang ditampilkan langsung oleh server dan browser. SVG tidak: server mengirimnya sebagai unduhan. */
const TIPE_BISA_DIPRATINJAU = new Set(['application/pdf', 'image/png', 'image/jpeg', 'image/gif', 'image/webp'])

export function bisaDipratinjau(dokumen: { nama: string; tipeIsi: string }): boolean {
  const tipe = dokumen.tipeIsi.split(';')[0].trim().toLowerCase()
  return TIPE_BISA_DIPRATINJAU.has(tipe)
}
