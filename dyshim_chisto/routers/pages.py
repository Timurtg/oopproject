from datetime import datetime

from fastapi import APIRouter, Request, Form, Path, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse

import config
from routers.common import templates, get_message
from services import air_quality, charts, exporter, repository, updater
from services.open_meteo import client, ApiError

router = APIRouter(tags=["Страницы сайта"])


def get_cards():
    cards = []
    for row in repository.get_cities_with_last():
        cards.append(air_quality.make_card(row["city"], row["last"]))
    return cards


@router.get("/", response_class=HTMLResponse)
def index(request: Request, msg: str = ""):
    cards = get_cards()
    alerts = []
    for card in cards:
        if card["over_alert"]:
            alerts.append(card)
    context = {
        "cards": cards,
        "alerts": alerts,
        "message": get_message(msg),
        "max_cities": config.MAX_CITIES,
    }
    return templates.TemplateResponse(request=request, name="index.html",
                                      context=context)


@router.get("/search", response_class=HTMLResponse)
def search(request: Request, q: str = ""):
    q = q.strip()[:100]
    results = []
    error = None
    if len(q) == 1:
        error = "Введите хотя бы два символа."
    elif len(q) > 1:
        try:
            results = client.search_cities(q)
        except ApiError as e:
            error = str(e)
    context = {
        "q": q,
        "results": results,
        "error": error,
        "message": None,
    }
    return templates.TemplateResponse(request=request, name="search.html",
                                      context=context)


@router.post("/cities/add")
def add_city(name: str = Form(min_length=1, max_length=100),
             country: str = Form("", max_length=100),
             region: str = Form("", max_length=100),
             latitude: float = Form(ge=-90, le=90),
             longitude: float = Form(ge=-180, le=180)):
    try:
        city_id = repository.add_city(name, country, region,
                                      latitude, longitude)
    except repository.CityExistsError:
        return RedirectResponse("/?msg=exists", status_code=303)
    except repository.TooManyCitiesError:
        return RedirectResponse("/?msg=limit", status_code=303)
    return RedirectResponse(f"/city/{city_id}?msg=added", status_code=303)


@router.post("/cities/add-defaults")
def add_default_cities():
    for name, region, latitude, longitude in config.DEFAULT_CITIES:
        try:
            repository.add_city(name, "Россия", region, latitude, longitude)
        except repository.CityExistsError:
            pass
        except repository.TooManyCitiesError:
            return RedirectResponse("/?msg=limit", status_code=303)
    return RedirectResponse("/?msg=defaults", status_code=303)


@router.post("/refresh")
def refresh_all():
    for row in repository.get_cities_with_last():
        result = updater.update_city(row["city"])
        if result["error"] is not None:
            #сервис не отвечает(остальные города можно не опрашивать)
            return RedirectResponse("/?msg=refresh_error", status_code=303)
    return RedirectResponse("/?msg=refreshed", status_code=303)


@router.get("/city/{city_id}", response_class=HTMLResponse)
def city_page(request: Request, city_id: int = Path(ge=1), msg: str = ""):
    city = repository.get_city(city_id)
    if city is None:
        raise HTTPException(status_code=404, detail="Город не найден")

    #свежие данные запрашиваются при каждом открытии страницы города
    result = updater.update_city(city)
    last = repository.get_last_measurement(city_id)
    card = air_quality.make_card(city, last)

    forecast = []
    best_hours = []
    chart = None
    if result["air"] is not None:
        air = result["air"]
        forecast = air_quality.get_forecast(air["hourly"], air["time"])
        recent = air_quality.get_recent(air["hourly"], air["time"])
        best_hours = air_quality.find_best_hours(forecast)
        chart_file = f"timeline_{city_id}.png"
        if charts.draw_timeline(recent, forecast,
                                config.FILES_DIR / chart_file):
            chart = chart_file

    best_times = []
    for row in best_hours:
        best_times.append(row["time"])

    history = air_quality.prepare_history(repository.get_history(city_id, 15))
    context = {
        "city": city,
        "card": card,
        "error": result["error"],
        "forecast": forecast,
        "best_hours": best_hours,
        "best_times": best_times,
        "chart": chart,
        "history": list(reversed(history)),   #сверху самые новые
        "who_day": config.WHO_PM25_DAY,
        "walk_from": config.WALK_FROM_HOUR,
        "walk_to": config.WALK_TO_HOUR,
        "stamp": int(datetime.now().timestamp()),
        "message": get_message(msg),
    }
    return templates.TemplateResponse(request=request, name="city.html",
                                      context=context)


@router.post("/city/{city_id}/threshold")
def change_threshold(city_id: int = Path(ge=1),
                     threshold: float = Form(gt=0, le=500)):
    if not repository.set_threshold(city_id, threshold):
        raise HTTPException(status_code=404, detail="Город не найден")
    return RedirectResponse(f"/city/{city_id}?msg=threshold", status_code=303)


@router.post("/city/{city_id}/delete")
def delete_city(city_id: int = Path(ge=1)):
    if not repository.delete_city(city_id):
        raise HTTPException(status_code=404, detail="Город не найден")
    return RedirectResponse("/?msg=deleted", status_code=303)


@router.get("/city/{city_id}/export/{kind}")
def export_history(kind: str, city_id: int = Path(ge=1)):
    city = repository.get_city(city_id)
    if city is None or kind not in ("csv", "json"):
        raise HTTPException(status_code=404, detail="Нечего скачивать")

    history = repository.get_history(city_id, 1000)
    file_name = f"city_{city_id}.{kind}"
    file_path = config.FILES_DIR / file_name
    if kind == "csv":
        exporter.save_csv(history, file_path)
        return FileResponse(file_path, filename=file_name,
                            media_type="text/csv")
    exporter.save_json(city, history, file_path)
    return FileResponse(file_path, filename=file_name,
                        media_type="application/json")


@router.get("/compare", response_class=HTMLResponse)
def compare(request: Request):
    with_data = []
    without_data = []
    for card in get_cards():
        if card["pm2_5"] is None:
            without_data.append(card)
        else:
            with_data.append(card)
    with_data.sort(key=lambda card: card["pm2_5"], reverse=True)

    chart = None
    if charts.draw_compare(with_data, config.FILES_DIR / "compare.png"):
        chart = "compare.png"
    context = {
        "cards": with_data,
        "without_data": without_data,
        "chart": chart,
        "stamp": int(datetime.now().timestamp()),
        "message": None,
    }
    return templates.TemplateResponse(request=request, name="compare.html",
                                      context=context)


@router.get("/about", response_class=HTMLResponse)
def about(request: Request):
    context = {
        "who_day": config.WHO_PM25_DAY,
        "who_year": config.WHO_PM25_YEAR,
        "walk_from": config.WALK_FROM_HOUR,
        "walk_to": config.WALK_TO_HOUR,
        "message": None,
    }
    return templates.TemplateResponse(request=request, name="about.html",
                                      context=context)
