from fastapi import APIRouter, HTTPException, Path, Query

from services import air_quality, repository

router = APIRouter(prefix="/api", tags=["JSON API"])


@router.get("/ping")
def ping():
    return {"status": "ok"}


@router.get("/cities")
def cities_list():
    result = []
    for row in repository.get_cities_with_last():
        card = air_quality.make_card(row["city"], row["last"])
        result.append({
            "id": card["id"],
            "name": card["name"],
            "pm2_5": card["pm2_5"],
            "us_aqi": card["us_aqi"],
            "category": card["title"],
            "updated": card["api_time"],
        })
    return result


@router.get("/cities/{city_id}/measurements")
def measurements(city_id: int = Path(ge=1),
                 limit: int = Query(default=20, ge=1, le=200)):
    if repository.get_city(city_id) is None:
        raise HTTPException(status_code=404, detail="Город не найден")
    return repository.get_history(city_id, limit)
