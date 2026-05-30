from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers import auth, events, artists, bookings, tickets, equipment, staff, expenses, reports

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

# Подключение роутеров
app.include_router(auth.router)
app.include_router(events.router)
app.include_router(artists.router)
app.include_router(bookings.router)
app.include_router(tickets.router)
app.include_router(equipment.router)
app.include_router(staff.router)
app.include_router(expenses.router)
app.include_router(reports.router)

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

