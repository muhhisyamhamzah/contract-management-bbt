"""
Titik masuk backend Contract Management BBT.
Jalankan:  uvicorn app.main:app --reload --port 8000
Dokumentasi API otomatis:  http://localhost:8000/docs
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import pengaturan
from app.galat import pasang_penangan
from app.routers import auth, dokumen, kontrak, riwayat

app = FastAPI(
    title="API Contract Management BBT",
    version="0.1.0",
    description="Backend pengelolaan kontrak PKS Badan Bank Tanah. Rancangan: docs/RANCANGAN-BACKEND.md.",
)

pasang_penangan(app)


# Menolak permintaan yang terlalu besar sebelum isinya dibaca, supaya file raksasa tidak memenuhi disk dan memori.
# Didaftarkan SEBELUM CORS: di Starlette middleware yang terakhir didaftarkan menjadi lapisan terluar, jadi CORS
# tetap menambahkan headernya ke jawaban 413 ini. Unggahan tanpa Content-Length dibatasi lagi saat file dibaca.
@app.middleware("http")
async def batas_ukuran_permintaan(request: Request, panggil_berikut):
    maks = pengaturan.maks_ukuran_berkas_mb
    panjang = request.headers.get("content-length", "")
    # Ditambah 1 MB untuk isian form dan pembatas multipart di luar file itu sendiri.
    if panjang.isdigit() and int(panjang) > (maks + 1) * 1024 * 1024:
        return JSONResponse(
            status_code=413, content={"detail": f"Ukuran file melebihi {maks} MB.", "kode": "BERKAS_TERLALU_BESAR"}
        )
    return await panggil_berikut(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=pengaturan.daftar_asal,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(kontrak.router)
app.include_router(dokumen.router)
app.include_router(riwayat.router)


@app.get("/api/cek", tags=["Lain-lain"])
def cek():
    """Untuk memastikan server hidup."""
    return {"status": "ok"}
