import config


def get_category(aqi):
    """По индексу US AQI возвращает название, цвет Bootstrap и совет."""
    if aqi is None:
        return {"title": "Нет данных", "color": "secondary",
                "advice": "Данных пока нет. Нажмите «Обновить данные»."}
    if aqi <= 50:
        return {"title": "Хорошо", "color": "success",
                "advice": "Воздух чистый. Можно гулять и заниматься спортом "
                          "на улице."}
    elif aqi <= 100:
        return {"title": "Умеренно", "color": "warning",
                "advice": "Воздух приемлемый. Очень чувствительным людям "
                          "лучше не перегружаться на улице."}
    elif aqi <= 150:
        return {"title": "Вредно для чувствительных групп", "color": "orange",
                "advice": "Людям с болезнями сердца и лёгких, детям и "
                          "пожилым лучше сократить время на улице."}
    elif aqi <= 200:
        return {"title": "Вредно", "color": "danger",
                "advice": "Всем лучше сократить активность на улице, "
                          "чувствительным людям - остаться дома."}
    elif aqi <= 300:
        return {"title": "Очень вредно", "color": "purple",
                "advice": "Лучше не выходить без необходимости и не "
                          "заниматься спортом на улице."}
    return {"title": "Опасно", "color": "dark",
            "advice": "Оставайтесь дома и избегайте любых нагрузок на улице."}


def format_number(value):
    return str(value).replace(".", ",")


def format_value(value, unit=""):
    if value is None:
        return "—"
    return f"{format_number(value)} {unit}".strip()


def format_threshold(value):
    """Порог без лишнего ".0": 15.0 -> 15"""
    if value == int(value):
        return str(int(value))
    return format_number(value)


def check_pm25(pm25):
    """Сравнивает PM2.5 с суточной рекомендацией ВОЗ."""
    if pm25 is None:
        return "нет данных"
    if pm25 <= config.WHO_PM25_DAY:
        return "не выше суточной рекомендации ВОЗ"
    ratio = format_number(f"{pm25 / config.WHO_PM25_DAY:.1f}")
    return f"выше суточной рекомендации ВОЗ в {ratio} раза"


def short_time(api_time):
    """'2026-12-10T19:00' -> '10.12 19:00'"""
    if api_time is None:
        return "нет данных"
    return api_time[8:10] + "." + api_time[5:7] + " " + api_time[11:16]


def make_card(city, last):
    """Город и его последний замер в одном словаре для шаблона."""
    card = dict(city)

    values = {"api_time": None, "pm2_5": None, "pm10": None, "no2": None,
              "o3": None, "us_aqi": None, "temperature": None, "wind": None}
    if last is not None:
        for name in values:
            values[name] = last[name]
    card.update(values)

    category = get_category(card["us_aqi"])
    card["has_data"] = last is not None
    card["title"] = category["title"]
    card["color"] = category["color"]
    card["advice"] = category["advice"]
    card["over_alert"] = False
    if card["pm2_5"] is not None:
        card["over_alert"] = card["pm2_5"] > card["alert_pm25"]
    card["alert_text"] = format_threshold(card["alert_pm25"])
    card["who_text"] = check_pm25(card["pm2_5"])
    card["updated"] = short_time(card["api_time"])

    card["aqi_text"] = format_value(card["us_aqi"])
    card["pm25_plain"] = format_value(card["pm2_5"])
    card["pm25_text"] = format_value(card["pm2_5"], "мкг/м³")
    card["metrics"] = [
        ("PM2.5", card["pm25_text"]),
        ("PM10", format_value(card["pm10"], "мкг/м³")),
        ("NO₂", format_value(card["no2"], "мкг/м³")),
        ("Озон", format_value(card["o3"], "мкг/м³")),
        ("Температура", format_value(card["temperature"], "°C")),
        ("Ветер", format_value(card["wind"], "м/с")),
    ]
    return card


def make_hour_row(item):
    category = get_category(item["us_aqi"])
    return {
        "time": item["time"],
        "hour": item["time"][11:16],
        "label": short_time(item["time"]),
        "pm2_5": item["pm2_5"],
        "pm25_text": format_value(item["pm2_5"]),
        "aqi_text": format_value(item["us_aqi"]),
        "color": category["color"],
    }


def get_forecast(hourly, now_time, hours=24):
    """Ближайшие 24 часа, начиная с текущего."""
    rows = []
    for item in hourly:
        # сравнение по дате и часу: '2026-12-10T19'
        if now_time is not None and item["time"][:13] < now_time[:13]:
            continue
        rows.append(make_hour_row(item))
        if len(rows) == hours:
            break
    return rows


def get_recent(hourly, now_time, hours=48):
    """Последние 48 часов до текущего (сам текущий час не входит)."""
    rows = []
    if now_time is None:
        return rows
    for item in hourly:
        if item["time"][:13] < now_time[:13]:
            rows.append(make_hour_row(item))
    return rows[-hours:]


def find_best_hours(rows, count=3):
    """Часы с самым низким PM2.5. Ночные часы пропускаются: ночью не гуляют."""
    day_rows = []
    for row in rows:
        hour = int(row["hour"][:2])
        is_day = config.WALK_FROM_HOUR <= hour < config.WALK_TO_HOUR
        if is_day and row["pm2_5"] is not None:
            day_rows.append(row)
    day_rows.sort(key=lambda row: row["pm2_5"])
    best = day_rows[:count]
    best.sort(key=lambda row: row["time"])
    return best


def prepare_history(history):
    """Тексты для таблицы сохранённых замеров."""
    rows = []
    for item in history:
        row = dict(item)
        row["short_time"] = short_time(item["api_time"])
        row["pm25_text"] = format_value(item["pm2_5"])
        row["aqi_text"] = format_value(item["us_aqi"])
        row["temp_text"] = format_value(item["temperature"])
        row["wind_text"] = format_value(item["wind"])
        row["color"] = get_category(item["us_aqi"])["color"]
        rows.append(row)
    return rows
