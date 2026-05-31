Local setup
===========

Установка зависимостей
----------------------

Из корня проекта:

.. code-block:: bash

   python -m venv .venv
   source .venv/bin/activate
   python -m pip install -U pip
   python -m pip install -r requirements.txt

База данных и запуск
--------------------

.. code-block:: bash

   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver

Переменные окружения
--------------------

Для обычной локальной разработки можно не задавать HTTPS-флаги.

.. list-table:: Основные переменные
   :header-rows: 1

   * - Variable
     - Meaning
     - Example
   * - ``DJANGO_DEBUG``
     - включает/выключает debug mode
     - ``1`` локально, ``0`` на сервере
   * - ``DJANGO_USE_HTTPS``
     - включает secure cookies и proxy ssl header
     - ``1`` на production за HTTPS reverse proxy
   * - ``DJANGO_MEDIA_ROOT``
     - путь до загружаемых медиа
     - ``/home/site1/app/tasktracker/media``
   * - ``OPENROUTER_API_KEY``
     - ключ для встроенного AI-помощника
     - задаётся только на сервере/локально, не коммитится

Локализация
-----------

После изменения переводимых строк:

.. code-block:: bash

   django-admin makemessages -l ru
   django-admin compilemessages

Для ``compilemessages`` нужен установленный GNU gettext.
