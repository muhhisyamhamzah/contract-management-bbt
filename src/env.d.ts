// Variabel lingkungan Vite yang dipakai website (diisi di .env.local, contohnya di .env.example).
interface ImportMetaEnv {
  /** Alamat backend, misalnya http://localhost:8000. Wajib diisi saat build untuk server kantor. */
  readonly VITE_API_URL?: string
}
