"""Kompresi gzip untuk jawaban API, kecuali file dokumen.

Daftar kontrak (GET /api/kontrak) membawa data versi setiap dokumen; dengan ratusan kontrak asli jawabannya
ratusan KB, dan gzip membuatnya sekitar 6 kali lebih kecil (impeccable optimize, 26 Nov 2026).
File di /api/berkas/ tidak dikompresi: PDF dan gambar sudah terkompresi, dan penampil PDF butuh ukuran asli.
Memakai GZipMiddleware bawaan Starlette (tanpa library baru).
"""
from starlette.middleware.gzip import GZipMiddleware
from starlette.types import ASGIApp, Receive, Scope, Send

AWALAN_TANPA_KOMPRESI = "/api/berkas/"


class KompresiJson:
    def __init__(self, app: ASGIApp, minimum_size: int = 500) -> None:
        self.app = app
        self.gzip = GZipMiddleware(app, minimum_size=minimum_size)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and not scope["path"].startswith(AWALAN_TANPA_KOMPRESI):
            await self.gzip(scope, receive, send)
        else:
            await self.app(scope, receive, send)
