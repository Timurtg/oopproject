from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

import config
from data import db_sessions
from routers import api, pages
from routers.common import templates

config.FILES_DIR.mkdir(exist_ok=True)
db_sessions.global_init(config.DB_FILE)

app = FastAPI(title="Дышим чисто",
              description="Качество воздуха в российских городах: "
                          "данные Open-Meteo, история и сравнение.")
static_dir = str(config.BASE_DIR / "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")
app.include_router(pages.router)
app.include_router(api.router)


@app.exception_handler(StarletteHTTPException)
async def handle_error(request: Request, exc):
    # для JSON API страница 404 не нужна
    if exc.status_code == 404 and not request.url.path.startswith("/api"):
        return templates.TemplateResponse(request=request, name="404.html",
                                          status_code=404)
    return await http_exception_handler(request, exc)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)
