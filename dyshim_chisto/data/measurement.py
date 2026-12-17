from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from .db_sessions import Base


class Measurement(Base):
    __tablename__ = "measurements"

    id = Column(Integer, primary_key=True)
    city_id = Column(Integer, ForeignKey("cities.id"), nullable=False,
                     index=True)
    saved_at = Column(DateTime, default=datetime.now)
    api_time = Column(String, nullable=False)   # время замера из API
    pm2_5 = Column(Float)
    pm10 = Column(Float)
    no2 = Column(Float)
    o3 = Column(Float)
    us_aqi = Column(Integer)
    temperature = Column(Float)
    wind = Column(Float)

    city = relationship("City", back_populates="measurements")

    def __str__(self):
        return f"Замер {self.api_time}: PM2.5 = {self.pm2_5}"

    def to_dict(self):
        return {
            "id": self.id,
            "city_id": self.city_id,
            "api_time": self.api_time,
            "pm2_5": self.pm2_5,
            "pm10": self.pm10,
            "no2": self.no2,
            "o3": self.o3,
            "us_aqi": self.us_aqi,
            "temperature": self.temperature,
            "wind": self.wind,
        }
