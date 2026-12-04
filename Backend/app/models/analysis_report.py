
from sqlalchemy import (
    Column, Integer, String, DateTime,
    ForeignKey, JSON, Text, func
)

from app.database.connection import Base

class AnalysisReport(Base):
    __tablename__ = "analysis_reports"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    dataset_id = Column(
        Integer,
        ForeignKey("datasets.id"),
        nullable=True
    )

    title = Column(String(200), nullable=False)
    analysis_type = Column(String(100), nullable=False)

    description = Column(Text, nullable=True)

    filters = Column(JSON, nullable=True)
    results = Column(JSON, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )