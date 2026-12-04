from contextlib import asynccontextmanager
import logging
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.responses import HTMLResponse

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

TAGS_METADATA = [
    {"name": "Авторизация", "description": "Вход сотрудников в систему, получение токена и демо-подсказок."},
    {"name": "Дашборд", "description": "Оперативная сводка, показатели загрузки, ADR и RevPAR."},
    {"name": "Номера и категории", "description": "Управление номерным фондом, тарифами и шахматкой занятости."},
    {"name": "Гости", "description": "Картотека постояльцев (CRM) и программа лояльности."},
    {"name": "Бронирования и проживания", "description": "Полный цикл брони, Check-in, Check-out, продление, услуги и печать чека."},
    {"name": "Дополнительные услуги", "description": "Справочник платных услуг отеля (питание, SPA, трансфер и др.)."},
    {"name": "Платежи и касса", "description": "Учет предоплат, финальных расчетов и возвратов."},
    {"name": "Хаускипинг (уборка)", "description": "Задачи горничных на уборку и техническое обслуживание номеров."},
    {"name": "Отчеты и экспорт", "description": "Выгрузка реестров в формат CSV для Excel."},
    {"name": "Система", "description": "Проверка работоспособности сервера."},
]

_SWAGGER_RU_SCRIPT = r"""
<style>
  .swagger-ui .topbar { display: none; }
  .hf-ru-banner {
    background: linear-gradient(135deg, #1d4ed8, #4f46e5);
    color: #fff;
    padding: 14px 24px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
  }
  .hf-ru-banner a {
    color: #fff;
    text-decoration: none;
    background: rgba(255,255,255,0.18);
    padding: 7px 14px;
    border-radius: 8px;
    font-weight: 600;
    font-size: 14px;
  }
</style>
<script>
(function() {
  var EXACT_MAP = {
    "Authorize": "Авторизоваться",
    "Available authorizations": "Доступная авторизация",
    "Authorized": "Авторизован",
    "Logout": "Выйти",
    "Close": "Закрыть",
    "Try it out": "Протестировать",
    "Cancel": "Отмена",
    "Execute": "Выполнить запрос",
    "Clear": "Очистить",
    "Parameters": "Параметры",
    "No parameters": "Нет параметров",
    "Name": "Имя",
    "Description": "Описание",
    "Request body": "Тело запроса",
    "Example Value": "Пример",
    "Schema": "Схема",
    "Schemas": "Схемы данных",
    "Responses": "Ответы",
    "Server response": "Ответ сервера",
    "Code": "Код",
    "Details": "Подробности",
    "Links": "Ссылки",
    "No links": "Нет ссылок",
    "Response body": "Тело ответа",
    "Response headers": "Заголовки ответа",
    "Request URL": "URL запроса",
    "Request duration": "Время выполнения",
    "Download": "Скачать",
    "Media type": "Тип данных",
    "Controls": "Управление",
    "Accept": "Формат ответа",
    "Send empty value": "Отправить пустое значение",
    "Collapse all": "Свернуть все",
    "Expand all": "Развернуть все",
    "Loading...": "Загрузка...",
    "Value:": "Токен:",
    "In:": "Расположение:",
    "Scheme:": "Схема:",
    "required": "обязательно",
    "* required": "* обязательно",
    "Required": "Обязательно",
    "Reset": "Сбросить",
    "Servers": "Серверы"
  };

  function insertBanner() {
    if (document.querySelector(".hf-ru-banner")) return;
    var banner = document.createElement("div");
    banner.className = "hf-ru-banner";
    banner.innerHTML = '<div><strong>HotelFlow PMS — Справочник REST API</strong><div style="font-size:13px;opacity:.9">Для тестирования защищенных методов нажмите «Авторизоваться» и вставьте access_token из POST /api/auth/login</div></div><a href="/">← Вернуться в интерфейс ИС</a>';
    document.body.insertBefore(banner, document.body.firstChild);
  }

  function shouldSkip(node) {
    var el = node.nodeType === 3 ? node.parentElement : node;
    if (!el) return true;
    return !!el.closest("pre, code, textarea, input, .microlight, .example, .highlight-code");
  }

  function translateTextNode(node) {
    if (!node || node.nodeType !== 3 || shouldSkip(node)) return;
    var raw = node.nodeValue;
    if (!raw) return;
    var trimmed = raw.trim();
    if (!trimmed) return;
    if (EXACT_MAP[trimmed]) {
      node.nodeValue = raw.replace(trimmed, EXACT_MAP[trimmed]);
    }
  }

  function translateAttributes(root) {
    root.querySelectorAll("input[placeholder]").forEach(function(inp) {
      if (inp.placeholder === "Filter by tag") {
        inp.placeholder = "Фильтр по разделу";
      }
    });
    root.querySelectorAll("[aria-label]").forEach(function(el) {
      var val = el.getAttribute("aria-label");
      if (EXACT_MAP[val]) el.setAttribute("aria-label", EXACT_MAP[val]);
    });
  }

  function translateTree(root) {
    if (!root) return;
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null, false);
    var cur;
    while ((cur = walker.nextNode())) {
      translateTextNode(cur);
    }
    if (root.querySelectorAll) translateAttributes(root);
  }

  function init() {
    insertBanner();
    var target = document.getElementById("swagger-ui") || document.body;
    translateTree(target);
    var observer = new MutationObserver(function(mutations) {
      mutations.forEach(function(m) {
        if (m.type === "characterData") {
          translateTextNode(m.target);
        } else if (m.addedNodes) {
          m.addedNodes.forEach(function(n) {
            if (n.nodeType === 3) translateTextNode(n);
            else if (n.nodeType === 1) translateTree(n);
          });
        }
      });
    });
    observer.observe(target, { childList: true, subtree: true, characterData: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
</script>
"""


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
        title="HotelFlow PMS — REST API",
        description="Программный интерфейс информационной системы автоматизации учета посетителей отеля.",
        version="1.0.0",
        openapi_tags=TAGS_METADATA,
        docs_url=None,
        redoc_url=None,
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

    @application.get(
        "/health",
        tags=["Система"],
        summary="Проверка состояния сервера",
        description="Возвращает статус доступности API-сервера.",
        response_description="Статус работы",
    )
    def health() -> dict[str, str]:
        return {"status": "ok"}

    def custom_openapi() -> dict[str, Any]:
        if application.openapi_schema:
            return application.openapi_schema
        schema = get_openapi(
            title=application.title,
            version=application.version,
            description=application.description,
            routes=application.routes,
            tags=TAGS_METADATA,
        )
        # Русификация стандартных ответов валидации FastAPI
        schemas = schema.get("components", {}).get("schemas", {})
        if "HTTPValidationError" in schemas:
            schemas["HTTPValidationError"]["title"] = "Ошибка валидации HTTP"
            props = schemas["HTTPValidationError"].get("properties", {})
            if "detail" in props:
                props["detail"]["title"] = "Список ошибок"
        if "ValidationError" in schemas:
            schemas["ValidationError"]["title"] = "Детали ошибки валидации"
            props = schemas["ValidationError"].get("properties", {})
            if "loc" in props:
                props["loc"]["title"] = "Путь к полю"
            if "msg" in props:
                props["msg"]["title"] = "Сообщение об ошибке"
            if "type" in props:
                props["type"]["title"] = "Тип ошибки"

        for path_item in schema.get("paths", {}).values():
            for op in path_item.values():
                if not isinstance(op, dict):
                    continue
                resps = op.get("responses", {})
                if "422" in resps:
                    resps["422"]["description"] = "Ошибка валидации входных данных"
        application.openapi_schema = schema
        return application.openapi_schema

    application.openapi = custom_openapi

    @application.get("/docs", include_in_schema=False)
    def russian_swagger_ui() -> HTMLResponse:
        resp = get_swagger_ui_html(
            openapi_url=application.openapi_url or "/openapi.json",
            title="HotelFlow PMS — Документация API",
            swagger_ui_parameters={
                "docExpansion": "list",
                "defaultModelsExpandDepth": 1,
                "displayRequestDuration": True,
                "filter": True,
            },
        )
        html = resp.body.decode("utf-8").replace("</body>", f"{_SWAGGER_RU_SCRIPT}</body>")
        return HTMLResponse(content=html)

    return application


app = create_app()