from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.contact import router as contact_router
from app.api.health import router as health_router
from app.api.metrics import router as metrics_router
from app.api.test_email import router as test_email_router
from app.config import settings
from app.database.database import init_db
from app.middleware.logger_middleware import LoggerMiddleware
from app.middleware.rate_limiter import RateLimiterMiddleware
from app.middleware.security_middleware import SecurityMiddleware
from app.services.metrics_service import metrics_service
from app.utils.errors import global_exception_handler
from app.utils.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up")
    init_db()
    yield
    logger.info("Shutting down — saving metrics")
    metrics_service.save()


app = FastAPI(
    title="Contact Form API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecurityMiddleware)
app.add_middleware(RateLimiterMiddleware)
app.add_middleware(LoggerMiddleware)

app.add_exception_handler(Exception, global_exception_handler)

app.include_router(contact_router)
app.include_router(health_router)
app.include_router(metrics_router)
app.include_router(test_email_router)

app.mount("/", StaticFiles(directory="static", html=True), name="static")
