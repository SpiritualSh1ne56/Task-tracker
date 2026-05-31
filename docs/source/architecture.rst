Architecture
============

High-level flow
---------------

.. code-block:: text

   Browser
      │
      ▼
   Django URL routing ───────► app.views ───────► templates/static
      │                            │
      │                            └────────────► app.models / database
      │
      └──────────────────────► api.views ───────► serializers / auth token
                                   │
                                   └────────────► ai.llm / OpenRouter API

Django apps
-----------

``app``
   Основная бизнес-логика сайта. Здесь находятся модели ``Team``, ``Project``,
   ``Task``, ``Profile``, ``UserStats`` и логика страниц.

``api``
   REST API. По умолчанию используется token authentication из DRF, а отдельные
   endpoints явно открыты через ``AllowAny``.

``ai``
   Thin client для LLM. В документации используется dummy API key, чтобы импорт
   модулей во время сборки docs не требовал реального секрета.

Data model summary
------------------

``Team``
   Команда с владельцем и invite code.

``TeamMember``
   Связь пользователя и команды, включая роль.

``Project``
   Проект внутри команды. Может иметь teamlead и ограничение видимых задач.

``Task``
   Задача с автором, исполнителем, статусом, приоритетом, дедлайном и наградами.

``Profile`` / ``UserStats``
   Профиль, монеты, XP, уровень и активность участника.
