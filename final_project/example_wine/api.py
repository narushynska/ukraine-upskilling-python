# Крок 2: API над базою wine.db.
# Спершу:        python prepare.py
# Запуск:        fastapi dev api.py
# Документація:  http://127.0.0.1:8000/docs

import logging
import os
import sqlite3

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# ---------- Логи у файл app.log ----------
file_handler = logging.FileHandler("app.log", encoding="utf-8")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    handlers=[file_handler],
    force=True,
)
logging.getLogger("uvicorn.access").addHandler(file_handler)   # кожен запит з кодом відповіді
logging.getLogger("watchfiles").setLevel(logging.WARNING)
log = logging.getLogger("api")

# ---------- База ----------
if not os.path.exists("wine.db"):
    log.error("Немає бази wine.db")
    raise RuntimeError("Немає бази wine.db. Спершу запустіть: python prepare.py")


def run_query(sql, params=()):
    """Виконати SELECT і повернути список словників."""
    db = sqlite3.connect("wine.db")
    db.row_factory = sqlite3.Row          # щоб рядок можна було перетворити на словник
    rows = db.execute(sql, params).fetchall()
    db.close()
    return [dict(row) for row in rows]


# ---------- Модель: що надсилає користувач ----------
class WineIn(BaseModel):
    alcohol: float = Field(ge=5, le=20)              # від 5 до 20 %
    volatile_acidity: float = Field(ge=0, le=2)
    sulphates: float = Field(ge=0, le=2.5)
    quality: int = Field(ge=0, le=10)                # оцінка від 0 до 10


app = FastAPI(title="Червоне вино")


# ---------- Записи ----------
@app.get("/api/wines")
def list_wines(level: str = "усі", min_alcohol: float = 0):
    # у таблиці немає колонки id, але SQLite має прихований номер рядка rowid
    if level == "усі":
        wines = run_query(
            "SELECT rowid AS id, * FROM wines WHERE alcohol >= ?",
            (min_alcohol,),
        )
    else:
        wines = run_query(
            "SELECT rowid AS id, * FROM wines WHERE alcohol >= ? AND quality_level = ?",
            (min_alcohol, level),
        )
    if len(wines) == 0:
        log.warning("Фільтр нічого не знайшов: level=%s, min_alcohol=%s", level, min_alcohol)
    return wines


@app.get("/api/wines/{wine_id}")
def get_wine(wine_id: int):
    wines = run_query("SELECT rowid AS id, * FROM wines WHERE rowid = ?", (wine_id,))
    if len(wines) == 0:
        log.warning("Вино %s не знайдено", wine_id)
        raise HTTPException(status_code=404, detail="Вино не знайдено")
    return wines[0]


@app.post("/api/wines", status_code=201)
def add_wine(wine: WineIn):
    if wine.quality <= 4:
        level = "низька"
    elif wine.quality <= 6:
        level = "середня"
    else:
        level = "висока"

    db = sqlite3.connect("wine.db")
    cursor = db.execute(
        "INSERT INTO wines (alcohol, volatile_acidity, sulphates, quality, quality_level, source) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (wine.alcohol, wine.volatile_acidity, wine.sulphates, wine.quality, level, "user"),
    )
    db.commit()
    db.close()

    log.info("Додано вино %s з оцінкою %s", cursor.lastrowid, wine.quality)
    return {"id": cursor.lastrowid, "quality_level": level}


# ---------- Аналітика: 4 питання до даних ----------
@app.get("/api/stats/quality-counts")
def quality_counts():
    """1. Скільки вин отримали кожну оцінку?"""
    return run_query("SELECT quality, COUNT(*) AS count FROM wines GROUP BY quality")


@app.get("/api/stats/by-quality")
def by_quality():
    """2. Як змінюються алкоголь і летка кислотність з ростом оцінки?"""
    return run_query("""
        SELECT quality,
               ROUND(AVG(alcohol), 2)          AS alcohol,
               ROUND(AVG(volatile_acidity), 3) AS volatile_acidity
        FROM wines
        GROUP BY quality
    """)


@app.get("/api/stats/top")
def top_wines(limit: int = 10):
    """3. Які вина найкращі? (найвища оцінка, серед них — найміцніші)"""
    return run_query(
        "SELECT rowid AS id, quality, alcohol, volatile_acidity, sulphates FROM wines "
        "ORDER BY quality DESC, alcohol DESC LIMIT ?",
        (limit,),
    )


@app.get("/api/stats/correlation")
def correlation():
    """4. Яка характеристика найсильніше пов'язана з оцінкою?"""
    db = sqlite3.connect("wine.db")
    df = pd.read_sql("SELECT * FROM wines", db)
    db.close()

    numbers = df.drop(columns=["quality_level", "source"])     # лише числові колонки
    corr = numbers.corr()["quality"].drop("quality").round(3)  # зв'язок кожної колонки з оцінкою

    result = []
    for feature, value in corr.items():
        result.append({"feature": feature, "correlation": value})
    return result
