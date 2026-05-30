# API Documentation

## Base URL
```
http://localhost:8000/api
```

## Authentication

### Token Authorization for HTTP Client

**Авторизация:** Есть
**Метод:** Включение токена в заголовок `Authorization: Token <token>`

```http
Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b
```

**Реализация в `http_client/main.py`:**
- `APIClient` автоматически добавляет заголовок `Authorization` после логина
- Токен сохраняется в `~/.railtask_api_creds`
- Метод `restore_session()` восстанавливает сессию с токеном

---

## API Endpoints

### 1. Авторизация через токен (Login)

**Метод:** `POST /api/auth/login/`

**Request:**
```json
{
  "username": "string",
  "password": "string"
}
```

**Response (200):**
```json
{
  "token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
}
```

**Response (401):**
```json
{
  "error": "Invalid credentials"
}
```

---

### 2. Проверка авторизации

**Метод:** `GET /api/auth/check/`
**Авторизация:** Не требуется

**Response (200):**
```json
{
  "authenticated": true,
  "user": "username"
}
```

**Response (401):**
```json
{
  "authenticated": false
}
```

---

### 3. Запрос данных профиля пользователя

**Метод:** `GET /api/users/profile/`
**Авторизация:** Требуется (Token)

**Response (200):**
```json
{
  "bio": "string",
  "avatar": "url или null",
  "timezone": "Europe/Moscow",
  "github": "string",
  "display_name": "string",
  "coins": 0
}
```

**Обновление профиля:**
**Метод:** `PUT /api/users/profile/` или `PATCH /api/users/profile/`
**Авторизация:** Требуется (Token)

```json
{
  "bio": "Новый текст",
  "display_name": "Новое имя",
  "github": "username",
  "timezone": "Europe/Moscow"
}
```

---

### 4. Изменение денег пользователя

**Методы:**
- `POST /api/users/coins/` - Добавить XP к статистике пользователя (TeamMember)
- `POST /api/users/coins/profile/` - Добавить монеты к профилю пользователя
- `GET /api/users/stats/` - Получить статистику пользователя

**`POST /api/users/coins/`**
**Авторизация:** Требуется (Token)

```json
{
  "amount": 100
}
```

**Response (200):**
```json
{
  "xp": 100,
  "level": 2,
  "completed_tasks": 0,
  "current_streak": 0,
  "longest_streak": 0,
  "last_activity": null
}
```

---

**`POST /api/users/coins/profile/`**
**Авторизация:** Требуется (Token)

```json
{
  "amount": 50
}
```

**Response (200):**
```json
{
  "bio": "string",
  "avatar": "url",
  "timezone": "Europe/Moscow",
  "github": "string",
  "display_name": "string",
  "coins": 50
}
```

---

**`GET /api/users/stats/`**
**Авторизация:** Требуется (Token)

**Response (200):**
```json
{
  "xp": 100,
  "level": 2,
  "completed_tasks": 5,
  "current_streak": 3,
  "longest_streak": 7,
  "last_activity": "2026-05-17T12:00:00Z"
}
```

---

### 5. Получение всех заданий пользователя

**Метод:** `GET /api/users/tasks/`
**Авторизация:** Требуется (Token)

**Response (200):**
```json
{
  "tasks": [
    {
      "id": 1,
      "title": "Задание",
      "description": "Описание",
      "status": "todo|in_progress|review|done",
      "priority": "low|medium|high|urgent|very important",
      "project": {
        "id": 1,
        "name": "Проект"
      },
      "team": {
        "id": 1,
        "name": "Команда"
      },
      "assignee": {
        "id": 1,
        "user": "username"
      },
      "author": {
        "id": 2,
        "user": "author_username"
      },
      "tags": [
        {"id": 1, "name": "bug", "color": "#FF0000"}
      ],
      "due_date": "2026-05-20T12:00:00Z",
      "xp_reward": 10,
      "coins_reward": 5,
      "created_at": "2026-05-17T10:00:00Z",
      "updated_at": "2026-05-17T10:00:00Z",
      "completed_at": null,
      "is_overdue": false
    }
  ]
}
```

---

### 6. Метод сброса кода приглашения команды

**Метод:** `POST /api/teams/<team_id>/reset-invite-code/`
**Авторизация:** Требуется (Token), только владелец/админ команды

**Response (200):**
```json
{
  "team_id": 1,
  "old_code": "ABC123",
  "new_code": "XYZ789"
}
```

**Response (403):**
```json
{
  "error": "Недостаточно прав для выполнения операции"
}
```

---

### 7. LLM Invoke

**Метод:** `POST /api/llm/invoke/`
**Авторизация:** Не требуется

**Request:**
```json
{
  "prompt": "string",
  "system_prompt": "string (опционально)"
}
```

**Response (200):**
```json
{
  "answer": "Ответ от LLM модели"
}
```

**Response (400):**
```json
{
  "error": "Prompt is required"
}
```

**Response (500):**
```json
{
  "error": "API key is required..."
}
```

**Тестовая страница:** `/llm-test/`

---

## HTTP Client Usage

```python
from http_client.main import APIClient

client = APIClient("http://localhost:8000")

# Логин
client.login("username", "password")

# Проверка авторизации
if client.check_auth():
    print("Авторизован")

# GET запрос
response = client.get("users/profile/")

# POST запрос
response = client.post("users/coins/", json={"amount": 100})

# Получить задания пользователя
response = client.get_user_tasks()

# Сбросить код приглашения команды
response = client.reset_team_invite_code(team_id=1)
```

**Python:**
```python
import requests

# LLM Invoke через HTTP (без токена)
response = requests.post("http://localhost:8000/api/llm/invoke/", json={
    "prompt": "Hello, how are you?",
    "system_prompt": "You are a helpful assistant."
})
print(response.json())
```

---

## Модели данных

### Profile
| Поле | Тип | Описание |
|------|-----|----------|
| bio | TextField | О себе |
| avatar | ImageField | Аватар |
| timezone | CharField | Часовой пояс |
| github | CharField | GitHub username |
| display_name | CharField | Отображаемое имя |
| coins | PositiveIntegerField | Монеты |

### UserStats
| Поле | Тип | Описание |
|------|-----|----------|
| xp | PositiveIntegerField | Опыт |
| level | PositiveIntegerField | Уровень |
| completed_tasks | PositiveIntegerField | Выполнено задач |
| current_streak | PositiveIntegerField | Текущая серия |
| longest_streak | PositiveIntegerField | Лучшая серия |
| last_activity | DateTimeField | Последняя активность |

### Task
| Поле | Тип | Описание |
|------|-----|----------|
| status | CharField | todo, in_progress, review, done |
| priority | CharField | low, medium, high, urgent, very important |
| xp_reward | PositiveIntegerField | Награда XP |
| coins_reward | PositiveIntegerField | Награда монет |
| due_date | DateTimeField | Срок выполнения |