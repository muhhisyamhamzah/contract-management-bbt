// Service worker Contract Management BBT: hanya untuk Web Push (fase 6). Tidak menyimpan halaman (tanpa cache).
// Isi pesan dari backend/app/kirim_push.py: { judul, isi, url }.

self.addEventListener('push', (event) => {
  let data = {}
  try {
    data = event.data ? event.data.json() : {}
  } catch {
    data = { isi: event.data ? event.data.text() : '' }
  }
  const judul = data.judul || 'Pengingat kontrak'
  event.waitUntil(
    self.registration.showNotification(judul, {
      body: data.isi || '',
      icon: '/favicon.png',
      data: { url: data.url || '/' },
    }),
  )
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const tujuan = new URL(event.notification.data?.url || '/', self.location.origin).href
  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((daftar) => {
      // Pakai tab website yang sudah terbuka kalau ada. navigate() ditolak untuk tab yang dibuka sebelum service
      // worker aktif; saat itu dibuka tab baru.
      const tab = daftar.find((c) => new URL(c.url).origin === self.location.origin)
      const bukaBaru = () => self.clients.openWindow(tujuan)
      if (!tab) return bukaBaru()
      return tab
        .navigate(tujuan)
        .then((c) => (c || tab).focus())
        .catch(bukaBaru)
    }),
  )
})
