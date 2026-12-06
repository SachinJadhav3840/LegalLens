
import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.api.uploads import router as uploads_router
from app.api.analysis import router as analysis_router
from app.api.dashboard import router as dashboard_router
from app.api.rules import router as rules_router
from app.api.reports import router as reports_router


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


app = FastAPI(
    title="LegalLens API",
    description="AI-Based Legal Metrology Compliance Checking System",
    version="1.0.0",
)


# CORS configuration for local development and deployed frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://legallens-frontend-afp20sh3s-solo-killer.vercel.app",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routers
app.include_router(uploads_router)
app.include_router(analysis_router)
app.include_router(dashboard_router)
app.include_router(rules_router)
app.include_router(reports_router)


# Create storage directories
uploads_dir = settings.UPLOAD_DIR
reports_dir = settings.REPORT_DIR

os.makedirs(uploads_dir, exist_ok=True)
os.makedirs(reports_dir, exist_ok=True)


# Serve uploaded images and generated reports
app.mount(
    "/uploads",
    StaticFiles(directory=uploads_dir),
    name="uploads",
)

app.mount(
    "/reports_files",
    StaticFiles(directory=reports_dir),
    name="reports_files",
)


@app.get("/health")
async def health_check():
    return JSONResponse(
        content={
            "status": "healthy",
            "service": "LegalLens API",
            "version": "1.0.0",
        }
    )


@app.get("/")
async def root():
    return JSONResponse(
        content={
            "message": "Welcome to LegalLens API",
            "docs": "/docs",
            "health": "/health",
        }
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
