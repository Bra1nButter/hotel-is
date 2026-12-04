from dataclasses import dataclass
from typing import Callable

from fastapi import Depends, Header, Request

from backend.core.config import AppConfig
from backend.core.database import DatabaseManager
from backend.core.exceptions import ForbiddenError, UnauthorizedError
from backend.core.security import HmacTokenService, Pbkdf2PasswordHasher
from backend.rag.chunker import MarkdownChunker
from backend.rag.generator import AnswerGenerator, LocalExtractiveGenerator, OpenAICompatibleGenerator
from backend.rag.rag_service import ProjectRagService
from backend.rag.retriever import ProjectRetriever
from backend.rag.vectorizer import TfIdfVectorizer
from backend.repositories.analytics_repo import AnalyticsRepository
from backend.repositories.booking_repo import BookingRepository
from backend.repositories.guest_repo import GuestRepository
from backend.repositories.housekeeping_repo import HousekeepingRepository
from backend.repositories.payment_repo import PaymentRepository
from backend.repositories.room_repo import RoomRepository
from backend.repositories.service_repo import ServiceRepository
from backend.repositories.staff_repo import StaffRepository
from backend.services.analytics_service import AnalyticsService
from backend.services.auth_service import AuthService
from backend.services.booking_service import BookingService
from backend.services.guest_service import GuestService
from backend.services.housekeeping_service import HousekeepingService
from backend.services.payment_service import PaymentService
from backend.services.room_service import RoomService
from backend.services.service_catalog_service import ServiceCatalogService


@dataclass
class AppContainer:
    """Composition Root: связывает зависимости по принципу инверсии зависимостей (DIP)."""

    config: AppConfig
    db: DatabaseManager
    hasher: Pbkdf2PasswordHasher
    token_service: HmacTokenService
    staff_repo: StaffRepository
    auth_service: AuthService
    room_service: RoomService
    guest_service: GuestService
    booking_service: BookingService
    catalog_service: ServiceCatalogService
    payment_service: PaymentService
    housekeeping_service: HousekeepingService
    analytics_service: AnalyticsService
    rag_service: ProjectRagService


def build_container(config: AppConfig) -> AppContainer:
    db = DatabaseManager(config.database_url)
    hasher = Pbkdf2PasswordHasher()
    token_service = HmacTokenService(config.secret_key, config.token_ttl_seconds)

    staff_repo = StaffRepository(db)
    room_repo = RoomRepository(db)
    guest_repo = GuestRepository(db)
    booking_repo = BookingRepository(db)
    service_repo = ServiceRepository(db)
    payment_repo = PaymentRepository(db)
    hk_repo = HousekeepingRepository(db)
    analytics_repo = AnalyticsRepository(db)

    auth_service = AuthService(staff_repo, hasher, token_service, config.show_demo_hints)
    room_service = RoomService(room_repo, booking_repo)
    guest_service = GuestService(guest_repo)
    booking_service = BookingService(
        booking_repo=booking_repo,
        room_repo=room_repo,
        guest_repo=guest_repo,
        service_repo=service_repo,
        payment_repo=payment_repo,
        guest_service=guest_service,
    )
    catalog_service = ServiceCatalogService(service_repo, booking_repo)
    payment_service = PaymentService(payment_repo, booking_repo, booking_service)
    housekeeping_service = HousekeepingService(hk_repo, room_repo)
    analytics_service = AnalyticsService(analytics_repo)

    local_gen = LocalExtractiveGenerator()
    generator: AnswerGenerator = (
        OpenAICompatibleGenerator(
            api_key=config.llm_api_key,
            base_url=config.llm_base_url,
            model=config.llm_model,
            fallback=local_gen,
        )
        if config.llm_api_key
        else local_gen
    )
    retriever = ProjectRetriever(config.base_dir, MarkdownChunker(), TfIdfVectorizer())
    rag_service = ProjectRagService(retriever, generator)

    return AppContainer(
        config=config,
        db=db,
        hasher=hasher,
        token_service=token_service,
        staff_repo=staff_repo,
        auth_service=auth_service,
        room_service=room_service,
        guest_service=guest_service,
        booking_service=booking_service,
        catalog_service=catalog_service,
        payment_service=payment_service,
        housekeeping_service=housekeeping_service,
        analytics_service=analytics_service,
        rag_service=rag_service,
    )


def get_container(request: Request) -> AppContainer:
    return request.app.state.container


def get_current_user(
    authorization: str | None = Header(default=None),
    container: AppContainer = Depends(get_container),
) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError("Требуется авторизация (отсутствует токен доступа).")
    token = authorization.split(" ", 1)[1].strip()
    payload = container.token_service.decode_token(token)
    if not payload:
        raise UnauthorizedError("Сессия истекла или токен недействителен.")
    staff = container.staff_repo.get_by_id(int(payload["sub"]))
    if not staff or not staff["is_active"]:
        raise UnauthorizedError("Пользователь не найден или деактивирован.")
    return staff


def require_roles(*allowed_roles: str) -> Callable[..., dict]:
    def dependency(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in allowed_roles:
            raise ForbiddenError("Недостаточно прав для выполнения этого действия.")
        return user

    return dependency