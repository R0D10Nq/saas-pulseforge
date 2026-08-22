# Руководство по развертыванию и настройке PulseForge

## Требования к окружению

- Docker 24+ и Docker Compose v2+
- Python 3.11+ (для локальной разработки без Docker)
- Node.js 20+ и npm 10+ (для локальной сборки фронтенда)

---

## Быстрый запуск через Docker Compose

1. Клонируйте репозиторий и перейдите в каталог проекта:
   ```bash
   cd "SaaS PulseForge"
   ```

2. Скопируйте файл переменных окружения:
   ```bash
   cp .env.example .env
   ```

3. Запустите сборку и старт всех сервисов:
   ```bash
   docker compose up --build -d
   ```

4. Примените миграции базы данных и загрузите демонстрационные данные:
   ```bash
   docker compose exec backend alembic upgrade head
   docker compose exec backend python -m app.scripts.seed
   ```

5. Сервисы будут доступны по следующим адресам:
   - Пользовательский интерфейс: `http://localhost`
   - Документация API (Swagger UI): `http://localhost/api/docs`
   - Тестовый целевой эндпоинт (Mock Target): `http://localhost:8080/webhook`

---

## Демонстрационные учетные записи

- Email: `demo@example.local`
- Пароль: `DemoPassword123!`

---

## Локальная разработка без Docker

### 1. Бэкенд
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # или .venv\Scripts\Activate в Windows
pip install -e .
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 2. Запуск воркера Celery
```bash
cd backend
celery -A app.workers.celery_app worker --loglevel=info
```

### 3. Фронтенд
```bash
cd frontend
npm install
npm run dev
```
