import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.util import get_remote_address
    from slowapi.errors import RateLimitExceeded
    _slowapi_available = True
except ImportError:
    _slowapi_available = False

from app.core.config import settings
from app.database.database import init_db
from app.routers import auth, transactions, budgets, analytics, predictions, imports

# Structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("smartexpenseai")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan: run DB init on startup."""
    logger.info("SmartExpenseAI starting — initializing database...")
    try:
        init_db()
        logger.info("Database initialized successfully.")
    except Exception as exc:
        logger.error(f"Database initialization failed: {exc}")
        raise
    yield
    logger.info("SmartExpenseAI shutting down.")


limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="AI-Powered Personal Expense Tracking and Prediction System",
    lifespan=lifespan,
)

# Rate limiter state
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ---------------------------------------------------------------------------
# Global exception handler
# ---------------------------------------------------------------------------

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error on {request.method} {request.url}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."}
    )


# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------

allowed_origins = settings.get_allowed_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# API Routers
# ---------------------------------------------------------------------------

app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(budgets.router)
app.include_router(analytics.router)
app.include_router(predictions.router)
app.include_router(imports.router)

# ---------------------------------------------------------------------------
# Health Check
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Health"])
def health_check():
    """Health-check endpoint for Render and uptime monitoring."""
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
    }

# ---------------------------------------------------------------------------
# Frontend Static Files & HTML Route Handlers
# ---------------------------------------------------------------------------

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


def _html(filename: str) -> FileResponse:
    return FileResponse(os.path.join(FRONTEND_DIR, filename))


@app.get("/", response_class=HTMLResponse)
def root():
    return _html("login.html")


@app.get("/login", response_class=HTMLResponse)
def login_page():
    return _html("login.html")


@app.get("/register", response_class=HTMLResponse)
def register_page():
    return _html("register.html")


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard_page():
    return _html("dashboard.html")


@app.get("/transactions", response_class=HTMLResponse)
def transactions_page():
    return _html("transactions.html")


@app.get("/budgets", response_class=HTMLResponse)
def budgets_page():
    return _html("budgets.html")


@app.get("/analytics", response_class=HTMLResponse)
def analytics_page():
    return _html("analytics.html")


@app.get("/predictions", response_class=HTMLResponse)
def predictions_page():
    return _html("prediction.html")
