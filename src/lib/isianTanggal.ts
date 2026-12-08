// Kotak tanggal yang tidak ditulis ulang selama diketik (8 Des 2026). Di Safari, kotak <input type="date"> yang
// nilainya dikendalikan React kehilangan ketikan tahun: setiap angka memicu render, React menulis ulang nilai, dan
// Safari mengulang isian tahun ("31/12/202" + 6 kembali ke 0202). Nilai hanya disamakan saat kotak tidak difokus.

/** Samakan isi kotak dengan `nilai` kecuali kotak sedang diketik. Hasil: true kalau isi kotak diubah. */
export function samakanIsianTanggal(kotak: { value: string }, nilai: string, sedangDiketik: boolean): boolean {
  if (sedangDiketik || kotak.value === nilai) return false
  kotak.value = nilai
  return true
}
