
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    CheckConstraint
)

from app.database.connection import Base


class Match(Base):
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, index=True)

    season_id = Column(
        Integer,
        ForeignKey("seasons.id"),
        nullable=True
    )

    home_team_id = Column(
        Integer,
        ForeignKey("teams.id"),
        nullable=False
    )

    away_team_id = Column(
        Integer,
        ForeignKey("teams.id"),
        nullable=False
    )

    match_date = Column(DateTime(timezone=True), nullable=True)

    home_score = Column(Integer, nullable=True)
    away_score = Column(Integer, nullable=True)

    status = Column(
        String(30),
        default="completed",
        nullable=False
    )

    dataset_id = Column(
        Integer,
        ForeignKey("datasets.id"),
        nullable=True
    )

    __table_args__ = (
        CheckConstraint(
            "home_team_id != away_team_id",
            name="check_different_teams"
        ),
        CheckConstraint(
            "home_score IS NULL OR home_score >= 0",
            name="check_home_score"
        ),
        CheckConstraint(
            "away_score IS NULL OR away_score >= 0",
            name="check_away_score"
        ),
    )
