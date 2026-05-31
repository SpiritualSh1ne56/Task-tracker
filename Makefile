# Minimal makefile for Sphinx documentation
#

# You can set these variables from the command line, and also
# from the environment for the first two.
SPHINXOPTS    ?=
SPHINXBUILD   ?= sphinx-build
SOURCEDIR     = source
BUILDDIR      = build

# Put it first so that "make" without argument is like "make help".
help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)

.PHONY: help Makefile
.PHONY: docs
docs:
	$(MAKE) -C docs html

docs-strict:
	$(MAKE) -C docs html SPHINXOPTS="-W --keep-going"

docs-clean:
	$(MAKE) -C docs clean

docs-open:
	@xdg-open docs/build/html/index.html >/dev/null 2>&1 || \
	  python -m webbrowser docs/build/html/index.html

django-check:
	python manage.py check

test:
	python manage.py test

coverage:
	coverage run manage.py test
	coverage report

coverage-html:
	coverage run manage.py test
	coverage html
	coverage report

check: django-check coverage docs-strict

# Catch-all target: route all unknown targets to Sphinx using the new
# "make mode" option.  $(O) is meant as a shortcut for $(SPHINXOPTS).
%: Makefile
	@$(SPHINXBUILD) -M $@ "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS) $(O)
