from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pathlib import Path
import hmac
import logging

from app.config import settings
from app.database import init_db
from app.utils.rate_limit import limiter
from app.api import auth, account, planner, appliances, planner_items, planner_stats, health, family_apps, settings as settings_api, activity, metrics

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG
)

# Add rate limiting middleware
app.state.limiter = limiter
from slowapi.errors import RateLimitExceeded
from fastapi.exceptions import RequestValidationError

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request, exc):
    return JSONResponse(status_code=429, content={"detail": "Too many attempts. Please try again later."})

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def require_backend_api_key(request, call_next):
    if request.url.path == "/api/health":
        return await call_next(request)
    if not settings.BACKEND_API_KEY:
        logger.error("BACKEND_API_KEY is not configured")
        return JSONResponse(status_code=503, content={"detail": "Backend authentication is not configured."})
    supplied_key = request.headers.get("X-FamilyHub-API-Key", "")
    if not hmac.compare_digest(supplied_key.encode("utf-8"), settings.BACKEND_API_KEY.encode("utf-8")):
        return JSONResponse(status_code=401, content={"detail": "Invalid backend credentials."})
    return await call_next(request)


# Initialize database
@app.on_event("startup")
async def startup_event():
    import os
    # Skip database initialization if running tests
    if os.getenv("TESTING") != "true" and settings.AUTO_MIGRATE:
        logger.info("Applying database migrations...")
        init_db()
        logger.info("Database migrations applied")


# Include API routers
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(account.router, prefix="/api", tags=["account"])
app.include_router(planner.router, prefix="/api", tags=["planner"])
app.include_router(planner_items.router, prefix="/api", tags=["planner"])
app.include_router(family_apps.router, prefix="/api")
app.include_router(appliances.router, prefix="/api", tags=["appliances"])
app.include_router(settings_api.router, prefix="/api")
app.include_router(activity.router, prefix="/api")
app.include_router(planner_stats.router, prefix="/api")
app.include_router(metrics.router, prefix="/api")

# Serve Vue SPA static files
static_dir = Path(__file__).parent.parent / "frontend" / "dist"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=static_dir / "assets"), name="static")
    logger.info(f"Serving static files from {static_dir}")
else:
    logger.warning(f"Static files directory not found at {static_dir}")


# Serve SPA index.html for all non-API routes (single-page app routing)
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    """
    Serve the Vue SPA index.html for all routes that are not API routes.
    This enables client-side routing in the Vue app.
    """
    index_file = static_dir / "index.html"
    if full_path.startswith("api/") or full_path.startswith("static/"):
        # API routes and static files are handled by their respective handlers
        return FileResponse(index_file, media_type="text/html")
    
    if index_file.exists():
        return FileResponse(index_file, media_type="text/html")
    
    # Fallback: return a simple HTML if index.html doesn't exist
    return {"message": "FamilyHub API - Build the frontend with 'npm run build' to serve SPA"}


@app.get("/")
async def root():
    """Serve the main SPA or API info."""
    index_file = static_dir / "index.html"
    if index_file.exists():
        return FileResponse(index_file, media_type="text/html")
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "message": "Build the frontend with 'npm run build' to serve SPA"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
