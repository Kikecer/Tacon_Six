
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.database.connection import engine
from app.api.routes.catalog import router as catalog_router
from app.api.routes.datasets import router as datasets_router
from app.api.routes.matches import router as matches_router


app = FastAPI(
    title=settings.APP_NAME,
    description="Backend de Tacon Six - Data Vision Sports Analytics",
    version="1.0.0"
)

app.include_router(
    datasets_router,
    prefix="/api"
)

app.include_router(
    matches_router,
    prefix="/api"
)

app.include_router(
    catalog_router,
    prefix="/api"
)


# Conexión con el frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "application": "Tacon Six",
        "message": "Backend funcionando correctamente",
        "version": "1.0.0"
    }


@app.get("/api/health")
def health_check():

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "online",
            "api": "operational",
            "database": "connected"
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "degraded",
                "database": "disconnected"
            }
        )
