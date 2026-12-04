#!/bin/bash
# Dijalankan DI SERVER oleh deploy.sh (lewat SSH), setelah git pull di /srv/kontrak/app,
# dan hanya kalau folder backend/ berubah (atau deploy.sh --paksa-backend). Meniru deploy/update-server.sh Sismon.
set -e
# File backup hanya bisa dibaca pemiliknya (server dipakai bersama).
umask 077

BACKEND=/srv/kontrak/app/backend
BACKUP=/srv/kontrak/backup
SIMPAN_BACKUP=20   # berapa backup terakhir yang disimpan

mkdir -p "$BACKUP"

echo "[server] 1/4 Backup database..."
FILE="$BACKUP/sebelum-update-$(date +%Y%m%d-%H%M%S).dump"
# Tanpa sudo: database dimiliki user PostgreSQL `bbt` (sama dengan user server), koneksi lokal tanpa kata sandi.
pg_dump -Fc contract_management_bbt > "$FILE"
echo "         tersimpan: $FILE"
ls -1t "$BACKUP"/sebelum-update-*.dump | tail -n +$((SIMPAN_BACKUP + 1)) | xargs -r rm --

echo "[server] 2/4 Pasang library Python..."
cd "$BACKEND"
.venv/bin/pip install -q -r requirements.txt

echo "[server] 3/4 Perbarui struktur database (alembic)..."
.venv/bin/alembic upgrade head

echo "[server] 4/4 Restart backend..."
sudo systemctl restart kontrak
for _ in $(seq 1 15); do
  if curl -fs http://127.0.0.1:8001/api/cek > /dev/null; then
    echo "[server] Backend hidup kembali."
    exit 0
  fi
  sleep 1
done

echo "[server] Backend TIDAK merespons setelah restart."
echo "         Lihat penyebabnya: sudo journalctl -u kontrak -n 40 --no-pager"
echo "         Database sebelum update ada di: $FILE"
exit 1
