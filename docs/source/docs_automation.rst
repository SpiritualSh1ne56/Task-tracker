Docs automation
===============

What is automated
-----------------

* Sphinx builds HTML docs from ``docs/source``.
* ``sphinx.ext.autodoc`` imports Python modules and pulls docstrings into the
  reference section.
* ``make docs`` builds docs locally from the repository root.
* GitHub Actions builds docs on pushes and pull requests.
* On ``main``/``master`` pushes, GitHub Actions can deploy ``docs/build/html``
  to GitHub Pages.

Local build
-----------

.. code-block:: bash

   source .venv/bin/activate
   make docs

Generated output:

.. code-block:: text

   docs/build/html/index.html

CI build
--------

Workflow file:

.. code-block:: text

   .github/workflows/docs.yml

For GitHub Pages deployment, open repository settings and set:

.. code-block:: text

   Settings → Pages → Build and deployment → Source → GitHub Actions

Adding new API docs
-------------------

Add a new ``.rst`` file in ``docs/source/reference/`` and copy the structure
from one of the existing reference pages. Then add the new page to
``docs/source/reference/index.rst``.

Use Sphinx ``automodule`` directives there to pull class/function docs directly
from Python docstrings.
