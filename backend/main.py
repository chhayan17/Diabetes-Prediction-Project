"""
FastAPI entry point.
Run: uvicorn main:app --reload --port 8000
"""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

from db.database import init_db
from api.routes.auth import router as auth_router
from api.routes.predict import router as predict_router
from api.routes.analytics import router as analytics_router

load_dotenv()

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
ENV             = os.getenv("ENV", "development")


# ── Lifespan (replaces @app.on_event) ────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    print("✓ Database initialised")
    # Pre-load ML model artifacts into memory
    print("✓ Backend started successfully")
    yield
    # Shutdown (nothing needed)


# ── App factory ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="Diabetes Prediction API",
    description="AI-based diabetes risk prediction system. BTech Final Year Project.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


# ── Middleware ────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if ENV == "production":
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["*"])


# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(auth_router)
app.include_router(predict_router)
app.include_router(analytics_router)


# ── Health check ─────────────────────────────────────────────────────────────

@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok", "env": ENV, "version": "1.0.0"}


@app.get("/", tags=["System"])
async def root():
    return JSONResponse({"message": "Diabetes Prediction API", "docs": "/docs"})


# ── Global exception handler ─────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "type": type(exc).__name__},
    )
