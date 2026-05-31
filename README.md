# TaskTracker

TaskTracker — веб-приложение на Django для командной работы над задачами.
Проект позволяет создавать команды, проекты и задачи, назначать исполнителей, отслеживать статусы, дедлайны, XP/coins, достижения и использовать встроенного AI-помощника для анализа описания задачи.

## Техническое задание

Функционал проекта:

* регистрация и авторизация пользователей;
* создание команды и присоединение к команде по invite-коду;
* создание проектов внутри команды;
* создание, редактирование и просмотр задач;
* назначение исполнителя задачи;
* смена статуса задачи;
* отображение профиля пользователя;
* система XP, coins, уровней и достижений;
* REST API для части функционала;
* встроенный AI-помощник для анализа задачи;
* русская/английская локализация интерфейса.
* наличие автоматических тестов;
* наличие документации;
* развёртывание на сервере;

## Стек

* Python
* Django
* Django REST Framework
* SQLite / PostgreSQL-compatible ORM
* Sphinx
* coverage.py
* Gunicorn
* Nginx

## Установка

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -r requirements.txt
```

## Настройка окружения

Создай файл `.env` локально или на сервере.

Для локального запуска:

```env
DJANGO_DEBUG=1
DJANGO_USE_HTTPS=0
OPENROUTER_API_KEY=your_key_here
```

Для production-сервера:

```env
DJANGO_DEBUG=0
DJANGO_USE_HTTPS=1
OPENROUTER_API_KEY=your_key_here
```

Файл `.env` содержит секреты и не должен попадать в git-репозиторий.

## Миграции и локальный запуск

```bash
python manage.py migrate
python manage.py runserver
```

При необходимости можно создать администратора:

```bash
python manage.py createsuperuser
```

## Production-запуск

В production проект запускается через Gunicorn и Nginx.
Схема и команды развёртывания описаны в `DEPLOYMENT.md`.

## Тестирование

```bash
coverage run manage.py test
coverage report
```

## Документация

```bash
make docs
```

HTML-документация собирается в:

```text
docs/build/html/index.html
```

## Структура репозитория

- `app/` — основное Django-приложение с командами, проектами, задачами и достижениями;
- `api/` — REST API проекта;
- `ai/` — интеграция с AI-помощником;
- `tasktracker_proj/` — настройки Django-проекта;
- `docs/` — исходники Sphinx-документации;
- `templates/` — HTML-шаблоны;
- `static/` — CSS/JS/изображения;
- `requirements.txt` — зависимости проекта;
- `DEPLOYMENT.md` — инструкция по развёртыванию;
- `patterns.txt` — описание применённых паттернов проектирования.
