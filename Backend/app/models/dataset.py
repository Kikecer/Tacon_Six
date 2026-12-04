
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Text,
    func
)

from app.database.connection import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_format = Column(String(20), nullable=False)

    dataset_type = Column(String(50), nullable=False)

    competition_id = Column(
        Integer,
        ForeignKey("competitions.id"),
        nullable=True
    )

    season_id = Column(
        Integer,
        ForeignKey("seasons.id"),
        nullable=True
    )

    status = Column(
        String(30),
        default="uploaded",
        nullable=False
    )

    total_rows = Column(Integer, default=0, nullable=False)
    valid_rows = Column(Integer, default=0, nullable=False)
    invalid_rows = Column(Integer, default=0, nullable=False)

    description = Column(Text, nullable=True)

    uploaded_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
