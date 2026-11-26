"""Batas ukuran isi permintaan, supaya file raksasa tidak memenuhi disk dan memori server.

Middleware ASGI murni (bukan @app.middleware), karena harus menghitung isi yang benar-benar diterima:
- ada Content-Length yang terlalu besar: langsung ditolak 413 sebelum isi dibaca;
- tanpa Content-Length (Transfer-Encoding: chunked): isi dihitung saat dibaca, dan begitu lewat batas langsung
  dijawab 413 lalu pembacaan dihentikan.
Didaftarkan SEBELUM CORSMiddleware: di Starlette yang terakhir didaftarkan menjadi lapisan terluar, jadi CORS tetap
menambahkan headernya ke jawaban 413. Di server, proxy (misalnya nginx client_max_body_size) sebaiknya juga dibatasi.
"""
import json

from app.config import pengaturan


class _TerlaluBesar(Exception):
    pass


def _batas_byte() -> tuple[int, int]:
    maks = pengaturan.maks_ukuran_berkas_mb
    # Ditambah 1 MB untuk isian form dan pembatas multipart di luar file itu sendiri.
    return maks, (maks + 1) * 1024 * 1024


class BatasUkuranPermintaan:
    def __init__(self, app):
        self.app = app

    async def _jawab_413(self, send, maks: int) -> None:
        badan = json.dumps({"detail": f"Ukuran file melebihi {maks} MB.", "kode": "BERKAS_TERLALU_BESAR"}).encode()
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(badan)).encode())],
            }
        )
        await send({"type": "http.response.body", "body": badan})

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        maks, batas = _batas_byte()
        panjang = dict(scope.get("headers") or []).get(b"content-length", b"")
        if panjang.isdigit() and int(panjang) > batas:
            return await self._jawab_413(send, maks)

        keadaan = {"diterima": 0, "dimulai": False, "ditolak": False}

        async def terima():
            pesan = await receive()
            if pesan["type"] == "http.request":
                keadaan["diterima"] += len(pesan.get("body", b""))
                if keadaan["diterima"] > batas:
                    if not keadaan["dimulai"]:
                        keadaan["ditolak"] = True
                        keadaan["dimulai"] = True
                        await self._jawab_413(send, maks)
                    raise _TerlaluBesar()
            return pesan

        async def kirim(pesan):
            # Setelah 413 terkirim, jawaban lain dari aplikasi (misalnya galat 400 parser) dibuang.
            if keadaan["ditolak"]:
                return
            if pesan["type"] == "http.response.start":
                keadaan["dimulai"] = True
            await send(pesan)

        try:
            await self.app(scope, terima, kirim)
        except Exception:
            if not keadaan["ditolak"]:
                raise
