from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from backend.db.database import init_db
from backend.api.routes import auth, predict, analytics

# Initialize database
init_db()

app = FastAPI(
    title="Diabetes Prediction API",
    description="ML-powered diabetes risk prediction",
    version="1.0.0"
)

# CORS middleware
allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router)
app.include_router(predict.router)
app.include_router(analytics.router)


@app.get("/")
def home():
    return {"message": "Diabetes Prediction API running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.on_event("startup")
async def startup_event():
    print("✓ ML model loaded")
