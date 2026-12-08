#!/bin/bash
# deploy.sh - kirim update Contract Management ke server kantor dengan satu perintah (versi Mac dari deploy.ps1 Sismon).
#
# Pemakaian (Terminal, di folder proyek):
#   ./deploy.sh                    # cara biasa
#   ./deploy.sh --paksa-backend    # update backend walau folder backend/ tidak berubah
#
# Alamat server dibaca dari deploy/server.conf (tidak di-commit; contohnya deploy/server.conf.contoh).
#
# Urutan kerjanya:
#   1. Cek tidak ada perubahan yang belum di-commit, dan .env.production benar
#   2. git pull  (ambil perubahan teman)
#   3. git push  (kirim commit kamu ke GitHub)
#   4. Tes dan build frontend (tes wajib lolos; Sismon tidak menjalankan tes di sini)
#   5. Server: git pull, lalu update backend HANYA kalau folder backend/ berubah
#      (backup database -> pip install -> alembic upgrade -> restart), lewat deploy/update-server.sh
#   6. Kirim frontend ke server (versi lama disimpan di /srv/kontrak/web-lama untuk rollback-frontend.sh)

PAKSA_BACKEND=tidak
for arg in "$@"; do
  case "$arg" in
    --paksa-backend) PAKSA_BACKEND=ya ;;
    *) echo "Pilihan tidak dikenal: $arg (yang ada: --paksa-backend)"; exit 1 ;;
  esac
done

langkah() { printf '\n\033[36m== %s ==\033[0m\n' "$1"; }
gagal() { printf '\n\033[31mGAGAL: %s\033[0m\n' "$1"; exit 1; }

cd "$(dirname "$0")" || exit 1

if [ ! -f deploy/server.conf ]; then
  gagal 'deploy/server.conf belum ada. Salin dari deploy/server.conf.contoh lalu isi SERVER dan ALAMAT_APP.'
fi
# shellcheck source=/dev/null
. deploy/server.conf
[ -n "$SERVER" ] || gagal 'SERVER kosong di deploy/server.conf.'

# ---------------------------------------------------------------------------
langkah '1/6 Cek perubahan yang belum di-commit'
BELUM=$(git status --porcelain)
if [ -n "$BELUM" ]; then
  echo "$BELUM" | sed 's/^/  /'
  gagal 'Masih ada perubahan yang belum di-commit. Jalankan: git add .  lalu  git commit -m "pesan"  , kemudian ulangi ./deploy.sh. Server TIDAK diubah.'
fi
if ! grep -qx 'VITE_API_URL=' .env.production 2>/dev/null; then
  gagal '.env.production harus berisi satu baris: VITE_API_URL=  (kosong, supaya frontend memanggil /api di alamat yang sama). Server TIDAK diubah.'
fi
echo '  Bersih. VITE_API_URL kosong: frontend memanggil backend di alamat yang sama. OK.'

# ---------------------------------------------------------------------------
langkah '2/6 Ambil perubahan terbaru dari GitHub (git pull)'
git pull --ff-only || gagal 'git pull gagal (mungkin ada konflik). Server TIDAK diubah.'

# ---------------------------------------------------------------------------
langkah '3/6 Kirim commit kamu ke GitHub (git push)'
git push || gagal 'git push gagal. Server TIDAK diubah.'

# ---------------------------------------------------------------------------
langkah '4/6 Tes dan build frontend'
npm ci --no-audit --no-fund || gagal 'npm ci gagal. Server TIDAK diubah.'
npm test || gagal 'Tes frontend gagal. Perbaiki dulu. Server TIDAK diubah.'
npm run build || gagal 'Build gagal. Perbaiki error di atas dulu. Server TIDAK diubah.'

# ---------------------------------------------------------------------------
langkah '5/6 Update backend di server'
# \$ supaya $ dibaca bash di server, bukan di Mac.
# Penanda /srv/kontrak/.backend-belum-selesai (tinjauan akhir 4 Des 2026): git pull di server sudah jalan sebelum
# update-server.sh, jadi kalau update gagal, deploy berikutnya melihat backend/ "tidak berubah". Selama penanda
# masih ada, update backend dipaksa sampai berhasil.
ssh -t "$SERVER" "cd /srv/kontrak/app && LAMA=\$(git rev-parse HEAD) && git pull --ff-only && \
  if [ $PAKSA_BACKEND = ya ] || [ -f /srv/kontrak/.backend-belum-selesai ] || ! git diff --quiet \$LAMA HEAD -- backend; then \
    touch /srv/kontrak/.backend-belum-selesai && bash deploy/update-server.sh && rm -f /srv/kontrak/.backend-belum-selesai; \
  else echo 'Backend tidak berubah, dilewati.'; fi" \
  || gagal 'Update di server gagal. Frontend BELUM dikirim, jadi aplikasi masih versi lama. Perbaiki penyebabnya lalu jalankan ./deploy.sh lagi: update backend akan diulang otomatis.'

# ---------------------------------------------------------------------------
langkah '6/6 Kirim frontend ke server'
ssh "$SERVER" 'rm -rf /tmp/kontrak-web-baru' || gagal 'Tidak bisa menghubungi server. Frontend lama masih utuh.'
scp -r -q dist "$SERVER:/tmp/kontrak-web-baru" || gagal 'Mengirim frontend gagal. Versi lama di server masih utuh.'
# Tab yang dibuka sebelum deploy masih meminta file halaman lama ("Importing a module script failed", 8 Des 2026).
# File aset lama ikut disalin tanpa menimpa yang baru, dan baru dibuang setelah 7 hari.
ssh "$SERVER" 'cp -Rpn /srv/kontrak/web/assets/. /tmp/kontrak-web-baru/assets/ 2>/dev/null || true; find /tmp/kontrak-web-baru/assets -type f -mtime +7 -delete' \
  || gagal 'Menyalin file aset lama gagal. Versi lama di server masih utuh.'
ssh "$SERVER" 'rm -rf /srv/kontrak/web-lama && mv /srv/kontrak/web /srv/kontrak/web-lama && mv /tmp/kontrak-web-baru /srv/kontrak/web' \
  || gagal 'Memasang frontend gagal. Cek /srv/kontrak/web dan /srv/kontrak/web-lama di server.'

printf '\n\033[32mSELESAI. Buka %s lalu tekan Cmd+Shift+R.\033[0m\n' "${ALAMAT_APP:-alamat website}"
echo 'Kalau versi baru bermasalah, kembalikan dengan: ./rollback-frontend.sh'
