from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.db import get_db
from app.core.config import settings
from app.api.routers.analytics import router as analytics_router
from app.api.routers.drill_down import router as drill_down_router
from app.api.routers.auth import router as auth_router
from app.api.routers.users import router as users_router
from app.api.routers.export import router as export_router
from app.api.routers.reports import router as reports_router
from app.api.routers.agent import router as agent_router

app = FastAPI(title="CFO Lens V2 API", version="2.0.0")

# CORS: Allow frontend dev server configured via settings
cors_origins = [origin.strip() for origin in settings.CORS_ALLOWED_ORIGINS.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

import time
import uuid
from fastapi import Request

SERVER_BOOT_ID = str(int(time.time()))

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000
    print(f"[TIMING] {request.method} {request.url.path} - {process_time:.2f}ms")
    response.headers["X-Process-Time-Ms"] = f"{process_time:.2f}"
    response.headers["X-Server-Boot-ID"] = SERVER_BOOT_ID
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return response

app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users_router, prefix="/api/v1/users", tags=["users"])
app.include_router(analytics_router, prefix="/api/v1/analytics", tags=["analytics"])
app.include_router(drill_down_router, prefix="/api/v1/drill-down", tags=["drill-down"])
app.include_router(export_router, prefix="/api/v1/export", tags=["export"])
app.include_router(reports_router, prefix="/api/v1/reports", tags=["reports"])
app.include_router(agent_router, prefix="/api/v1/agent", tags=["agent"])

from app.services.analytics_precompute import trigger_startup_precompute

@app.on_event("startup")
def on_startup():
    trigger_startup_precompute()

@app.api_route("/health", methods=["GET", "HEAD"])
def health_check():
    return {"status": "healthy", "service": "cfo-lens-backend"}

@app.api_route("/health/db", methods=["GET", "HEAD"])
def db_health_check(db: Session = Depends(get_db)):
    try:
        # Execute basic query to verify connection
        db.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
