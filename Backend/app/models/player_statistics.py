
from sqlalchemy import (
    Column, Integer, Float, ForeignKey,
    UniqueConstraint, JSON
)

from app.database.connection import Base


class PlayerStatistics(Base):
    __tablename__ = "player_statistics"

    id = Column(Integer, primary_key=True, index=True)

    player_id = Column(
        Integer,
        ForeignKey("players.id"),
        nullable=False
    )

    match_id = Column(
        Integer,
        ForeignKey("matches.id"),
        nullable=False
    )

    minutes_played = Column(Integer, default=0, nullable=False)
    goals = Column(Integer, default=0, nullable=False)
    assists = Column(Integer, default=0, nullable=False)
    shots = Column(Integer, default=0, nullable=False)
    shots_on_target = Column(Integer, default=0, nullable=False)
    passes = Column(Integer, default=0, nullable=False)
    tackles = Column(Integer, default=0, nullable=False)

    extra_stats = Column(JSON, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "player_id",
            "match_id",
            name="uq_player_match_stats"
        ),
    )
