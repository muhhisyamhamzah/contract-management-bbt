import json
import threading
from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from tests.conftest import SANDI_CONTOH, isi_folder
from tests.pembantu_kontrak import ISIAN, buat_kontrak, kirim_kontrak


def _jumlah(db, model):
    db.expire_all()
    return db.scalar(select(func.count()).select_from(model))


def test_tanpa_kunci_tetap_jalan_seperti_biasa(klien, token_wahyu, db, folder_berkas):
    from app.models import KunciIdempotensi

    assert kirim_kontrak(klien, token_wahyu).status_code == 201
    assert _jumlah(db, KunciIdempotensi) == 0


def test_kunci_sama_isi_sama_mengirim_ulang_jawaban_pertama(klien, token_wahyu, db, folder_berkas):
    from app.models import Kontrak, Riwayat

    a = kirim_kontrak(klien, token_wahyu, kunci="kunci-contoh-1")
    b = kirim_kontrak(klien, token_wahyu, kunci="kunci-contoh-1")
    assert a.status_code == b.status_code == 201
    assert a.json() == b.json()
    assert _jumlah(db, Kontrak) == 1 and _jumlah(db, Riwayat) == 1
    assert len(isi_folder(folder_berkas)) == 1


def test_kunci_sama_isi_beda_422(klien, token_wahyu, folder_berkas):
    kirim_kontrak(klien, token_wahyu, kunci="kunci-contoh-1")
    r = kirim_kontrak(klien, token_wahyu, {**ISIAN, "nama": "Nama Lain Contoh"}, kunci="kunci-contoh-1")
    assert r.status_code == 422 and r.json()["kode"] == "KUNCI_DIPAKAI_ULANG"


def test_kunci_sama_file_beda_422(klien, token_wahyu, folder_berkas):
    kirim_kontrak(klien, token_wahyu, kunci="kunci-contoh-1")
    r = kirim_kontrak(klien, token_wahyu, file=("PKS Contoh.pdf", b"%PDF-1.4 lain", "application/pdf"), kunci="kunci-contoh-1")
    assert r.status_code == 422 and r.json()["kode"] == "KUNCI_DIPAKAI_ULANG"


def test_kunci_milik_akun_lain_tidak_bentrok(klien, token_wahyu, buat_akun, db, folder_berkas):
    from app.models import Kontrak

    kirim_kontrak(klien, token_wahyu, kunci="kunci-contoh-1")
    buat_akun(email="dewi.contoh@bbt.go.id", nama="Dewi Contoh")
    t = klien.post("/api/auth/masuk", json={"email": "dewi.contoh@bbt.go.id", "sandi": SANDI_CONTOH}).json()["token"]
    r = kirim_kontrak(klien, {"Authorization": f"Bearer {t}"}, {**ISIAN, "nomorPks": "002/CONTOH"}, kunci="kunci-contoh-1")
    assert r.status_code == 201 and _jumlah(db, Kontrak) == 2


def test_kunci_setelah_galat_boleh_diulang(klien, token_wahyu, db, folder_berkas):
    from app.models import KunciIdempotensi

    buat_kontrak(klien, token_wahyu)
    r = kirim_kontrak(klien, token_wahyu, {**ISIAN, "nama": "Kedua"}, kunci="kunci-contoh-2")
    assert r.status_code == 409 and r.json()["kode"] == "NOMOR_PKS_DIPAKAI"
    assert _jumlah(db, KunciIdempotensi) == 0
    r = kirim_kontrak(klien, token_wahyu, {**ISIAN, "nama": "Kedua", "nomorPks": "002/CONTOH"}, kunci="kunci-contoh-2")
    assert r.status_code == 201


def test_dua_permintaan_bersamaan_hanya_satu_kontrak(token_wahyu, db, folder_berkas):
    from app.main import app
    from app.models import Kontrak

    hasil: list = []
    pagar = threading.Barrier(2)

    def kirim():
        k = TestClient(app)
        pagar.wait()
        hasil.append(kirim_kontrak(k, token_wahyu, kunci="kunci-bersamaan"))

    utas = [threading.Thread(target=kirim) for _ in range(2)]
    for u in utas:
        u.start()
    for u in utas:
        u.join()
    status = sorted(r.status_code for r in hasil)
    assert 201 in status and set(status) <= {201, 409}
    for r in hasil:
        if r.status_code == 409:
            assert r.json()["kode"] == "MASIH_DIPROSES"
            assert r.json()["detail"] == "Permintaan yang sama masih diproses. Tunggu sebentar."
    assert _jumlah(db, Kontrak) == 1 and len(isi_folder(folder_berkas)) == 1


def test_adendum_dengan_kunci_sama_tidak_dobel(klien, token_wahyu, db, folder_berkas):
    from app.format import hari_ini
    from app.models import Dokumen

    k = buat_kontrak(klien, token_wahyu)
    data = {"revisi": 1, "tanggalAdendum": hari_ini().isoformat(), "tanggalBerakhir": "2027-12-31", "nilai": 180000000}
    jawab = [
        klien.post(
            f"/api/kontrak/{k['id']}/adendum",
            data={"data": json.dumps(data)},
            files={"file": ("Adendum Contoh.pdf", b"%PDF adendum", "application/pdf")},
            headers={**token_wahyu, "Idempotency-Key": "adendum-1"},
        )
        for _ in range(2)
    ]
    assert [r.status_code for r in jawab] == [200, 200] and jawab[0].json() == jawab[1].json()
    assert jawab[1].json()["revisi"] == 2
    db.expire_all()
    assert db.scalar(select(func.count()).where(Dokumen.jenis == "Adendum")) == 1


def test_unggah_dokumen_dengan_kunci_sama_tidak_dobel(klien, token_wahyu, db, folder_berkas):
    from app.models import Dokumen

    k = buat_kontrak(klien, token_wahyu)
    jawab = [
        klien.post(
            f"/api/kontrak/{k['id']}/dokumen",
            data={"jenis": "BAST"},
            files={"file": ("BAST Contoh.pdf", b"%PDF bast", "application/pdf")},
            headers={**token_wahyu, "Idempotency-Key": "bast-1"},
        )
        for _ in range(2)
    ]
    assert [r.status_code for r in jawab] == [201, 201] and jawab[0].json() == jawab[1].json()
    assert _jumlah(db, Dokumen) == 2 and len(isi_folder(folder_berkas)) == 2


def test_kunci_tidak_sah_400(klien, token_wahyu, folder_berkas):
    for kunci in ("x" * 101, "ada spasi"):
        r = kirim_kontrak(klien, token_wahyu, kunci=kunci)
        assert r.status_code == 400 and r.json()["kode"] == "PERMINTAAN_RUSAK"


def test_kunci_lebih_dari_7_hari_dibersihkan(klien, token_wahyu, db, folder_berkas):
    from app.models import Akun, KunciIdempotensi

    akun = db.scalars(select(Akun)).first()
    db.add(
        KunciIdempotensi(
            akun_id=akun.id,
            kunci="lama",
            hash_permintaan="0" * 64,
            keadaan="selesai",
            dibuat_pada=datetime.now().astimezone() - timedelta(days=8),
        )
    )
    db.commit()
    kirim_kontrak(klien, token_wahyu, kunci="baru")
    db.expire_all()
    assert [k.kunci for k in db.scalars(select(KunciIdempotensi))] == ["baru"]
