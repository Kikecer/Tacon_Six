
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey

from app.database.connection import Base


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(150), nullable=False, index=True)
    country = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)

    competition_id = Column(
        Integer,
        ForeignKey("competitions.id"),
        nullable=True
    )

    is_active = Column(Boolean, default=True, nullable=False)
