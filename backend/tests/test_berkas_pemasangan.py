"""Berkas pemasangan di server kantor (folder deploy/ di root repo), meniru Sismon.

Nama tetap: folder /srv/kontrak, layanan
systemd `kontrak`, port 8001 (Sismon memakai 8000), database `contract_management_bbt`.
"""
import re
import shutil
import subprocess
from pathlib import Path

from app.config import Pengaturan

DEPLOY = Path(__file__).resolve().parents[2] / "deploy"


def baca(nama: str) -> str:
    return (DEPLOY / nama).read_text(encoding="utf-8")


def test_layanan_di_port_8001_hanya_lokal():
    s = baca("kontrak.service")
    assert "--host 127.0.0.1 --port 8001" in s
    assert re.search(r"^User=(?!root$)\S+$", s, re.M)
    assert "WorkingDirectory=/srv/kontrak/app/backend" in s
    assert "Restart=always" in s


def test_layanan_tidak_memakai_port_sismon():
    for nama in ("kontrak.service", "nginx-kontrak.conf"):
        assert "8000" not in baca(nama), nama


def test_nginx_meneruskan_api_ke_8001():
    s = baca("nginx-kontrak.conf")
    assert "location /api/" in s
    assert "proxy_pass http://127.0.0.1:8001" in s
    assert "proxy_set_header Host $host" in s
    assert "proxy_set_header X-Forwarded-Proto $scheme" in s


def test_nginx_halaman_dalam_tidak_404():
    s = baca("nginx-kontrak.conf")
    assert "root /srv/kontrak/web" in s
    assert "try_files $uri $uri/ /index.html" in s


def test_nginx_batas_unggah_cukup():
    m = re.search(r"client_max_body_size\s+(\d+)M;", baca("nginx-kontrak.conf"))
    assert m, "client_max_body_size belum diatur"
    assert int(m.group(1)) >= Pengaturan().maks_ukuran_berkas_mb + 5


def test_nginx_hanya_http_80_seperti_sismon():
    # Cek server 4 Des 2026: HTTPS (sertifikat *.banktanah.id) dipasang di perangkat depan kantor, yang meneruskan
    # ke server ini lewat HTTP port 80. Nginx Sismon hanya "listen 80 default_server". Pengalihan ke https di sini
    # akan berputar terus, dan port 443 tidak dibuka di server.
    s = baca("nginx-kontrak.conf")
    tanpa_komentar = "\n".join(b.split("#")[0] for b in s.splitlines())
    assert re.search(r"^\s*listen 80;", tanpa_komentar, re.M)
    for terlarang in ("listen 443", "ssl_certificate", "return 301", "default_server"):
        assert terlarang not in tanpa_komentar, terlarang


def test_update_server_backup_sebelum_migrasi():
    s = baca("update-server.sh")
    urutan = [
        s.index("pg_dump -Fc contract_management_bbt"),
        s.index("pip install"),
        s.index("alembic upgrade head"),
        s.index("systemctl restart kontrak"),
    ]
    assert urutan == sorted(urutan)
    assert "http://127.0.0.1:8001/api/cek" in s


def test_update_server_menyimpan_20_backup():
    s = baca("update-server.sh")
    assert "SIMPAN_BACKUP=20" in s
    assert "BACKUP=/srv/kontrak/backup" in s


# --- Skrip Mac (deploy.sh, rollback-frontend.sh), meniru deploy.ps1 dan rollback-frontend.ps1 Sismon ---

ROOT = DEPLOY.parent


def test_skrip_mac_sintaks_bash_benar():
    for nama in ("deploy.sh", "rollback-frontend.sh"):
        hasil = subprocess.run(["bash", "-n", str(ROOT / nama)], capture_output=True, text=True)
        assert hasil.returncode == 0, (nama, hasil.stderr)


def test_deploy_menolak_perubahan_belum_commit(tmp_path):
    def git(*arg):
        subprocess.run(["git", *arg], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "uji@contoh.id")
    git("config", "user.name", "Uji")
    shutil.copy(ROOT / "deploy.sh", tmp_path / "deploy.sh")
    (tmp_path / ".env.production").write_text("VITE_API_URL=\n")
    (tmp_path / "deploy").mkdir()
    (tmp_path / "deploy" / "server.conf").write_text("SERVER=tidak.ada\nALAMAT_APP=https://contoh.invalid\n")
    (tmp_path / ".gitignore").write_text("deploy/server.conf\n")
    git("add", ".")
    git("commit", "-q", "-m", "awal")
    (tmp_path / "belum.txt").write_text("belum di-commit")

    hasil = subprocess.run(["bash", "deploy.sh"], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    keluaran = hasil.stdout + hasil.stderr
    assert hasil.returncode == 1
    assert "belum di-commit" in keluaran
    # Gagal di langkah 1: tidak pernah sampai ke langkah yang menyentuh server.
    assert "5/6" not in keluaran and "6/6" not in keluaran


def test_server_conf_tidak_di_commit():
    hasil = subprocess.run(["git", "check-ignore", "-q", "deploy/server.conf"], cwd=ROOT)
    assert hasil.returncode == 0


# --- Perbaikan dari tinjauan akhir (4 Des 2026) ---


def test_update_backend_gagal_diulang_di_deploy_berikutnya():
    # git pull di server sudah jalan sebelum update-server.sh. Kalau update gagal, deploy berikutnya melihat
    # backend/ "tidak berubah" dan melewatinya. Penanda dibuat sebelum update dan dihapus hanya kalau berhasil;
    # selama penanda ada, update backend dipaksa.
    s = (ROOT / "deploy.sh").read_text(encoding="utf-8")
    penanda = "/srv/kontrak/.backend-belum-selesai"
    assert f"[ -f {penanda} ]" in s
    assert s.index(f"touch {penanda}") < s.index("bash deploy/update-server.sh") < s.index(f"rm -f {penanda}")


def test_nginx_index_tidak_disimpan_browser_dan_aset_hilang_404():
    # index.html lama yang tersimpan di browser menunjuk file /assets/ yang sudah dihapus deploy berikutnya;
    # tanpa aturan ini file itu dijawab index.html (halaman kosong), bukan 404.
    s = baca("nginx-kontrak.conf")
    blok_index = s[s.index("location = /index.html") : s.index("}", s.index("location = /index.html"))]
    assert 'add_header Cache-Control "no-cache"' in blok_index
    blok_aset = s[s.index("location /assets/") : s.index("}", s.index("location /assets/"))]
    assert "try_files $uri =404" in blok_aset


def test_backup_tanpa_sudo_dan_tidak_terbaca_user_lain():
    # Database dimiliki user PostgreSQL `bbt` (sama dengan user server, koneksi lokal tanpa kata sandi), jadi pg_dump
    # tidak perlu sudo. File backup hanya bisa dibaca pemiliknya (umask 077; temuan tinjauan akhir).
    s = baca("update-server.sh")
    assert "sudo -u postgres" not in s
    assert s.index("umask 077") < s.index("pg_dump -Fc contract_management_bbt")


def test_deploy_menyimpan_aset_versi_sebelumnya_7_hari(tmp_path):
    # Tab yang dibuka sebelum deploy meminta file halaman lama ("Importing a module script failed", 8 Des 2026).
    # File aset lama ikut disalin ke versi baru (tanpa menimpa) dan baru dibuang setelah 7 hari.
    s = (ROOT / "deploy.sh").read_text(encoding="utf-8")
    salin = s.index("cp -Rpn /srv/kontrak/web/assets/. /tmp/kontrak-web-baru/assets/")
    buang = s.index("find /tmp/kontrak-web-baru/assets -type f -mtime +7 -delete")
    tukar = s.index("mv /tmp/kontrak-web-baru /srv/kontrak/web")
    assert s.index("scp -r -q dist") < salin < buang < tukar


def test_salin_aset_lama_tidak_menimpa_dan_membuang_yang_lama(tmp_path):
    # Perintah yang sama dijalankan di folder tiruan: file baru menang, file lama < 7 hari ikut, > 7 hari dibuang.
    lama, baru = tmp_path / "web" / "assets", tmp_path / "baru" / "assets"
    lama.mkdir(parents=True)
    baru.mkdir(parents=True)
    (lama / "index-LAMA.js").write_text("lama")
    (lama / "bersama.css").write_text("versi lama")
    (lama / "usang.js").write_text("usang")
    subprocess.run(["touch", "-t", "202601010000", str(lama / "usang.js")], check=True)
    (baru / "index-BARU.js").write_text("baru")
    (baru / "bersama.css").write_text("versi baru")
    perintah = (
        f"cp -Rpn {lama}/. {baru}/ 2>/dev/null || true; "
        f"find {baru} -type f -mtime +7 -delete"
    )
    subprocess.run(["bash", "-c", perintah], check=True)
    assert sorted(p.name for p in baru.iterdir()) == ["bersama.css", "index-BARU.js", "index-LAMA.js"]
    assert (baru / "bersama.css").read_text() == "versi baru"
