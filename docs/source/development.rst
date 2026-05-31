Development workflow
====================

Before commit
-------------

.. code-block:: bash

   python manage.py check
   python manage.py test
   make docs

Recommended branch flow
-----------------------

.. code-block:: bash

   git checkout -b feature/my-change
   # code...
   python manage.py check
   python manage.py test
   make docs
   git add .
   git commit -m "Add my change"

Docs style
----------

* Public functions/classes should have docstrings.
* Keep architecture docs in ``docs/source/*.rst``.
* Keep generated/reference docs in ``docs/source/reference/``.
* Do not commit secrets, local DB, virtualenv or uploaded media.

Useful commands
---------------

.. code-block:: bash

   # build HTML docs
   make docs

   # remove docs build output
   make docs-clean

   # open generated docs locally on Linux
   make docs-open
