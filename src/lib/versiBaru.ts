// Muat ulang sekali saat file halaman versi lama sudah tidak ada (8 Des 2026).
//
// Halaman dipecah per file (lazy di App.tsx). Tab yang dibuka sebelum deploy masih meminta nama file lama, yang sudah
// diganti deploy: browser menampilkan "Importing a module script failed". Vite mengirim event vite:preloadError untuk
// kegagalan ini (main.tsx); halaman dimuat ulang sekali supaya memakai versi baru. Catatan waktu di sessionStorage
// mencegah muat ulang berulang kalau penyebabnya lain (jaringan putus, server mati): yang kedua dalam JEDA dibiarkan.

export const KUNCI_MUAT_ULANG = 'kontrak:muat-ulang-versi-baru'
export const JEDA_MUAT_ULANG_MS = 10_000

/** true kalau halaman boleh dimuat ulang sekarang (waktunya langsung dicatat). */
export function bolehMuatUlang(penyimpanan: Storage, sekarang: number): boolean {
  try {
    const terakhir = Number(penyimpanan.getItem(KUNCI_MUAT_ULANG))
    if (Number.isFinite(terakhir) && terakhir > 0 && sekarang - terakhir < JEDA_MUAT_ULANG_MS) return false
    penyimpanan.setItem(KUNCI_MUAT_ULANG, String(sekarang))
    return true
  } catch {
    // Tanpa catatan tidak ada cara mencegah putaran: biarkan galat tampil.
    return false
  }
}
