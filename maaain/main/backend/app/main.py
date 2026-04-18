import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from app.api.routes_analyze import router as analyze_router
from app.api.routes_chat import router as chat_router
from app.api.routes_ingest import router as ingest_router
from app.api.routes_output import router as output_router
from app.api.routes_state import router as state_router
from app.api.routes_system import router as system_router
from app.core.config import settings
from app.core.database import Base, engine

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("YouFirst startup: creating database tables")
    Base.metadata.create_all(bind=engine)
    yield
    logger.info("YouFirst shutdown")


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.include_router(ingest_router)
app.include_router(chat_router)
app.include_router(analyze_router)   # POST /analyze/report, POST /analyze/questionnaire, GET /analyze/context
app.include_router(output_router)    # GET /output — canonical unified output
app.include_router(state_router)     # GET /state, /insights, /risks (kept for debug)
app.include_router(system_router)
