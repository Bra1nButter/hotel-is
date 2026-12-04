# Архитектура ИС HotelFlow PMS

## Стек технологий
Информационная система автоматизации учета посетителей отеля построена по трехзвенной клиент-серверной архитектуре в Docker Compose:
- **База данных:** PostgreSQL 16 (отдельный контейнер `db` с сохранением данных в Docker volume `hotelflow_pgdata`).
- **Бэкенд:** Python 3.12 + FastAPI (`app` контейнер). Предоставляет REST API, интерактивную документацию `/docs` (Swagger UI) и раздает статические файлы клиентского приложения.
- **Фронтенд:** Чистый HTML5, CSS3 (адаптивная верстка, светлая и темная темы, печатные стили `@media print`) и модульный Vanilla JavaScript (ES6+).

## Принципы SOLID и SRP в бэкенде
Архитектура сервера разделена на изолированные слои, где каждый класс и модуль отвечает ровно за одну зону ответственности (Single Responsibility Principle):
1. **Core (`backend/core/`):** конфигурация (`AppConfig`), пул подключений и транзакции (`DatabaseManager`), хэширование паролей (`Pbkdf2PasswordHasher`) и токены (`HmacTokenService`), доменные исключения (`DomainError`).
2. **Schemas (`backend/schemas/`):** сфокусированные Pydantic-модели для валидации входных данных (Interface Segregation Principle).
3. **Repositories (`backend/repositories/`):** чистый слой SQL-запросов без бизнес-логики (`RoomRepository`, `GuestRepository`, `BookingRepository`, `ServiceRepository`, `PaymentRepository`, `HousekeepingRepository`, `AnalyticsRepository`, `StaffRepository`).
4. **Services (`backend/services/`):** слой бизнес-правил, расчетов, инвариантов и транзакционных сценариев (`BookingService`, `GuestService`, `RoomService`, `PaymentService`, `ServiceCatalogService`, `HousekeepingService`, `AnalyticsService`, `AuthService`).
5. **Routers (`backend/routers/`):** тонкий HTTP-слой, выполняющий маршрутизацию, проверку ролей (`require_roles`) и делегирование сервисам.
6. **Composition Root (`backend/dependencies.py`):** внедрение зависимостей по принципу Dependency Inversion Principle (DIP).