import csv
import json

VALUES = [
    ("pm2_5", "PM2.5, мкг/м³"),
    ("pm10", "PM10, мкг/м³"),
    ("no2", "NO2, мкг/м³"),
    ("o3", "Озон, мкг/м³"),
    ("us_aqi", "Индекс AQI"),
    ("temperature", "Температура, °C"),
    ("wind", "Ветер, м/с"),
]


def get_titles():
    titles = ["Дата", "Время"]
    for key, title in VALUES:
        titles.append(title)
    return titles


def iter_rows(history):
    """Строки для CSV"""
    for item in history:
        api_time = item["api_time"]   # например, '2026-12-10T19:00'
        row = {
            "Дата": api_time[8:10] + "." + api_time[5:7] + "." + api_time[:4],
            "Время": api_time[11:16],
        }
        for key, title in VALUES:
            value = item[key]
            if value is None:
                value = ""
            elif isinstance(value, float):
                value = str(value).replace(".", ",")
            row[title] = value
        yield row


def save_csv(history, file_path):
    # utf-8-sig и разделитель ; нужны, чтобы Excel правильно открыл файл
    with open(file_path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=get_titles(), delimiter=";")
        writer.writeheader()
        writer.writerows(iter_rows(history))


def save_json(city, history, file_path):
    rows = []
    for item in history:
        row = {"api_time": item["api_time"]}
        for key, title in VALUES:
            row[key] = item[key]
        rows.append(row)
    data = {
        "city": city["name"],
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "measurements": rows,
    }
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
