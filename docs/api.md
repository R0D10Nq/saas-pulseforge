# Спецификация REST API PulseForge

## Базовый URL
- API v1: `/api/v1`
- Документация OpenAPI / Swagger: `/api/docs`
- Спецификация OpenAPI JSON: `/api/openapi.json`

---

## Формат ответов об ошибках

Все ошибки API возвращаются в унифицированном формате:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Человекочитаемое описание ошибки",
    "details": {}
  }
}
```

Коды ошибок (Error Codes):
- `UNAUTHORIZED`: Требуется авторизация
- `INVALID_CREDENTIALS`: Неверный email или пароль
- `FORBIDDEN`: Недостаточно прав для выполнения действия
- `EMAIL_ALREADY_EXISTS`: Пользователь с таким email уже существует
- `WORKSPACE_NOT_FOUND`: Рабочее пространство не найдено
- `PROJECT_NOT_FOUND`: Проект не найден
- `ENDPOINT_NOT_FOUND`: Эндпоинт не найден
- `EVENT_NOT_FOUND`: Событие не найдено
- `INVALID_SIGNATURE`: Некорректная HMAC подпись
- `PAYLOAD_TOO_LARGE`: Превышен лимит размера тела запроса (1 МБ)
- `RATE_LIMITED`: Превышен лимит частоты запросов
- `INVALID_TARGET_URL`: Некорректный или запрещенный целевой URL (SSRF)
- `ENDPOINT_DISABLED`: Эндпоинт отключен
- `REPLAY_NOT_ALLOWED`: Повторная отправка запрещена для данного события/эндпоинта
- `VALIDATION_ERROR`: Ошибка валидации входных параметров

---

## Основные эндпоинты

### Аутентификация (`/api/v1/auth`)
- `POST /api/v1/auth/register` — Регистрация нового пользователя
- `POST /api/v1/auth/login` — Вход и получение пары токенов (Access + Refresh)
- `POST /api/v1/auth/refresh` — Обновление Access токена по Refresh токену
- `POST /api/v1/auth/logout` — Завершение сессии
- `GET /api/v1/auth/me` — Получение профиля текущего пользователя

### Рабочие пространства (`/api/v1/workspaces`)
- `GET /api/v1/workspaces` — Список пространств текущего пользователя
- `POST /api/v1/workspaces` — Создание нового рабочего пространства
- `GET /api/v1/workspaces/{workspace_id}` — Получение данных пространства
- `PUT /api/v1/workspaces/{workspace_id}` — Обновление пространства
- `DELETE /api/v1/workspaces/{workspace_id}` — Удаление пространства (только OWNER)
- `GET /api/v1/workspaces/{workspace_id}/members` — Список участников
- `POST /api/v1/workspaces/{workspace_id}/members` — Добавление/приглашение участника
- `PUT /api/v1/workspaces/{workspace_id}/members/{user_id}` — Изменение роли участника
- `DELETE /api/v1/workspaces/{workspace_id}/members/{user_id}` — Удаление участника

### Проекты (`/api/v1/workspaces/{workspace_id}/projects`)
- `GET /api/v1/workspaces/{workspace_id}/projects` — Список проектов
- `POST /api/v1/workspaces/{workspace_id}/projects` — Создание проекта
- `GET /api/v1/workspaces/{workspace_id}/projects/{project_id}` — Получение проекта
- `PUT /api/v1/workspaces/{workspace_id}/projects/{project_id}` — Редактирование проекта
- `DELETE /api/v1/workspaces/{workspace_id}/projects/{project_id}` — Удаление проекта

### Эндпоинты (`/api/v1/workspaces/{workspace_id}/projects/{project_id}/endpoints`)
- `GET /api/v1/workspaces/{workspace_id}/projects/{project_id}/endpoints` — Список эндпоинтов
- `POST /api/v1/workspaces/{workspace_id}/projects/{project_id}/endpoints` — Создание эндпоинта (возвращает секрет подписи)
- `GET /api/v1/workspaces/{workspace_id}/projects/{project_id}/endpoints/{endpoint_id}` — Данные эндпоинта
- `PUT /api/v1/workspaces/{workspace_id}/projects/{project_id}/endpoints/{endpoint_id}` — Обновление настроек
- `DELETE /api/v1/workspaces/{workspace_id}/projects/{project_id}/endpoints/{endpoint_id}` — Удаление эндпоинта

### Ingestion API (Публичный прием)
- `POST /api/v1/ingest/{public_key}` — Прием вебхук-события (HTTP 202 Accepted)

### События и Доставки (`/api/v1/workspaces/{workspace_id}/events`)
- `GET /api/v1/workspaces/{workspace_id}/events` — Список событий с фильтрацией и пагинацией
- `GET /api/v1/workspaces/{workspace_id}/events/{event_id}` — Детали события с историей доставок
- `POST /api/v1/workspaces/{workspace_id}/events/{event_id}/replay` — Повторная отправка события

### Аналитика (`/api/v1/workspaces/{workspace_id}/analytics`)
- `GET /api/v1/workspaces/{workspace_id}/analytics/overview` — Сводные метрики и графики
- `GET /api/v1/workspaces/{workspace_id}/analytics/endpoint-health` — Статусы здоровья эндпоинтов

### Журнал аудита (`/api/v1/workspaces/{workspace_id}/audit-logs`)
- `GET /api/v1/workspaces/{workspace_id}/audit-logs` — Список записей аудита

### Проверка работоспособности
- `GET /health` — Базовая проверка процесса приложения
- `GET /health/ready` — Проверка доступности PostgreSQL и Redis
