// Status "sudah dibaca" lonceng di backend (GET/POST /api/notifikasi/dibaca, fase 6), supaya sama di HP dan laptop.
// Fungsi murni di sini; panggilan jaringannya di PenyediaData.

/** Batas backend: paling banyak 500 id per kiriman (IsianDibaca di backend/app/schemas.py). */
export const MAKS_ID_PER_KIRIMAN = 500

/** Id yang belum ada di `lama`, tanpa ganda. Kosong berarti tidak perlu mengirim apa pun. */
export function idBaru(lama: ReadonlySet<string>, ids: string[]): string[] {
  return [...new Set(ids)].filter((id) => !lama.has(id))
}

/** Membagi id menjadi beberapa kiriman sesuai batas backend. */
export function bagiKiriman(ids: string[], ukuran: number = MAKS_ID_PER_KIRIMAN): string[][] {
  const hasil: string[][] = []
  for (let i = 0; i < ids.length; i += ukuran) hasil.push(ids.slice(i, i + ukuran))
  return hasil
}
