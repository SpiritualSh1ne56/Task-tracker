# Развёртывание TaskTracker

## Общая схема

TaskTracker развёрнут как веб-приложение на Django.

Схема обработки запроса:

```text
Пользовательский браузер
        ↓ HTTPS
Nginx reverse proxy
        ↓ proxy_pass
Gunicorn
        ↓ WSGI
Django-приложение TaskTracker
        ↓ ORM
База данных
```

Nginx принимает внешние HTTP/HTTPS-запросы, обрабатывает TLS-сертификат, отдаёт статические файлы и проксирует динамические запросы в Gunicorn. Gunicorn запускает Django-приложение через WSGI.

## Компоненты развёртывания

* **Django** — основное серверное приложение.
* **Gunicorn** — production WSGI-сервер для запуска Django.
* **Nginx** — reverse proxy перед Gunicorn.
* **systemd** — управление процессом Gunicorn как системным сервисом.
* **.env** — файл с переменными окружения и секретами.
* **Git** — получение актуальной версии проекта на сервере.

## Переменные окружения

На сервере используется файл `.env`, который не хранится в git-репозитории.

Пример production-настроек:

```env
DJANGO_DEBUG=0
DJANGO_USE_HTTPS=1
OPENROUTER_API_KEY=your_key_here
```

Файл `.env` содержит секретные данные, поэтому он должен быть добавлен в `.gitignore`.

## Первичная установка на сервере

```bash
cd /home/site1/app

git clone <URL_РЕПОЗИТОРИЯ> tasktracker
cd tasktracker

python3 -m venv .venv
source .venv/bin/activate

python -m pip install -U pip
python -m pip install -r requirements.txt

python manage.py migrate
python manage.py collectstatic --noinput
python manage.py compilemessages
```

После этого на сервере создаётся файл `.env` с production-настройками.

## Production-запуск

В production проект не запускается через `runserver`. Вместо этого используется Gunicorn, который управляется через systemd.

Пример запуска Gunicorn вручную:

```bash
/home/site1/app/tasktracker/.venv/bin/gunicorn \
    --workers 2 \
    --bind 127.0.0.1:8001 \
    tasktracker_proj.wsgi:application
```

В рабочем развёртывании Gunicorn запускается как systemd-сервис.

## Systemd-сервис

Пример файла сервиса:

```ini
[Unit]
Description=TaskTracker Gunicorn App
After=network-online.target
Wants=network-online.target

[Service]
User=site1
Group=site1
WorkingDirectory=/home/site1/app/tasktracker
Environment="PATH=/home/site1/app/tasktracker/.venv/bin"
Environment="PYTHONUNBUFFERED=1"
ExecStart=/home/site1/app/tasktracker/.venv/bin/gunicorn \
    --workers 2 \
    --bind 127.0.0.1:8001 \
    tasktracker_proj.wsgi:application
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Команды управления сервисом:

```bash
sudo systemctl daemon-reload
sudo systemctl enable tasktracker
sudo systemctl start tasktracker
sudo systemctl status tasktracker
```

Перезапуск после обновления проекта:

```bash
sudo systemctl restart tasktracker
```

## Nginx reverse proxy

Nginx принимает запросы от пользователей и передаёт их в Gunicorn.

Пример схемы конфигурации:

```nginx
server {
    listen 80;
    server_name tasktracker.fire-k.ru;

    location /static/ {
        alias /home/site1/app/tasktracker/static/;
    }

    location /media/ {
        alias /home/site1/app/tasktracker/media/;
    }

    location / {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Если используется HTTPS, Nginx также обрабатывает TLS-сертификат и перенаправляет HTTP-запросы на HTTPS.

Проверка конфигурации и перезапуск:

```bash
sudo nginx -t
sudo systemctl reload nginx
sudo systemctl status nginx
```

## Автоматизированное обновление проекта

Для воспроизводимого развёртывания используется скрипт `scripts/deploy.sh`.

```bash
#!/usr/bin/env bash
set -euo pipefail

cd /home/site1/app/tasktracker

git pull

source .venv/bin/activate
python -m pip install -r requirements.txt

python manage.py migrate
python manage.py collectstatic --noinput
python manage.py compilemessages || true

sudo systemctl restart tasktracker
sudo systemctl reload nginx

python manage.py check
```

Скрипт выполняет основные действия развёртывания:

* получает новую версию проекта из git;
* устанавливает зависимости;
* применяет миграции базы данных;
* собирает статические файлы;
* компилирует переводы;
* перезапускает Gunicorn-сервис;
* перезагружает Nginx;
* проверяет корректность Django-проекта.

Запуск:

```bash
bash scripts/deploy.sh
```

## Проверка работоспособности

После развёртывания выполняются команды:

```bash
systemctl status tasktracker
systemctl status nginx
curl -I https://tasktracker.fire-k.ru
```

Также можно проверить Django-проект:

```bash
source .venv/bin/activate
python manage.py check
python manage.py test
```

## Логи приложения

В проекте настроено логирование Django-приложения. Логи содержат:

* временную метку;
* уровень сообщения;
* имя модуля;
* текст события.

Это позволяет восстановить последовательность событий во время работы приложения.

Пример формата логов:

```text
2026-05-31 12:00:00 INFO app.views: Task created by user 1
2026-05-31 12:01:15 WARNING app.views: Forbidden task access by user 3
2026-05-31 12:02:40 ERROR ai.llm: AI provider failed
```

## Итог

Развёртывание TaskTracker является воспроизводимым: проект можно получить из git, установить зависимости из `requirements.txt`, применить миграции, собрать статику и запустить через Gunicorn + Nginx.

Работа проекта подтверждается логами systemd, логами Nginx и статусом сервисов на сервере.
