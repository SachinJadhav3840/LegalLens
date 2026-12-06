from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import logging
import os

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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(uploads_router)
app.include_router(analysis_router)
app.include_router(dashboard_router)
app.include_router(rules_router)
app.include_router(reports_router)

uploads_dir = settings.UPLOAD_DIR
os.makedirs(uploads_dir, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")

os.makedirs(settings.REPORT_DIR, exist_ok=True)
app.mount("/reports_files", StaticFiles(directory=settings.REPORT_DIR), name="reports_files")


@app.get("/health")
async def health_check():
    return JSONResponse(
        content={"status": "healthy", "service": "LegalLens API", "version": "1.0.0"}
    )


@app.get("/")
async def root():
    return JSONResponse(
        content={"message": "Welcome to LegalLens API", "docs": "/docs", "health": "/health"}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)