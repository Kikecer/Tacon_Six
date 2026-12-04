
from sqlalchemy import (
    Column, Integer, Float, ForeignKey,
    UniqueConstraint, JSON
)

from app.database.connection import Base


class TeamStatistics(Base):
    __tablename__ = "team_statistics"

    id = Column(Integer, primary_key=True, index=True)

    team_id = Column(
        Integer,
        ForeignKey("teams.id"),
        nullable=False
    )

    match_id = Column(
        Integer,
        ForeignKey("matches.id"),
        nullable=False
    )

    possession = Column(Float, nullable=True)
    shots = Column(Integer, default=0, nullable=False)
    shots_on_target = Column(Integer, default=0, nullable=False)
    corners = Column(Integer, default=0, nullable=False)
    fouls = Column(Integer, default=0, nullable=False)
    yellow_cards = Column(Integer, default=0, nullable=False)
    red_cards = Column(Integer, default=0, nullable=False)

    extra_stats = Column(JSON, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "team_id",
            "match_id",
            name="uq_team_match_stats"
        ),
    )
