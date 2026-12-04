
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Date, UniqueConstraint

from app.database.connection import Base


class Season(Base):
    __tablename__ = "seasons"

    id = Column(Integer, primary_key=True, index=True)

    competition_id = Column(
        Integer,
        ForeignKey("competitions.id"),
        nullable=False
    )

    name = Column(String(50), nullable=False)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)

    is_current = Column(Boolean, default=False, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "competition_id",
            "name",
            name="uq_competition_season"
        ),
    )
