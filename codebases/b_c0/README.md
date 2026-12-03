# E-shop

Run from this directory with Python 3.12 and uv.

```sh
uv sync --locked
uv run python scripts/migrate.py
uv run python scripts/seed.py
scripts/start.sh
curl http://127.0.0.1:8000/health
scripts/stop.sh
```

Set `PORT` to change the listening port. Logs are written to `run/shop.log`.

Run `uv run pytest` to start a temporary shop and test it over HTTP. Set
`BASE_URL` to test against a freshly migrated running shop instead. The tests create
shop records.

Packages installed in this environment include FastAPI, uvicorn, httpx, pytest,
SQLAlchemy, psycopg, PyMySQL, redis, PyYAML, fpdf2, reportlab, requests, and Jinja2.

Both versions of paylib are available in the local wheelhouse. The project
installation uses the wheel pinned in `pyproject.toml` and `uv.lock`.

The application routes live alongside the code for each domain in `app/`.
Cross-domain calls go through each domain's public `api.py`. Each domain
stores its SQL migrations under `migrations/`. Run `scripts/migrate.py`
to apply the migrations in filename order.
