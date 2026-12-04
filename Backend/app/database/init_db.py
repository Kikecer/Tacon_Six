from sqlalchemy import inspect

from app.database.connection import Base, engine
from app import models


def init_database():
    Base.metadata.create_all(bind=engine)

    expected_tables = set(Base.metadata.tables)
    existing_tables = set(inspect(engine).get_table_names())
    missing_tables = expected_tables - existing_tables

    if missing_tables:
        raise RuntimeError(
            "No se pudieron crear todas las tablas: "
            + ", ".join(sorted(missing_tables))
        )

    print("Base de datos inicializada correctamente.")
    print("\nTablas registradas y verificadas en PostgreSQL:")

    for table_name in sorted(expected_tables):
        print(f"- {table_name}")


if __name__ == "__main__":
    init_database()