from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings

app = FastAPI(
    title="GigBoard API",
    description="API для информационной системы управления концертами",
    version="1.0"
)

# Разрешенные адреса для CORS (включаем хост для Vite)
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {
        "status": "online",
        "app": "GigBoard API",
        "version": "1.0"
    }

@app.get("/api/health")
def health_check():
    return {"status": "healthy"}
