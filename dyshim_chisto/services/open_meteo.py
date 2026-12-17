import requests
from requests.exceptions import HTTPError, RequestException, Timeout

import config
from services.decorators import cached


class ApiError(Exception):
    """Не удалось получить данные от Open-Meteo"""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def get_item(values, index):
    if index < len(values):
        return values[index]
    return None


def round_value(value):
    if value is None:
        return None
    value = round(value, 1)
    if value == 0:
        value = 0.0   # чтобы не показывать "-0.0"
    return value


def round_aqi(value):
    if value is None:
        return None
    return round(value)


def parse_cities(data):
    """оставляет российские города"""
    cities = []
    for item in data.get("results", []):
        if "latitude" not in item or "longitude" not in item:
            continue
        if item.get("country_code", "RU") != "RU":
            continue
        cities.append({
            "name": item.get("name", ""),
            "country": item.get("country", ""),
            "region": item.get("admin1", ""),
            "latitude": item["latitude"],
            "longitude": item["longitude"],
        })
    return cities[:8]


def parse_air(data):
    """Текущие значения воздуха и почасовые данные (прошлые и будущие)."""
    if "current" not in data:
        raise ApiError("В ответе сервиса нет данных о качестве воздуха")
    current = data["current"]
    if current.get("time") is None:
        raise ApiError("В ответе сервиса нет времени замера")

    air = {
        "time": current["time"],
        "us_aqi": round_aqi(current.get("us_aqi")),
        "pm2_5": round_value(current.get("pm2_5")),
        "pm10": round_value(current.get("pm10")),
        "no2": round_value(current.get("nitrogen_dioxide")),
        "o3": round_value(current.get("ozone")),
        "hourly": [],
    }

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    pm_values = hourly.get("pm2_5", [])
    aqi_values = hourly.get("us_aqi", [])
    for i in range(len(times)):
        air["hourly"].append({
            "time": times[i],
            "pm2_5": round_value(get_item(pm_values, i)),
            "us_aqi": round_aqi(get_item(aqi_values, i)),
        })
    return air


def parse_weather(data):
    if "current" not in data:
        raise ApiError("В ответе сервиса нет данных о погоде")
    current = data["current"]
    return {
        "temperature": round_value(current.get("temperature_2m")),
        "wind": round_value(current.get("wind_speed_10m")),
    }


class OpenMeteoClient:
    """Запросы к трём сервисам Open-Meteo."""

    def __init__(self):
        self.timeout = config.REQUEST_TIMEOUT

    def get_json(self, url, params):
        try:
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except HTTPError as error:
            code = error.response.status_code
            if code == 429:
                raise ApiError("Слишком много запросов к сервису, "
                               "попробуйте позже", code)
            raise ApiError(f"Сервис вернул ошибку {code}", code)
        except Timeout:
            raise ApiError("Сервис не ответил вовремя")
        except RequestException:
            raise ApiError("Нет связи с сервисом")

    @cached
    def search_cities(self, name):
        # запрашивается больше результатов, чем нужно: часть будет не из России
        params = {"name": name, "count": 30, "language": "ru",
                  "format": "json"}
        data = self.get_json(config.GEOCODING_URL, params)
        return parse_cities(data)

    @cached
    def get_air(self, latitude, longitude):
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "us_aqi,pm10,pm2_5,nitrogen_dioxide,ozone",
            "hourly": "pm2_5,us_aqi",
            "past_days": config.AIR_PAST_DAYS,
            "timezone": "auto",
        }
        try:
            data = self.get_json(config.AIR_URL, params)
        except ApiError as error:
            if error.status != 400:
                raise
            # если сервис не принял past_days, график будет без прошлого
            del params["past_days"]
            data = self.get_json(config.AIR_URL, params)
        return parse_air(data)

    @cached
    def get_weather(self, latitude, longitude):
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,wind_speed_10m",
            "wind_speed_unit": "ms",
            "timezone": "auto",
        }
        data = self.get_json(config.WEATHER_URL, params)
        return parse_weather(data)


client = OpenMeteoClient()
