
from sqlalchemy import Column, Integer, String, Text, Boolean

from app.database.connection import Base


class Competition(Base):
    __tablename__ = "competitions"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(150), nullable=False)
    country = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)

    is_active = Column(Boolean, default=True, nullable=False)
