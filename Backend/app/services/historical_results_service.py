from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation

import pandas as pd
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.competition import Competition
from app.models.dataset import Dataset
from app.models.match import Match
from app.models.season import Season
from app.models.team import Team
from app.schemas.dataset import DatasetStatus
from app.services.import_service import ImportService


REQUIRED_COLUMNS = [
    "match_date",
    "home_team",
    "away_team",
    "home_score",
    "away_score",
]


class DatasetProcessingError(Exception):
    pass


class HistoricalResultsService:
    @classmethod
    def process(cls, db: Session, dataset: Dataset) -> dict:
        dataset.status = DatasetStatus.PROCESSING.value
        db.commit()

        try:
            competition_id = cls._get_competition_id(db, dataset)

            try:
                dataframe = ImportService.read_file(dataset.file_path)
            except (OSError, ValueError, ImportError) as error:
                raise DatasetProcessingError(
                    f"No se pudo leer el archivo del dataset: {error}"
                ) from error

            total_rows = len(dataframe)
            missing_columns = ImportService.validate_columns(
                dataframe,
                REQUIRED_COLUMNS,
            )

            normalized_columns = [
                str(column).strip().lower()
                for column in dataframe.columns
            ]
            if len(normalized_columns) != len(set(normalized_columns)):
                dataset.total_rows = total_rows
                dataset.valid_rows = 0
                dataset.invalid_rows = total_rows
                dataset.status = DatasetStatus.FAILED.value
                db.commit()
                return cls._summary(
                    dataset,
                    total_rows=total_rows,
                    imported_rows=0,
                    rejected_rows=total_rows,
                    duplicate_rows=0,
                    errors=["El archivo contiene nombres de columnas duplicados."],
                )

            if missing_columns:
                dataset.total_rows = total_rows
                dataset.valid_rows = 0
                dataset.invalid_rows = total_rows
                dataset.status = DatasetStatus.FAILED.value
                db.commit()
                return cls._summary(
                    dataset,
                    total_rows=total_rows,
                    imported_rows=0,
                    rejected_rows=total_rows,
                    duplicate_rows=0,
                    errors=[
                        "Faltan columnas obligatorias: "
                        + ", ".join(missing_columns)
                    ],
                )

            dataframe.columns = normalized_columns
            team_cache = cls._load_team_cache(db, competition_id)
            seen_match_keys = set()
            imported_rows = 0
            rejected_rows = 0
            duplicate_rows = 0

            for _, row in dataframe.iterrows():
                match_date = cls._parse_match_date(row["match_date"])
                home_name = cls._normalize_team_name(row["home_team"])
                away_name = cls._normalize_team_name(row["away_team"])
                home_score = cls._parse_score(row["home_score"])
                away_score = cls._parse_score(row["away_score"])

                if (
                    match_date is None
                    or home_name is None
                    or away_name is None
                    or home_score is None
                    or away_score is None
                    or home_name.casefold() == away_name.casefold()
                ):
                    rejected_rows += 1
                    continue

                row_key = (
                    dataset.season_id,
                    match_date,
                    home_name.casefold(),
                    away_name.casefold(),
                )
                if row_key in seen_match_keys:
                    duplicate_rows += 1
                    continue

                home_team = team_cache.get(home_name.casefold())
                away_team = team_cache.get(away_name.casefold())

                if (
                    home_team is not None
                    and away_team is not None
                    and cls._match_exists(
                        db,
                        match_date,
                        home_team.id,
                        away_team.id,
                        dataset.season_id,
                    )
                ):
                    duplicate_rows += 1
                    seen_match_keys.add(row_key)
                    continue

                created_teams = []
                try:
                    with db.begin_nested():
                        home_team, home_created = cls._get_or_create_team(
                            db,
                            home_name,
                            competition_id,
                            team_cache,
                        )
                        away_team, away_created = cls._get_or_create_team(
                            db,
                            away_name,
                            competition_id,
                            team_cache,
                        )

                        db.add(
                            Match(
                                season_id=dataset.season_id,
                                home_team_id=home_team.id,
                                away_team_id=away_team.id,
                                match_date=match_date,
                                home_score=home_score,
                                away_score=away_score,
                                status="completed",
                                dataset_id=dataset.id,
                            )
                        )
                        db.flush()

                        if home_created:
                            created_teams.append(home_team)
                        if away_created:
                            created_teams.append(away_team)
                except IntegrityError:
                    rejected_rows += 1
                    continue

                for team in created_teams:
                    team_cache[team.name.strip().casefold()] = team

                seen_match_keys.add(row_key)
                imported_rows += 1

            dataset.total_rows = total_rows
            dataset.valid_rows = imported_rows
            dataset.invalid_rows = rejected_rows + duplicate_rows
            dataset.status = DatasetStatus.PROCESSED.value
            db.commit()

            return cls._summary(
                dataset,
                total_rows=total_rows,
                imported_rows=imported_rows,
                rejected_rows=rejected_rows,
                duplicate_rows=duplicate_rows,
            )
        except Exception:
            cls._mark_failed(db, dataset.id)
            raise

    @staticmethod
    def _get_competition_id(db: Session, dataset: Dataset) -> int | None:
        competition_id = dataset.competition_id

        if competition_id is not None and db.get(Competition, competition_id) is None:
            raise DatasetProcessingError("La competición del dataset no existe.")

        if dataset.season_id is not None:
            season = db.get(Season, dataset.season_id)
            if season is None:
                raise DatasetProcessingError("La temporada del dataset no existe.")
            if competition_id is not None and season.competition_id != competition_id:
                raise DatasetProcessingError(
                    "La temporada no pertenece a la competición del dataset."
                )
            competition_id = season.competition_id

        return competition_id

    @staticmethod
    def _load_team_cache(
        db: Session,
        competition_id: int | None,
    ) -> dict[str, Team]:
        query = db.query(Team)
        if competition_id is None:
            query = query.filter(Team.competition_id.is_(None))
        else:
            query = query.filter(
                or_(
                    Team.competition_id == competition_id,
                    Team.competition_id.is_(None),
                )
            )

        team_cache = {}
        for team in query.order_by(Team.id):
            key = team.name.strip().casefold()
            cached_team = team_cache.get(key)
            if cached_team is None or (
                competition_id is not None
                and team.competition_id == competition_id
                and cached_team.competition_id != competition_id
            ):
                team_cache[key] = team

        return team_cache

    @staticmethod
    def _get_or_create_team(
        db: Session,
        name: str,
        competition_id: int | None,
        team_cache: dict[str, Team],
    ) -> tuple[Team, bool]:
        key = name.casefold()
        team = team_cache.get(key)
        if team is not None:
            return team, False

        team = Team(name=name, competition_id=competition_id)
        db.add(team)
        db.flush()
        return team, True

    @staticmethod
    def _match_exists(
        db: Session,
        match_date: datetime,
        home_team_id: int,
        away_team_id: int,
        season_id: int | None,
    ) -> bool:
        query = db.query(Match.id).filter(
            Match.match_date == match_date,
            Match.home_team_id == home_team_id,
            Match.away_team_id == away_team_id,
        )
        if season_id is None:
            query = query.filter(Match.season_id.is_(None))
        else:
            query = query.filter(Match.season_id == season_id)
        return query.first() is not None

    @staticmethod
    def _normalize_team_name(value) -> str | None:
        if pd.isna(value):
            return None
        name = str(value).strip()
        if not name or len(name) > 150:
            return None
        return name

    @staticmethod
    def _parse_match_date(value) -> datetime | None:
        if not isinstance(value, (str, date, datetime, pd.Timestamp)):
            return None
        if isinstance(value, str) and not value.strip():
            return None

        try:
            parsed_date = pd.to_datetime(value, errors="coerce")
            if pd.isna(parsed_date):
                return None

            match_date = parsed_date.to_pydatetime()
        except (OverflowError, TypeError, ValueError):
            return None

        if match_date.tzinfo is None:
            return match_date.replace(tzinfo=timezone.utc)
        return match_date.astimezone(timezone.utc)

    @staticmethod
    def _parse_score(value) -> int | None:
        if pd.isna(value):
            return None

        try:
            score = Decimal(str(value).strip())
        except (InvalidOperation, ValueError):
            return None

        if (
            not score.is_finite()
            or score < 0
            or score > 2_147_483_647
            or score != score.to_integral_value()
        ):
            return None
        return int(score)

    @staticmethod
    def _summary(
        dataset: Dataset,
        total_rows: int,
        imported_rows: int,
        rejected_rows: int,
        duplicate_rows: int,
        errors: list[str] | None = None,
    ) -> dict:
        return {
            "dataset_id": dataset.id,
            "total_rows": total_rows,
            "imported_rows": imported_rows,
            "rejected_rows": rejected_rows,
            "duplicate_rows": duplicate_rows,
            "status": dataset.status,
            "errors": errors or [],
        }

    @staticmethod
    def _mark_failed(db: Session, dataset_id: int) -> None:
        db.rollback()
        dataset = db.get(Dataset, dataset_id)
        if dataset is not None:
            dataset.status = DatasetStatus.FAILED.value
            db.commit()
