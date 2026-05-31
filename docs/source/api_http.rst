HTTP API
========

Base path: ``/api/``.

Auth
----

Большинство endpoints требуют header:

.. code-block:: text

   Authorization: Token <token>

Получение токена:

.. code-block:: http

   POST /api/auth/login/ HTTP/1.1
   Content-Type: application/json

   {"username": "user", "password": "password"}

Endpoints
---------

.. list-table:: API routes
   :header-rows: 1

   * - Method
     - Path
     - Purpose
     - Auth
   * - ``POST``
     - ``/api/auth/login/``
     - получить DRF token
     - no
   * - ``GET``
     - ``/api/auth/check/``
     - проверить token
     - token header
   * - ``GET``, ``PUT``, ``PATCH``
     - ``/api/users/profile/``
     - получить или изменить профиль
     - yes
   * - ``POST``
     - ``/api/users/coins/``
     - добавить XP участнику команды
     - yes
   * - ``POST``
     - ``/api/users/coins/profile/``
     - добавить coins профилю
     - yes
   * - ``GET``
     - ``/api/users/stats/``
     - получить статистику пользователя
     - yes
   * - ``GET``
     - ``/api/users/tasks/``
     - получить задачи пользователя
     - yes
   * - ``POST``
     - ``/api/teams/<team_id>/reset-invite-code/``
     - сбросить invite code команды
     - owner/admin
   * - ``POST``
     - ``/api/llm/invoke/``
     - вызвать встроенный AI-помощник
     - no

Curl examples
-------------

.. code-block:: bash

   curl -X POST http://127.0.0.1:8000/api/auth/login/ \
     -H 'Content-Type: application/json' \
     -d '{"username":"fire-k","password":"pass"}'

   curl http://127.0.0.1:8000/api/users/profile/ \
     -H 'Authorization: Token YOUR_TOKEN'
