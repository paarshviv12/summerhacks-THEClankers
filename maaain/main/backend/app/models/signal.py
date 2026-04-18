from datetime import datetime
from sqlalchemy import CheckConstraint, Column, DateTime, Enum as SAEnum, Float, Integer, String

from app.core.database import Base


class Signal(Base):
    __tablename__ = "signals"

    __table_args__ = (
        CheckConstraint(
            "(value_numeric IS NOT NULL AND value_text IS NULL) OR (value_numeric IS NULL AND value_text IS NOT NULL)",
            name="ck_signal_value_exclusive",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True, nullable=False)
    type = Column(SAEnum("sleep", "lab", "activity", "mood", name="signal_type", native_enum=False), index=True, nullable=False)
    value_numeric = Column(Float, nullable=True)
    value_text = Column(String, nullable=True)
    unit = Column(String, nullable=False)
    source = Column(String, nullable=False)
    confidence = Column(Float, nullable=False)
