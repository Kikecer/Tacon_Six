# Backend tests

The test suite uses a dedicated PostgreSQL 16 container and database. It does
not use the development container or its database. The test container stores
data in temporary storage and is bound only to `127.0.0.1:5433`.

From the `Backend` directory in PowerShell:

```powershell
Copy-Item .env.test.example .env.test
```

Set a local-only value for `TACON_TEST_DB_PASSWORD` in `.env.test`. Then:

```powershell
& 'C:\tacon-six-venv\Scripts\Activate.ps1'
pip install -r requirements-dev.txt
docker compose --env-file .env.test -f docker-compose.test.yml up -d --wait
python -m pytest -q
docker compose --env-file .env.test -f docker-compose.test.yml down
```

The pytest fixtures require the exact test database name, user, host, and port,
compare the target with the configured development database, and redirect
FastAPI database access to the test engine. They create and drop the test schema
only after confirming the connected database and user.
