# Архитектура ИС HotelFlow PMS

## Стек технологий и контейнеры Docker
Информационная система автоматизации учета посетителей отеля построена по трехзвенной клиент-серверной архитектуре в Docker Compose (3 изолированных контейнера):
1. **Контейнер `db` (`hotelflow_db`, PostgreSQL 16):** хранит реляционные данные (9 таблиц в 3НФ) с сохранением состояния в Docker volume `hotelflow_pgdata`.
2. **Контейнер `backend` (`hotelflow_backend`, Python 3.12 + FastAPI):** реализует бизнес-логику, авторизацию, транзакции и REST API, а также автоматическую документацию Swagger UI (`/docs`).
3. **Контейнер `frontend` (`hotelflow_frontend`, Nginx 1.27):** отдает статический интерфейс (`HTML5 + CSS3 + Vanilla JS`) на порту `8000` и проксирует запросы `/api/*`, `/docs`, `/openapi.json` на `backend:8000`.

## Принципы SOLID и SRP в бэкенде
Архитектура сервера разделена на изолированные слои:
- **Core (`backend/core/`):** конфигурация (`AppConfig`), пул подключений и границы транзакций (`DatabaseManager`), хэширование паролей (`Pbkdf2PasswordHasher`) и выпуск JWT-токенов (`HmacTokenService`), доменные исключения (`DomainError`).
- **Schemas (`backend/schemas/`):** сфокусированные Pydantic-модели для валидации входных данных (Interface Segregation Principle).
- **Repositories (`backend/repositories/`):** чистый слой SQL-запросов без бизнес-логики (`RoomRepository`, `GuestRepository`, `BookingRepository`, `ServiceRepository`, `PaymentRepository`, `HousekeepingRepository`, `AnalyticsRepository`, `StaffRepository`).
- **Services (`backend/services/`):** слой бизнес-правил, расчетов, инвариантов и транзакционных сценариев (`BookingService`, `GuestService`, `RoomService`, `PaymentService`, `ServiceCatalogService`, `HousekeepingService`, `AnalyticsService`, `AuthService`).
- **Routers (`backend/routers/`):** тонкий HTTP-слой, выполняющий маршрутизацию, проверку ролей (`require_roles`) и делегирование сервисам.
- **Composition Root (`backend/dependencies.py`):** внедрение зависимостей по принципу Dependency Inversion Principle (DIP).