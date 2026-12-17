from services import repository
from services.open_meteo import client, ApiError


def update_city(city):
    """Берёт свежие данные из API и сохраняет замер в базу.

    Возвращает словарь с ключами air, weather и error.
    """
    result = {"air": None, "weather": None, "error": None}

    try:
        result["air"] = client.get_air(city["latitude"], city["longitude"])
    except ApiError as error:
        result["error"] = str(error)
        return result

    #погода нужна только как пояснение, без неё можно обойтись
    try:
        result["weather"] = client.get_weather(city["latitude"],
                                               city["longitude"])
    except ApiError:
        pass

    repository.save_measurement(city["id"], result["air"], result["weather"])
    return result
