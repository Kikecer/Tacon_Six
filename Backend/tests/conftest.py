import importlib
import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import sessionmaker


BACKEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_ROOT / ".env.test", override=False)


@pytest.fixture(scope="session", autouse=True)
def test_engine():
    password = os.environ.get("TACON_TEST_DB_PASSWORD")
    if not password:
        pytest.fail(
            "Falta TACON_TEST_DB_PASSWORD. Copia .env.test.example a .env.test "
            "y configura una contraseña local para la base de pruebas."
        )

    test_url = URL.create(
        "postgresql+psycopg",
        username="tacon_test_user",
        password=password,
        host="127.0.0.1",
        port=5433,
        database="tacon_six_test",
    )

    from app.core.config import settings

    development_url = make_url(settings.DATABASE_URL)
    test_identity = (test_url.host, test_url.port, test_url.database)
    development_identity = (
        development_url.host,
        development_url.port or 5432,
        development_url.database,
    )
    if (
        test_identity != ("127.0.0.1", 5433, "tacon_six_test")
        or test_url.database == development_url.database
        or test_identity == development_identity
    ):
        pytest.fail(
            "Configuración insegura: las pruebas requieren la base local "
            "tacon_six_test en 127.0.0.1:5433, separada de desarrollo."
        )

    engine = create_engine(test_url, pool_pre_ping=True)
    schema_may_exist = False
    test_base = None
    try:
        with engine.connect() as connection:
            database_name, database_user = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()

        if database_name != "tacon_six_test" or database_user != "tacon_test_user":
            pytest.fail(
                "La conexión no corresponde a la base y usuario exclusivos de pruebas."
            )

        importlib.import_module("app.models")
        from app.database.connection import Base as test_base

        schema_may_exist = True
        test_base.metadata.create_all(bind=engine)
        yield engine
    finally:
        if schema_may_exist and test_base is not None:
            test_base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture(autouse=True)
def clean_test_data(test_engine):
    yield

    from app.api.routes.datasets import UPLOAD_DIR
    from app.database.connection import Base
    from app.models.dataset import Dataset

    table_names = ", ".join(
        f'"{table.name}"'
        for table in Base.metadata.sorted_tables
    )
    if table_names:
        with test_engine.begin() as connection:
            file_paths = connection.execute(
                select(Dataset.file_path)
            ).scalars()
            upload_root = UPLOAD_DIR.resolve()
            for stored_path in file_paths:
                path = Path(stored_path).resolve()
                if path.parent == upload_root:
                    path.unlink(missing_ok=True)

            connection.execute(
                text(f"TRUNCATE TABLE {table_names} RESTART IDENTITY CASCADE")
            )


@pytest.fixture
def db_session(test_engine, clean_test_data):
    testing_session = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
    )
    db = testing_session()
    try:
        yield db
    finally:
        db.rollback()
        db.close()


@pytest.fixture
def client(test_engine, clean_test_data, monkeypatch):
    from app.database.connection import get_db
    from fastapi.testclient import TestClient

    app_module = importlib.import_module("app.main")
    testing_session = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
    )

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    previous_overrides = app_module.app.dependency_overrides.copy()
    app_module.app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(app_module, "engine", test_engine)

    try:
        with TestClient(app_module.app) as test_client:
            yield test_client
    finally:
        app_module.app.dependency_overrides.clear()
        app_module.app.dependency_overrides.update(previous_overrides)
