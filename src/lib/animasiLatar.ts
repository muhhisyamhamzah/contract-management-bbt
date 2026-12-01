// Pengaturan "Animasi latar" (gelombang mozaik). Gelombang dikembalikan atas permintaan Hisyam (1 Des 2026). Gerak
// otomatis yang berulang wajib bisa dihentikan pengguna (WCAG 2.2.2), jadi ada sakelar di halaman Profil.
// Disimpan di localStorage per browser (bukan per akun): ini soal kenyamanan mata di perangkat itu.
// Mode "kurangi gerak" di perangkat tetap mematikan semua gerak, apa pun isi pengaturan ini.

import { useSyncExternalStore } from 'react'

export const KUNCI_ANIMASI_LATAR = 'cm-bbt-animasi-latar'

const pendengar = new Set<() => void>()

function penyimpananBawaan(): Storage | undefined {
  try {
    return window.localStorage
  } catch {
    return undefined
  }
}

/** true = gelombang menyala (bawaan). Penyimpanan yang tidak bisa dibaca dianggap menyala. */
export function bacaAnimasiLatar(s: Storage | undefined = penyimpananBawaan()): boolean {
  try {
    return s?.getItem(KUNCI_ANIMASI_LATAR) !== 'mati'
  } catch {
    return true
  }
}

export function simpanAnimasiLatar(nyala: boolean, s: Storage | undefined = penyimpananBawaan()): void {
  try {
    if (nyala) s?.removeItem(KUNCI_ANIMASI_LATAR)
    else s?.setItem(KUNCI_ANIMASI_LATAR, 'mati')
  } catch {
    // Mode privat: pengaturan berlaku sampai halaman dimuat ulang saja.
  }
  for (const dengar of [...pendengar]) dengar()
}

function dengarkan(dengar: () => void): () => void {
  pendengar.add(dengar)
  return () => {
    pendengar.delete(dengar)
  }
}

/** Nilai pengaturan yang ikut berubah saat sakelar di Profil diubah. */
export function useAnimasiLatar(): boolean {
  return useSyncExternalStore(dengarkan, () => bacaAnimasiLatar(), () => true)
}
