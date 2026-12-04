# Руководство по REST API и отчетности

## Основные группы эндпоинтов REST API
Интерактивная спецификация OpenAPI доступна по адресу `http://localhost:8000/docs`.
- `/api/auth/*` — вход (`POST /api/auth/login`), профиль (`/me`), подсказки демо-аккаунтов (`/demo-hints`).
- `/api/dashboard/summary` — KPI отеля (Occupancy, ADR, RevPAR), заезды/выезды на сегодня, динамика выручки за 7 дней.
- `/api/rooms/*` и `/api/categories/*` — управление категориями, номерным фондом, подбор свободных номеров (`/available`) и данные шахматки (`/rack`).
- `/api/guests/*` — CRM постояльцев, поиск и история проживаний.
- `/api/bookings/*` — создание, заселение (`/check-in`), выселение (`/check-out`), продление (`/extend`), отмена (`/cancel`), начисление услуг (`/services`), печатная форма счета (`/receipt`).
- `/api/payments/*` — кассовый журнал и проведение оплат.
- `/api/housekeeping/*` — заявки на уборку и ремонт.
- `/api/reports/export/{dataset}` — выгрузка таблиц `guests`, `bookings`, `payments` в формате CSV (UTF-8 с BOM для корректного открытия в Excel).