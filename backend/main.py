from contextlib import asynccontextmanager
import logging

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import AppConfig
from backend.core.exceptions import register_exception_handlers
from backend.core.startup import (
    bootstrap_staff_passwords,
    ensure_schema_initialized,
    wait_for_database,
)
from backend.dependencies import build_container
from backend.routers import (
    auth,
    bookings,
    dashboard,
    guests,
    housekeeping,
    payments,
    reports,
    rooms,
    services,
)

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


def create_app() -> FastAPI:
    config = AppConfig.from_env()
    container = build_container(config)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        wait_for_database(container.db)
        ensure_schema_initialized(container.db, config.base_dir / "db" / "init.sql")
        bootstrap_staff_passwords(container.db, container.hasher)
        application.state.container = container
        yield
        container.db.close_pool()

    application = FastAPI(
        title="HotelFlow PMS API",
        description="Информационная система автоматизации учета посетителей отеля (SOLID + SRP)",
        version="1.0.0",
        lifespan=lifespan,
    )
    application.state.container = container
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(application)

    for r in (
        auth.router,
        dashboard.router,
        rooms.router,
        guests.router,
        bookings.router,
        services.router,
        payments.router,
        housekeeping.router,
        reports.router,
    ):
        application.include_router(r)

    @application.get("/health", tags=["Система"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return application


app = create_app()