# PulseForge

Мультиарендная (Multi-tenant) SaaS-платформа для приема, валидации, надежной доставки, повторной отправки (replay) и мониторинга вебхуков и интеграционных событий.

---

## Возможности

- **Прием вебхуков (Ingestion Engine)**: Высокопроизводительный прием входящих HTTP-запросов (JSON, form-urlencoded, raw text), валидация HMAC SHA-256 подписи, проверка идемпотентности по заголовку `X-Event-ID`, быстрый ответ HTTP 202 Accepted.
- **Диспетчеризация и доставка (Delivery Engine)**: Фоновая доставка событий через Celery с контролем таймаутов и защитой от SSRF (блокировка приватных и локальных IP-адресов).
- **Повторные попытки (Retry Engine)**: Настраиваемая стратегия повторных попыток с экспоненциальной задержкой (backoff) для сетевых сбоев и ошибок 5xx/429.
- **Повторная отправка (Replay)**: Ручной перезапуск доставки любого события с созданием новой записи в истории доставок и фиксацией в журнале аудита.
- **Мультиарендность и безопасность (RBAC)**: Изоляция рабочих пространств (Workspaces), управление проектами и правами участников (OWNER, ADMIN, MEMBER, VIEWER).
- **Аналитика и здоровье эндпоинтов**: Сводные метрики доставки (Total Events, Success Rate, Average & P95 Latency), графики по дням и расчет статуса здоровья (Healthy, Degraded, Down).
- **Журнал аудита (Audit Log)**: Полный аудит ключевых действий пользователей в системе.

---

## Архитектура системы

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy 2.0 (Async), Alembic, Pydantic v2, Redis, Celery, httpx.
- **Frontend**: Vue 3, TypeScript, Vite, Pinia, Vue Router, Tailwind CSS, Chart.js.
- **Infrastructure**: Docker, Docker Compose, PostgreSQL 16, Redis 7, Nginx.
- **Testing & Quality**: Pytest, Pytest-asyncio, Pytest-cov, Ruff, ESLint, TypeScript Strict Mode.

---

## Быстрый старт с Docker Compose

1. Клонируйте репозиторий:
   ```bash
   git clone <repo_url>
   cd "SaaS PulseForge"
   ```

2. Создайте файл переменных окружения:
   ```bash
   cp .env.example .env
   ```

3. Запустите сборку и стек сервисов:
   ```bash
   docker compose up --build -d
   ```

4. Примените миграции базы данных и загрузите демонстрационные данные:
   ```bash
   docker compose exec backend alembic upgrade head
   docker compose exec backend python -m app.scripts.seed
   ```

5. Откройте приложение:
   - Пользовательский интерфейс: `http://localhost`
   - Документация API Swagger: `http://localhost/api/docs`
   - Демо-пользователь: `demo@example.local` / `DemoPassword123!`

---

## Пример отправки вебхука

```bash
curl -X POST \
  http://localhost/api/v1/ingest/<PUBLIC_KEY> \
  -H "Content-Type: application/json" \
  -H "X-Event-ID: evt_order_12345" \
  -d '{"event": "order.completed", "amount": 4990, "currency": "RUB"}'
```

---

## Команды управления (Makefile)

- `make up` — Запуск контейнеров в фоновом режиме
- `make down` — Остановка контейнеров
- `make build` — Пересборка образов
- `make migrate` — Применение миграций БД
- `make seed` — Заполнение демонстрационными данными
- `make test` — Запуск автоматических тестов
- `make lint` — Проверка линтерами (Ruff, ESLint)
- `make check` — Полный прогон проверок (Lint + Test + Build)

---

## Документация

Подробная документация находится в каталоге `docs/`:
- `docs/architecture.md` — Детальное описание архитектуры и потоков данных
- `docs/setup.md` — Инструкция по локальному развертыванию
- `docs/api.md` — Спецификация REST API
- `docs/changelog.md` — История изменений
