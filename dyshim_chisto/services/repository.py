import sqlalchemy as sa

import config
# Session создаётся в global_init, поэтому обращаться к ней нужно через модуль
from data import db_sessions
from data.city import City
from data.measurement import Measurement

# города ближе этого расстояния (в градусах) считаются одним городом
NEAR = 0.05


class CityExistsError(Exception):
    """Такой город уже есть в списке."""


class TooManyCitiesError(Exception):
    """В списке уже максимум городов."""


def add_city(name, country, region, latitude, longitude):
    """Добавляет город и возвращает его id."""
    with db_sessions.Session.begin() as session:
        count = session.scalar(sa.select(sa.func.count(City.id)))
        if count >= config.MAX_CITIES:
            raise TooManyCitiesError()

        query = (sa.select(City)
                 .where(City.latitude > latitude - NEAR)
                 .where(City.latitude < latitude + NEAR)
                 .where(City.longitude > longitude - NEAR)
                 .where(City.longitude < longitude + NEAR))
        if session.scalars(query).first() is not None:
            raise CityExistsError()

        city = City(name=name, country=country, region=region,
                    latitude=latitude, longitude=longitude)
        session.add(city)
        session.flush()
        return city.id


def get_city(city_id):
    with db_sessions.Session() as session:
        city = session.get(City, city_id)
        if city is None:
            return None
        return city.to_dict()


def delete_city(city_id):
    with db_sessions.Session.begin() as session:
        city = session.get(City, city_id)
        if city is None:
            return False
        session.delete(city)
        return True


def set_threshold(city_id, value):
    with db_sessions.Session.begin() as session:
        city = session.get(City, city_id)
        if city is None:
            return False
        city.alert_pm25 = value
        return True


def find_last(session, city_id):
    query = (sa.select(Measurement)
             .where(Measurement.city_id == city_id)
             .order_by(Measurement.id.desc())
             .limit(1))
    return session.scalars(query).first()


def get_last_measurement(city_id):
    with db_sessions.Session() as session:
        last = find_last(session, city_id)
        if last is None:
            return None
        return last.to_dict()


def get_cities_with_last():
    """Все города и последний замер каждого (или None, если замеров нет)."""
    rows = []
    with db_sessions.Session() as session:
        cities = session.scalars(sa.select(City).order_by(City.name)).all()
        for city in cities:
            last = find_last(session, city.id)
            last_dict = None
            if last is not None:
                last_dict = last.to_dict()
            rows.append({"city": city.to_dict(), "last": last_dict})
    return rows


def save_measurement(city_id, air, weather):
    """Сохраняет замер. Если он уже есть в базе, возвращает False."""
    with db_sessions.Session.begin() as session:
        last = find_last(session, city_id)
        if last is not None and last.api_time == air["time"]:
            return False

        measurement = Measurement(
            city_id=city_id,
            api_time=air["time"],
            pm2_5=air["pm2_5"],
            pm10=air["pm10"],
            no2=air["no2"],
            o3=air["o3"],
            us_aqi=air["us_aqi"],
        )
        if weather is not None:
            measurement.temperature = weather["temperature"]
            measurement.wind = weather["wind"]
        session.add(measurement)
        return True


def get_history(city_id, limit=15):
    """Последние замеры города, от старых к новым."""
    with db_sessions.Session() as session:
        query = (sa.select(Measurement)
                 .where(Measurement.city_id == city_id)
                 .order_by(Measurement.id.desc())
                 .limit(limit))
        history = []
        for row in session.scalars(query).all():
            history.append(row.to_dict())
    history.reverse()
    return history
