from app.database.connection import Base, engine
from app import models


def init_database():
    Base.metadata.create_all(bind=engine)

    print("Base de datos inicializada correctamente.")
    print("\nTablas registradas:")

    for table in Base.metadata.sorted_tables:
        print(f"- {table.name}")


if __name__ == "__main__":
    init_database()