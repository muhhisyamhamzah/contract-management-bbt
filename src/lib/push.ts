// Web Push di browser ini (fase 6): service worker public/sw.js + langganan di backend (/api/push/*).
// Pengingatnya dikirim backend/kirim_pengingat.py. Notifikasi perangkat butuh izin browser (beda dengan email).

import { api } from './api'

/**
 * - tidak-didukung: browser tanpa Service Worker/Push (misalnya Safari iPhone yang belum ditambahkan ke Layar Utama)
 * - server-belum: kunci VAPID belum diisi di backend/.env
 * - ditolak: pengguna atau browser memblokir notifikasi untuk situs ini
 * - mati: belum berlangganan di browser ini
 * - aktif: sudah berlangganan dan tercatat untuk akun yang sedang masuk
 */
export type KeadaanPush = 'tidak-didukung' | 'server-belum' | 'ditolak' | 'mati' | 'aktif'

const ALAMAT_SW = '/sw.js'

/** Kunci publik VAPID (base64url tanpa padding) menjadi byte untuk pushManager.subscribe. */
export function kunciKeBytes(base64url: string): Uint8Array<ArrayBuffer> {
  const padding = '='.repeat((4 - (base64url.length % 4)) % 4)
  const teks = atob((base64url + padding).replace(/-/g, '+').replace(/_/g, '/'))
  return Uint8Array.from(teks, (c) => c.charCodeAt(0))
}

function didukung(): boolean {
  return typeof window !== 'undefined' && 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window
}

async function ambilKunci(): Promise<string | null> {
  return (await api<{ kunci: string | null }>('/api/push/kunci-publik')).kunci
}

async function simpanDiServer(langganan: PushSubscription): Promise<void> {
  await api('/api/push/langganan', 'POST', langganan.toJSON())
}

/** Keadaan notifikasi perangkat untuk akun yang sedang masuk. */
export async function bacaKeadaanPush(): Promise<KeadaanPush> {
  if (!didukung()) return 'tidak-didukung'
  if (!(await ambilKunci())) return 'server-belum'
  if (Notification.permission === 'denied') return 'ditolak'
  const daftar = await navigator.serviceWorker.getRegistration('/')
  const langganan = await daftar?.pushManager.getSubscription()
  if (!langganan || Notification.permission !== 'granted') return 'mati'
  // Dicatat ulang untuk akun ini (aman diulang): langganan browser bisa saja tercatat untuk akun lain.
  await simpanDiServer(langganan)
  return 'aktif'
}

/** Meminta izin, berlangganan, lalu mencatat langganan di backend. */
export async function aktifkanPush(): Promise<KeadaanPush> {
  if (!didukung()) return 'tidak-didukung'
  const kunci = await ambilKunci()
  if (!kunci) return 'server-belum'
  const izin = await Notification.requestPermission()
  if (izin === 'denied') return 'ditolak'
  if (izin !== 'granted') return 'mati'
  await navigator.serviceWorker.register(ALAMAT_SW)
  const daftar = await navigator.serviceWorker.ready
  // Langganan lama dengan kunci server berbeda (kunci VAPID diganti) harus dilepas dulu.
  const lama = await daftar.pushManager.getSubscription()
  if (lama) await lama.unsubscribe()
  const langganan = await daftar.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: kunciKeBytes(kunci) })
  await simpanDiServer(langganan)
  return 'aktif'
}

/** Berhenti berlangganan di browser ini dan menghapusnya di backend. Tidak pernah melempar galat. */
export async function matikanPush(): Promise<void> {
  try {
    if (!didukung()) return
    const daftar = await navigator.serviceWorker.getRegistration('/')
    const langganan = await daftar?.pushManager.getSubscription()
    if (!langganan) return
    await api('/api/push/langganan', 'DELETE', { endpoint: langganan.endpoint }).catch(() => {})
    await langganan.unsubscribe()
  } catch {
    // Browser menolak melepas langganan: biarkan; backend menghapusnya saat layanan push menjawab 410.
  }
}
