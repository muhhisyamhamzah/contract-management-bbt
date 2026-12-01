"""GET/POST /api/notifikasi/dibaca: status dibaca lonceng per akun (rancangan bagian 4)."""

URL = "/api/notifikasi/dibaca"


def test_dibaca_kosong_untuk_akun_baru(klien, token_wahyu):
    r = klien.get(URL, headers=token_wahyu)
    assert r.status_code == 200 and r.json() == []


def test_tandai_lalu_baca_tanpa_ganda(klien, token_wahyu):
    ids = ["1-tahap-3-2027-01-31", "2-lewat-2026-11-01", "1-tahap-3-2027-01-31"]
    for _ in range(2):  # klik ganda tetap 204
        r = klien.post(URL, json={"ids": ids}, headers=token_wahyu)
        assert r.status_code == 204, r.text
    assert sorted(klien.get(URL, headers=token_wahyu).json()) == ["1-tahap-3-2027-01-31", "2-lewat-2026-11-01"]


def test_dibaca_per_akun(klien, token_wahyu, token_admin):
    klien.post(URL, json={"ids": ["9-lewat-2026-10-01"]}, headers=token_admin)
    assert klien.get(URL, headers=token_wahyu).json() == []
    assert klien.get(URL, headers=token_admin).json() == ["9-lewat-2026-10-01"]


def test_ids_terlalu_banyak_atau_terlalu_panjang_422(klien, token_wahyu):
    r = klien.post(URL, json={"ids": [f"{i}-lewat-2026-10-01" for i in range(501)]}, headers=token_wahyu)
    assert r.status_code == 422 and r.json()["kode"] == "ISIAN_TIDAK_SAH"
    r = klien.post(URL, json={"ids": ["x" * 101]}, headers=token_wahyu)
    assert r.status_code == 422
    r = klien.post(URL, json={"ids": [""]}, headers=token_wahyu)
    assert r.status_code == 422


def test_perlu_masuk(klien):
    assert klien.get(URL).status_code == 401
    assert klien.post(URL, json={"ids": ["a"]}).status_code == 401
