// Keputusan pratinjau dokumen di website, disamakan dengan server (backend/app/routers/dokumen.py,
// JENIS_TAMPIL_LANGSUNG): yang dinilai tipe isi file, bukan akhiran nama. File bernama .pdf yang isinya bukan PDF
// dikirim server sebagai unduhan, jadi tidak boleh dicoba ditampilkan di pratinjau.

/** Tipe isi yang ditampilkan langsung oleh server dan browser. SVG tidak: server mengirimnya sebagai unduhan. */
const TIPE_BISA_DIPRATINJAU = new Set(['application/pdf', 'image/png', 'image/jpeg', 'image/gif', 'image/webp'])

function tipeDasar(tipeIsi: string): string {
  return tipeIsi.split(';')[0].trim().toLowerCase()
}

export function bisaDipratinjau(dokumen: { nama: string; tipeIsi: string }): boolean {
  return TIPE_BISA_DIPRATINJAU.has(tipeDasar(dokumen.tipeIsi))
}

/**
 * Alamat untuk <iframe> pratinjau. PDF diberi parameter penampil PDF browser (dikenal Chrome, Edge, dan Firefox):
 * toolbar gelap dan panel thumbnail disembunyikan, halaman selebar kotak (1 Des 2026). Zoom, cetak, dan unduh tetap
 * lewat tombol "Buka di tab baru" dan "Unduh". Bagian setelah # tidak dikirim ke server, jadi tanda tangan tautan
 * (disk maupun R2) tidak berubah.
 */
export function alamatPratinjau(url: string, tipeIsi: string): string {
  return tipeDasar(tipeIsi) === 'application/pdf' ? `${url}#toolbar=0&navpanes=0&view=FitH` : url
}
