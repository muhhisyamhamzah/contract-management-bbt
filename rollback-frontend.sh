#!/bin/bash
# rollback-frontend.sh - kembalikan frontend di server ke versi sebelum deploy terakhir (versi Mac dari
# rollback-frontend.ps1 Sismon). Backend dan database tidak diubah; backup database ada di /srv/kontrak/backup.
# Pemakaian: ./rollback-frontend.sh

cd "$(dirname "$0")" || exit 1
[ -f deploy/server.conf ] || { echo 'deploy/server.conf belum ada. Salin dari deploy/server.conf.contoh.'; exit 1; }
# shellcheck source=/dev/null
. deploy/server.conf

ssh "$SERVER" 'test -d /srv/kontrak/web-lama || { echo "Tidak ada versi lama yang tersimpan."; exit 1; }; rm -rf /srv/kontrak/web && mv /srv/kontrak/web-lama /srv/kontrak/web && echo "Frontend dikembalikan ke versi sebelumnya."' \
  || { printf '\033[31mRollback gagal.\033[0m\n'; exit 1; }
printf '\033[32mSelesai. Buka aplikasinya lalu tekan Cmd+Shift+R.\033[0m\n'
