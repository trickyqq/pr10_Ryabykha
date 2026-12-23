"""Сборка FastAPI-приложения: роутеры JWT + фронтенд."""

from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from routers import auth, users

app = FastAPI(
    title="FastAPI + JWT",
    description="Авторизация на JWT: register, login, refresh, logout и защищённые эндпоинты",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.include_router(auth.router)
app.include_router(users.router)

STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR, html=True), name="static")


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/static/index.html")


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
