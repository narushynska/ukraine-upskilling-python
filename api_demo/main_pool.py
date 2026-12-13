"""Tasks API + пул з'єднань (SQLAlchemy). Працює з SQLite і з PostgreSQL — змінюється лише адреса бази.

Запуск (з папки api_demo):
    pip install sqlalchemy
    fastapi dev main_pool.py

PostgreSQL (pip install "psycopg[binary]"), у PowerShell перед запуском:
    $env:DATABASE_URL = "postgresql+psycopg://user:password@localhost:5432/tasks"
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import Connection, create_engine, text

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///tasks_pool.db")

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s")
log = logging.getLogger("tasks_pool")

# ---------- Пул з'єднань: створюється ОДИН раз на весь застосунок ----------
engine = create_engine(
    DATABASE_URL,
    pool_size=5,          # скільки з'єднань тримати відкритими постійно
    max_overflow=10,      # скільки ще можна відкрити тимчасово в пікові хвилини
    pool_timeout=30,      # скільки секунд чекати вільне з'єднання, потім помилка
    pool_recycle=1800,    # перевідкривати з'єднання, старші за 30 хв
    pool_pre_ping=True,   # перед видачею перевірити, що з'єднання живе
)


def get_db():
    """Взяти з'єднання з пулу на час запиту і повернути назад."""
    with engine.connect() as conn:   # взяти з пулу (або відкрити нове, якщо пул порожній)
        yield conn
    # вихід з with: з'єднання НЕ закривається, а повертається в пул


@asynccontextmanager
async def lifespan(app: FastAPI):
    with engine.begin() as conn:     # begin = з'єднання + автоматичний commit у кінці
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS tasks (
                id    INTEGER PRIMARY KEY,
                title TEXT    NOT NULL,
                done  BOOLEAN NOT NULL DEFAULT FALSE
            )
        """))
    log.info("Пул готовий: %s", engine.pool.status())
    yield
    engine.dispose()                 # закрити всі з'єднання пулу при зупинці
    log.info("Пул закрито")


app = FastAPI(title="Tasks API + пул з'єднань", lifespan=lifespan)


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    done: bool = False


class Task(TaskIn):
    id: int


@app.get("/api/tasks")
def list_tasks(db: Connection = Depends(get_db)) -> list[Task]:
    rows = db.execute(text("SELECT id, title, done FROM tasks ORDER BY id")).mappings().all()
    return [Task(**r) for r in rows]


@app.get("/api/tasks/{task_id}")
def get_task(task_id: int, db: Connection = Depends(get_db)) -> Task:
    row = db.execute(text("SELECT id, title, done FROM tasks WHERE id = :id"), {"id": task_id}).mappings().first()
    if row is None:
        raise HTTPException(status_code=404, detail="Завдання не знайдено")
    return Task(**row)


@app.post("/api/tasks", status_code=status.HTTP_201_CREATED)
def create_task(data: TaskIn, db: Connection = Depends(get_db)) -> Task:
    row = db.execute(
        text("INSERT INTO tasks (title, done) VALUES (:title, :done) RETURNING id"),
        data.model_dump(),
    ).first()
    db.commit()
    log.info("Створено завдання %s | пул: %s", row.id, engine.pool.status())
    return Task(id=row.id, **data.model_dump())


@app.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Connection = Depends(get_db)) -> None:
    result = db.execute(text("DELETE FROM tasks WHERE id = :id"), {"id": task_id})
    db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Завдання не знайдено")


@app.get("/api/pool", tags=["debug"])
def pool_status() -> dict:
    """Стан пулу: скільки з'єднань відкрито, видано, чекає."""
    return {"status": engine.pool.status()}
