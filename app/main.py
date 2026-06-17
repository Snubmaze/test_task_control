import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api.bookings import router as bookings_router
from app.database import init_models
from app.logging_config import configure_logging, get_logger
from app.rate_limit import limiter

configure_logging()
logger = get_logger("api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("INIT_DB") == "1":
        await init_models()
        logger.info("schema_initialized")
    logger.info("api_started")
    yield


app = FastAPI(title="Booking Service", version="1.0.0", lifespan=lifespan)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.include_router(bookings_router)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
