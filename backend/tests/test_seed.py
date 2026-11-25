import pytest
from sqlalchemy import select

from app.models import Akun
from app.security import cocok_sandi

ADMIN = dict(admin_email=" Admin.Kantor@BBT.go.id ", admin_nama="Admin Kantor Contoh", admin_sandi="sandi-admin-1")


def test_isi_admin_saja(db):
    from seed import isi_akun

    dibuat = isi_akun(db, contoh=False, **ADMIN)
    assert dibuat == ["admin.kantor@bbt.go.id"]
    a = db.scalars(select(Akun)).one()
    assert (a.peran, a.aktif, a.nama) == ("admin", True, "Admin Kantor Contoh")
    assert a.password_hash != "sandi-admin-1" and cocok_sandi("sandi-admin-1", a.password_hash)


def test_isi_dengan_contoh_fiktif(db):
    from seed import SANDI_CONTOH, isi_akun

    dibuat = isi_akun(db, contoh=True, **ADMIN)
    assert len(dibuat) == 6
    contoh = [a for a in db.scalars(select(Akun)) if a.email != "admin.kantor@bbt.go.id"]
    assert len(contoh) == 5
    assert all("Contoh" in a.nama for a in contoh)
    assert all(a.password_hash != SANDI_CONTOH and cocok_sandi(SANDI_CONTOH, a.password_hash) for a in contoh)
    sari = next(a for a in contoh if a.nama == "Sari Contoh")
    assert sari.aktif is False and sari.nonaktif_alasan == "Pindah divisi atau unit" and sari.nonaktif_waktu
    assert next(a for a in contoh if a.nama == "Admin Contoh").peran == "admin"


def test_dijalankan_dua_kali_tidak_ganda(db):
    from seed import isi_akun

    isi_akun(db, contoh=True, **ADMIN)
    assert isi_akun(db, contoh=True, **ADMIN) == []
    assert len(list(db.scalars(select(Akun)))) == 6


def test_sandi_admin_pendek_ditolak(db):
    from seed import isi_akun

    with pytest.raises(ValueError):
        isi_akun(db, contoh=False, admin_email="a@bbt.go.id", admin_nama="A", admin_sandi="pendek")
    assert list(db.scalars(select(Akun))) == []


# --- Kontrak contoh (fase 3A) ---


def test_isi_kontrak_contoh_fiktif_dan_berkas_ada(db, folder_berkas):
    from app import berkas
    from app.models import Kontrak
    from seed import KONTRAK_CONTOH, isi_kontrak_contoh

    nomor = isi_kontrak_contoh(db)
    db.commit()
    assert len(nomor) == len(KONTRAK_CONTOH) >= 9
    db.expire_all()
    semua = db.scalars(select(Kontrak)).all()
    assert len(semua) == len(KONTRAK_CONTOH)
    for k in semua:
        assert "Contoh" in k.nama or "Contoh" in k.penyedia
        assert any(d.jenis == "PKS utama" for d in k.dokumen)
        for d in k.dokumen:
            f = berkas.lokasi_berkas(d.kunci_berkas)
            assert f is not None and f.read_bytes().startswith(b"%PDF-") and d.ukuran == f.stat().st_size
            assert d.tipe_isi == "application/pdf"


def test_kontrak_contoh_dengan_adendum_berversi(db, folder_berkas):
    from app.models import Kontrak
    from seed import isi_kontrak_contoh

    isi_kontrak_contoh(db)
    db.commit()
    k = db.scalars(select(Kontrak).where(Kontrak.nomor_pks == "015/BBT/PKS/2026")).one()
    jenis = [d.jenis for d in k.dokumen]
    assert jenis == ["PKS utama"] + ["Adendum"] * 5
    assert all(d.versi for d in k.dokumen)
    assert k.dokumen[0].versi["nilai"] == 700_000_000 and k.dokumen[-1].versi["nilai"] == 1_200_000_000


def test_isi_kontrak_contoh_dua_kali_tidak_ganda(db, folder_berkas):
    from seed import isi_kontrak_contoh

    assert isi_kontrak_contoh(db)
    db.commit()
    assert isi_kontrak_contoh(db) == []


def test_status_contoh_bervariasi(db, folder_berkas):
    from datetime import timedelta

    from app.format import hari_ini
    from app.models import Kontrak
    from seed import isi_kontrak_contoh

    isi_kontrak_contoh(db)
    db.commit()
    semua = db.scalars(select(Kontrak)).all()
    hari = hari_ini()
    aktif = [k for k in semua if not k.ditandai_selesai]
    assert any(k.tanggal_berakhir < hari for k in aktif)
    assert any(hari <= k.tanggal_berakhir <= hari + timedelta(days=90) for k in aktif)
    assert any(k.tanggal_berakhir > hari + timedelta(days=90) for k in aktif)
    assert any(k.ditandai_selesai for k in semua)
