# TaskTracker

## Важно!

Установить зависимости:
```
python -m venv .venv
source .venv/bin/activate
pip3 install -r requirements
```

## Документация

Проект использует Sphinx.

```bash
source .venv/bin/activate
make docs
```

HTML будет собран в `docs/build/html/index.html`.

На GitHub документация автоматически собирается workflow `.github/workflows/docs.yml`.
Для публикации в GitHub Pages включи: `Settings → Pages → Source → GitHub Actions`.
