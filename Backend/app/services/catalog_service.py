from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.competition import Competition
from app.models.dataset import Dataset
from app.models.match import Match
from app.models.player import Player
from app.models.season import Season
from app.models.team import Team
from app.models.team_statistics import TeamStatistics
from app.schemas.competition import CompetitionCreate, CompetitionUpdate
from app.schemas.season import SeasonCreate, SeasonUpdate
from app.schemas.team import TeamCreate, TeamUpdate


class CatalogNotFoundError(Exception):
    pass


class CatalogConflictError(Exception):
    pass


class CatalogService:
    @staticmethod
    def list_competitions(
        db: Session,
        limit: int,
        offset: int,
    ) -> list[Competition]:
        return (
            db.query(Competition)
            .order_by(Competition.id)
            .offset(offset)
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_competition(db: Session, competition_id: int) -> Competition:
        competition = db.get(Competition, competition_id)
        if competition is None:
            raise CatalogNotFoundError("La competición no existe.")
        return competition

    @staticmethod
    def create_competition(
        db: Session,
        data: CompetitionCreate,
    ) -> Competition:
        competition = Competition(**data.model_dump())
        db.add(competition)
        CatalogService._commit(
            db,
            "No se pudo guardar la competición por un conflicto de integridad.",
        )
        db.refresh(competition)
        return competition

    @staticmethod
    def update_competition(
        db: Session,
        competition_id: int,
        data: CompetitionUpdate,
    ) -> Competition:
        competition = CatalogService.get_competition(db, competition_id)
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            return competition

        for field, value in changes.items():
            setattr(competition, field, value)

        CatalogService._commit(
            db,
            "No se pudo actualizar la competición por un conflicto de integridad.",
        )
        db.refresh(competition)
        return competition

    @staticmethod
    def delete_competition(db: Session, competition_id: int) -> None:
        competition = CatalogService.get_competition(db, competition_id)
        has_seasons = (
            db.query(Season.id)
            .filter(Season.competition_id == competition_id)
            .first()
            is not None
        )
        has_teams = (
            db.query(Team.id)
            .filter(Team.competition_id == competition_id)
            .first()
            is not None
        )
        has_datasets = (
            db.query(Dataset.id)
            .filter(Dataset.competition_id == competition_id)
            .first()
            is not None
        )
        if has_seasons or has_teams or has_datasets:
            raise CatalogConflictError(
                "No se puede eliminar la competición mientras tenga "
                "temporadas, equipos o datasets asociados."
            )

        db.delete(competition)
        CatalogService._commit(
            db,
            "No se puede eliminar la competición porque tiene registros asociados.",
        )

    @staticmethod
    def list_seasons(
        db: Session,
        limit: int,
        offset: int,
        competition_id: int | None,
    ) -> list[Season]:
        query = db.query(Season)
        if competition_id is not None:
            CatalogService.get_competition(db, competition_id)
            query = query.filter(Season.competition_id == competition_id)
        return (
            query.order_by(Season.id)
            .offset(offset)
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_season(db: Session, season_id: int) -> Season:
        season = db.get(Season, season_id)
        if season is None:
            raise CatalogNotFoundError("La temporada no existe.")
        return season

    @staticmethod
    def create_season(db: Session, data: SeasonCreate) -> Season:
        CatalogService.get_competition(db, data.competition_id)
        if CatalogService._season_name_exists(
            db,
            data.competition_id,
            data.name,
        ):
            raise CatalogConflictError(
                "Ya existe una temporada con ese nombre en la competición."
            )

        season = Season(**data.model_dump())
        db.add(season)
        CatalogService._commit(
            db,
            "Ya existe una temporada con ese nombre en la competición.",
        )
        db.refresh(season)
        return season

    @staticmethod
    def update_season(
        db: Session,
        season_id: int,
        data: SeasonUpdate,
    ) -> Season:
        season = CatalogService.get_season(db, season_id)
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            return season

        competition_id = changes.get("competition_id", season.competition_id)
        name = changes.get("name", season.name)
        CatalogService.get_competition(db, competition_id)
        if CatalogService._season_name_exists(
            db,
            competition_id,
            name,
            exclude_id=season_id,
        ):
            raise CatalogConflictError(
                "Ya existe una temporada con ese nombre en la competición."
            )

        for field, value in changes.items():
            setattr(season, field, value)

        CatalogService._commit(
            db,
            "Ya existe una temporada con ese nombre en la competición.",
        )
        db.refresh(season)
        return season

    @staticmethod
    def delete_season(db: Session, season_id: int) -> None:
        season = CatalogService.get_season(db, season_id)
        has_matches = (
            db.query(Match.id)
            .filter(Match.season_id == season_id)
            .first()
            is not None
        )
        has_datasets = (
            db.query(Dataset.id)
            .filter(Dataset.season_id == season_id)
            .first()
            is not None
        )
        if has_matches or has_datasets:
            raise CatalogConflictError(
                "No se puede eliminar la temporada mientras tenga partidos "
                "o datasets asociados."
            )

        db.delete(season)
        CatalogService._commit(
            db,
            "No se puede eliminar la temporada porque tiene registros asociados.",
        )

    @staticmethod
    def list_teams(
        db: Session,
        limit: int,
        offset: int,
        competition_id: int | None,
    ) -> list[Team]:
        query = db.query(Team)
        if competition_id is not None:
            CatalogService.get_competition(db, competition_id)
            query = query.filter(Team.competition_id == competition_id)
        return (
            query.order_by(Team.id)
            .offset(offset)
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_team(db: Session, team_id: int) -> Team:
        team = db.get(Team, team_id)
        if team is None:
            raise CatalogNotFoundError("El equipo no existe.")
        return team

    @staticmethod
    def create_team(db: Session, data: TeamCreate) -> Team:
        if data.competition_id is not None:
            CatalogService.get_competition(db, data.competition_id)

        if CatalogService._team_name_exists(
            db,
            data.name,
            data.competition_id,
        ):
            raise CatalogConflictError(
                "Ya existe un equipo con ese nombre en la competición indicada."
            )

        team = Team(**data.model_dump())
        db.add(team)
        CatalogService._commit(
            db,
            "No se pudo guardar el equipo por un conflicto de integridad.",
        )
        db.refresh(team)
        return team

    @staticmethod
    def update_team(
        db: Session,
        team_id: int,
        data: TeamUpdate,
    ) -> Team:
        team = CatalogService.get_team(db, team_id)
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            return team

        competition_id = changes.get("competition_id", team.competition_id)
        name = changes.get("name", team.name)
        if competition_id is not None:
            CatalogService.get_competition(db, competition_id)
        if CatalogService._team_name_exists(
            db,
            name,
            competition_id,
            exclude_id=team_id,
        ):
            raise CatalogConflictError(
                "Ya existe un equipo con ese nombre en la competición indicada."
            )

        for field, value in changes.items():
            setattr(team, field, value)

        CatalogService._commit(
            db,
            "No se pudo actualizar el equipo por un conflicto de integridad.",
        )
        db.refresh(team)
        return team

    @staticmethod
    def delete_team(db: Session, team_id: int) -> None:
        team = CatalogService.get_team(db, team_id)
        has_matches = (
            db.query(Match.id)
            .filter(
                or_(
                    Match.home_team_id == team_id,
                    Match.away_team_id == team_id,
                )
            )
            .first()
            is not None
        )
        has_players = (
            db.query(Player.id)
            .filter(Player.team_id == team_id)
            .first()
            is not None
        )
        has_statistics = (
            db.query(TeamStatistics.id)
            .filter(TeamStatistics.team_id == team_id)
            .first()
            is not None
        )
        if has_matches or has_players or has_statistics:
            raise CatalogConflictError(
                "No se puede eliminar el equipo mientras tenga partidos, "
                "jugadores o estadísticas asociados."
            )

        db.delete(team)
        CatalogService._commit(
            db,
            "No se puede eliminar el equipo porque tiene registros asociados.",
        )

    @staticmethod
    def _season_name_exists(
        db: Session,
        competition_id: int,
        name: str,
        exclude_id: int | None = None,
    ) -> bool:
        query = db.query(Season.id).filter(
            Season.competition_id == competition_id,
            Season.name == name,
        )
        if exclude_id is not None:
            query = query.filter(Season.id != exclude_id)
        return query.first() is not None

    @staticmethod
    def _team_name_exists(
        db: Session,
        name: str,
        competition_id: int | None,
        exclude_id: int | None = None,
    ) -> bool:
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

        normalized_name = name.strip().casefold()
        return any(
            team.id != exclude_id
            and team.name.strip().casefold() == normalized_name
            for team in query.all()
        )

    @staticmethod
    def _commit(db: Session, conflict_message: str) -> None:
        try:
            db.commit()
        except IntegrityError as error:
            db.rollback()
            raise CatalogConflictError(conflict_message) from error
