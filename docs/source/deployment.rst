Deployment notes
================

Production environment
----------------------

Recommended production flags:

.. code-block:: bash

   export DJANGO_DEBUG=0
   export DJANGO_USE_HTTPS=1
   export DJANGO_MEDIA_ROOT=/home/site1/app/tasktracker/media
   export OPENROUTER_API_KEY='...'

Django management commands
--------------------------

.. code-block:: bash

   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py compilemessages

Reverse proxy checklist
-----------------------

* HTTPS terminates at Nginx or another reverse proxy.
* Proxy passes ``X-Forwarded-Proto: https``.
* ``DJANGO_USE_HTTPS=1`` is enabled only on HTTPS production.
* Static files are served from ``STATIC_ROOT``.
* Media files are served from ``MEDIA_ROOT``.

Systemd checklist
-----------------

* service user owns the project directory files that need writes;
* ``WorkingDirectory`` points to the Django project root;
* virtualenv ``PATH`` is configured;
* environment variables are set in systemd drop-in or env file;
* Gunicorn binds to localhost behind Nginx.
