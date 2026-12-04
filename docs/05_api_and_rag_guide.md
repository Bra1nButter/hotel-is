# Руководство по REST API, отчетам и модулю RAG

## Основные группы эндпоинтов REST API
Интерактивная спецификация OpenAPI доступна по адресу `/docs`.
- `/api/auth/*` — вход (`POST /api/auth/login`), профиль (`/me`), подсказки демо-аккаунтов (`/demo-hints`).
- `/api/dashboard/summary` — KPI отеля (Occupancy, ADR, RevPAR), заезды/выезды на сегодня, динамика выручки за 7 дней.
- `/api/rooms/*` и `/api/categories/*` — управление категориями, номерным фондом, подбор свободных номеров (`/available`) и данные шахматки (`/rack`).
- `/api/guests/*` — CRM постояльцев, поиск и история проживаний.
- `/api/bookings/*` — создание, заселение (`/check-in`), выселение (`/check-out`), продление (`/extend`), отмена (`/cancel`), начисление услуг (`/services`), печатная форма счета (`/receipt`).
- `/api/payments/*` — кассовый журнал и проведение оплат.
- `/api/housekeeping/*` — заявки на уборку и ремонт.
- `/api/reports/export/{dataset}` — выгрузка таблиц `guests`, `bookings`, `payments` в формате CSV (UTF-8 с BOM для корректного открытия в Excel).

## Встроенный модуль RAG по проекту
Модуль `backend/rag/` реализует полноценный конвейер Retrieval-Augmented Generation:
1. **MarkdownChunker (`chunker.py`)** разбивает документацию в `docs/`, `README.md` и DDL таблиц из `db/init.sql` на семантические фрагменты с сохранением иерархии заголовков.
2. **TfIdfVectorizer (`vectorizer.py`)** строит разреженные L2-нормализованные векторы с учетом стемминга и символьных 4-грамм (для устойчивости к падежам русского языка).
3. **ProjectRetriever (`retriever.py`)** находит Top-K наиболее релевантных фрагментов по косинусному сходству.
4. **AnswerGenerator (`generator.py`)** работает по принципу Open/Closed: по умолчанию используется автономный `LocalExtractiveGenerator` (работает без интернета и API-ключей), а при указании `LLM_API_KEY` в `.env` автоматически подключается `OpenAICompatibleGenerator` с резервным откатом на локальный генератор.