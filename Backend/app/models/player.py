
from sqlalchemy import Column, Integer, String, Date, Boolean, ForeignKey

from app.database.connection import Base


class Player(Base):
    __tablename__ = "players"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(150), nullable=False, index=True)
    date_of_birth = Column(Date, nullable=True)
    nationality = Column(String(100), nullable=True)
    position = Column(String(50), nullable=True)

    team_id = Column(
        Integer,
        ForeignKey("teams.id"),
        nullable=True
    )

    is_active = Column(Boolean, default=True, nullable=False)
