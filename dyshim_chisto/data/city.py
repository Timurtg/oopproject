from datetime import datetime

from sqlalchemy import (Column, Integer, String, Float, DateTime,
                        UniqueConstraint)
from sqlalchemy.orm import relationship

import config
from .db_sessions import Base


class City(Base):
    __tablename__ = "cities"
    __table_args__ = (UniqueConstraint("latitude", "longitude"),)

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    country = Column(String)
    region = Column(String)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    alert_pm25 = Column(Float, default=config.DEFAULT_ALERT_PM25)
    created_at = Column(DateTime, default=datetime.now)

    measurements = relationship("Measurement", back_populates="city",
                                cascade="all, delete-orphan")

    def __str__(self):
        return f"{self.name} ({self.latitude}, {self.longitude})"

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "country": self.country or "",
            "region": self.region or "",
            "latitude": self.latitude,
            "longitude": self.longitude,
            "alert_pm25": self.alert_pm25,
        }
