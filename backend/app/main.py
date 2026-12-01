"""
Titik masuk backend Contract Management BBT.
Jalankan:  uvicorn app.main:app --reload --port 8000
Dokumentasi API otomatis:  http://localhost:8000/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import pengaturan
from app.batas_ukuran import BatasUkuranPermintaan
from app.galat import pasang_penangan
from app.kompresi import KompresiJson
from app.routers import akun, auth, dokumen, kontrak, notifikasi, push, riwayat

app = FastAPI(
    title="API Contract Management BBT",
    version="0.1.0",
    description="Backend pengelolaan kontrak PKS Badan Bank Tanah. Rancangan: docs/RANCANGAN-BACKEND.md.",
)

pasang_penangan(app)


# Urutan: yang ditambah terakhir berjalan paling luar. Kompresi di dalam CORS dan batas ukuran.
app.add_middleware(KompresiJson)
app.add_middleware(BatasUkuranPermintaan)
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
app.include_router(akun.router)
app.include_router(notifikasi.router)
app.include_router(push.router)


@app.get("/api/cek", tags=["Lain-lain"])
def cek():
    """Untuk memastikan server hidup."""
    return {"status": "ok"}
