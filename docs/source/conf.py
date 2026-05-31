"""Sphinx configuration for TaskTracker docs."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tasktracker_proj.settings")
os.environ.setdefault("DJANGO_DEBUG", "0")
os.environ.setdefault("DJANGO_USE_HTTPS", "0")
os.environ.setdefault("OPENROUTER_API_KEY", "docs-build-dummy-key")

try:
    import django

    django.setup()
except Exception as exc:  # pragma: no cover - visible warning in docs build
    print(f"WARNING: Django setup failed while building docs: {exc}")

project = "TaskTracker"
copyright = "2026, TaskTracker team"
author = "TaskTracker team"
release = "May 2026"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx.ext.todo",
]

autosummary_generate = True
autodoc_member_order = "bysource"
autodoc_typehints = "description"
autodoc_default_options = {
    "members": True,
    "undoc-members": True,
    "show-inheritance": True,
}

napoleon_google_docstring = True
napoleon_numpy_docstring = True
todo_include_todos = True

language = "ru"
templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

html_theme = "alabaster"
html_static_path = ["_static"]
html_title = "TaskTracker docs"
html_show_sourcelink = True
