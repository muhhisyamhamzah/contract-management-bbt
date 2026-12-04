"""Berkas pemasangan di server kantor (folder deploy/ di root repo), meniru Sismon.

Rencana: docs/superpowers/plans/2026-12-04-pemasangan-server-kantor.md. Nama tetap: folder /srv/kontrak, layanan
systemd `kontrak`, port 8001 (Sismon memakai 8000), database `contract_management_bbt`.
"""
import re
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


def test_nginx_http_dialihkan_ke_https():
    s = baca("nginx-kontrak.conf")
    blok_80 = s[s.index("listen 80") : s.index("}", s.index("listen 80"))]
    assert "return 301 https://$host$request_uri" in blok_80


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
