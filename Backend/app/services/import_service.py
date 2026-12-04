
from pathlib import Path
import pandas as pd


SUPPORTED_FORMATS = {".csv", ".xlsx", ".xls"}


class ImportService:

    @staticmethod
    def read_file(file_path: str) -> pd.DataFrame:
        """
        Lee un archivo CSV o Excel y devuelve sus datos.
        """

        path = Path(file_path)
        extension = path.suffix.lower()

        if extension not in SUPPORTED_FORMATS:
            raise ValueError(
                f"Formato no soportado: {extension}"
            )

        if extension == ".csv":
            try:
                return pd.read_csv(path)
            except UnicodeDecodeError:
                return pd.read_csv(path, encoding="latin-1")

        if extension in {".xlsx", ".xls"}:
            return pd.read_excel(path)

    @staticmethod
    def inspect_dataset(df: pd.DataFrame) -> dict:
        """
        Analiza la estructura y calidad básica del dataset.
        """

        total_rows = len(df)

        missing_values = df.isnull().sum().to_dict()

        duplicate_rows = int(df.duplicated().sum())

        empty_rows = int(df.isnull().all(axis=1).sum())

        valid_rows = total_rows - duplicate_rows - empty_rows

        invalid_rows = total_rows - valid_rows

        columns = [
            {
                "name": str(column),
                "data_type": str(df[column].dtype),
                "missing_values": int(df[column].isnull().sum())
            }
            for column in df.columns
        ]

        return {
            "total_rows": total_rows,
            "valid_rows": valid_rows,
            "invalid_rows": invalid_rows,
            "duplicate_rows": duplicate_rows,
            "empty_rows": empty_rows,
            "missing_values": missing_values,
            "columns": columns
        }

    @staticmethod
    def validate_columns(
        df: pd.DataFrame,
        required_columns: list[str]
    ) -> list[str]:
        """
        Comprueba si el dataset contiene las columnas necesarias.
        """

        normalized_columns = {
            str(column).strip().lower()
            for column in df.columns
        }

        missing_columns = [
            column
            for column in required_columns
            if column.strip().lower() not in normalized_columns
        ]

        return missing_columns
