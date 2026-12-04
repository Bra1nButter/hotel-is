from contextlib import asynccontextmanager
import logging
import mimetypes

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.core.config import AppConfig
from backend.core.exceptions import register_exception_handlers
from backend.core.startup import bootstrap_staff_passwords, wait_for_database
from backend.dependencies import build_container
from backend.routers import (
    auth,
    bookings,
    dashboard,
    guests,
    housekeeping,
    payments,
    rag,
    reports,
    rooms,
    services,
)

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

# Гарантируем корректные MIME-типы для ES-модулей в минимальном Docker-образе
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")


def create_app() -> FastAPI:
    config = AppConfig.from_env()
    container = build_container(config)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        wait_for_database(container.db)
        bootstrap_staff_passwords(container.db, container.hasher)
        container.rag_service.initialize()
        application.state.container = container
        yield
        container.db.close_pool()

    application = FastAPI(
        title="HotelFlow PMS API",
        description="Информационная система автоматизации учета посетителей отеля (SOLID + RAG)",
        version="1.0.0",
        lifespan=lifespan,
    )
    application.state.container = container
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
        rag.router,
    ):
        application.include_router(r)

    frontend_dir = config.base_dir / "frontend"
    application.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

    @application.get("/health", tags=["Система"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(str(frontend_dir / "index.html"))

    return application


app = create_app()