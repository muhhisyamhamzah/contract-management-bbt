// Pilihan alasan saat admin menonaktifkan akun (Hisyam 19 Nov 2026) sekarang hanya ada di backend
// (`ALASAN_NONAKTIF` di backend/app/aturan_akun.py) dan diminta lewat GET /api/akun/alasan-nonaktif (fase 5).

// --- Email pengingat (permintaan atasan, 20 Nov 2026) ---
// Pengingat 3, 2, 1 bulan juga dikirim ke email. Pengguna masuk dengan email kantor, lalu pengingat diteruskan
// ke email pribadinya (misalnya Gmail) kalau diisi. Tidak perlu izin apa pun: langsung aktif.
// Alamatnya disimpan lewat PUT /api/akun/{id}/email-notifikasi (fase 5); pengirimannya dibuat di fase 6.
// cekEmailNotifikasi sama dengan backend (app/aturan_akun.py), supaya pesannya sama di browser dan server.

/** Alamat yang menerima email pengingat untuk akun ini. */
export function alamatPengingat(akun: { email: string; emailNotifikasi?: string }): string {
  return akun.emailNotifikasi?.trim() || akun.email
}

/** Pesan kesalahan untuk isian email pengingat, atau kosong kalau benar. Isian kosong boleh. */
export function cekEmailNotifikasi(teks: string, emailKantor?: string): string {
  const isi = teks.trim()
  if (!isi) return ''
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(isi)) return 'Format email belum benar, misalnya nama.anda@gmail.com.'
  if (emailKantor && isi.toLowerCase() === emailKantor.toLowerCase())
    return 'Ini sama dengan email kantor. Isi email pribadi, atau kosongkan.'
  return ''
}
