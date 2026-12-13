"""Tasks API + SQLite: дані не зникають після перезапуску.

Те саме API, що в main.py, але замість словника — база даних tasks.db.
З'єднання з базою відкривається на кожен запит через Depends і закривається після відповіді.

Запуск (з папки api_demo):
    fastapi dev main_db.py
Сторінка: http://127.0.0.1:8000/ , документація: /docs.
Лог пишеться у файл api_demo/api.log. Щоб бачити його в консолі — розкоментуйте рядок LOG_TO = "console" нижче
і перезапустіть сервер (Ctrl+C, потім знову fastapi dev main_db.py).
"""

import logging
import sqlite3
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

DB_FILE = Path(__file__).parent / "tasks.db"

# ---------- Логування ----------
LOG_FILE = Path(__file__).parent / "api.log"

LOG_TO = "file"
# LOG_TO = "console"   # ← розкоментуйте, щоб лог ішов у консоль замість файла (і перезапустіть сервер)

handler = logging.FileHandler(LOG_FILE, encoding="utf-8") if LOG_TO == "file" else logging.StreamHandler()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    handlers=[handler],
    force=True,           # прибрати старі обробники, якщо логування вже налаштоване
)
logging.getLogger("watchfiles").setLevel(logging.WARNING)  # тиша від авто-перезапуску fastapi dev
log = logging.getLogger("tasks_db")


# ---------- З'єднання з базою ----------
def get_db():
    """Залежність (dependency): нове з'єднання на кожен запит, після відповіді — закрити."""
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)  # FastAPI може викликати нас з іншого потоку
    conn.row_factory = sqlite3.Row                             # row["title"] замість row[1]
    try:
        yield conn                 # ← тут виконується ендпоінт
    finally:
        conn.close()               # виконається завжди, навіть якщо ендпоінт впав


# ---------- Старт застосунку: створити таблицю ----------
@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT    NOT NULL,
            done  INTEGER NOT NULL DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()
    log.info("База готова: %s, лог: %s", DB_FILE.name, LOG_FILE.name if LOG_TO == "file" else "консоль")
    yield                          # ← тут застосунок працює
    log.info("Сервер зупиняється")


app = FastAPI(title="Tasks API + SQLite", lifespan=lifespan)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Кожен запит → один рядок у лозі: метод, шлях, статус, час."""
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    log.info("%s %s → %s (%.1f ms)", request.method, request.url.path, response.status_code, ms)
    return response


# ---------- Моделі ----------
class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    done: bool = False


class TaskUpdate(BaseModel):          # PATCH: усі поля необов'язкові
    title: str | None = Field(default=None, min_length=1, max_length=100)
    done: bool | None = None


class Task(TaskIn):
    id: int


def row_to_task(row: sqlite3.Row) -> Task:
    return Task(id=row["id"], title=row["title"], done=bool(row["done"]))


# ---------- Ендпоінти ----------
@app.get("/api/tasks")
def list_tasks(done: bool | None = None, db: sqlite3.Connection = Depends(get_db)) -> list[Task]:
    if done is None:
        rows = db.execute("SELECT * FROM tasks ORDER BY id").fetchall()
    else:
        rows = db.execute("SELECT * FROM tasks WHERE done = ? ORDER BY id", (int(done),)).fetchall()
    return [row_to_task(r) for r in rows]


@app.get("/api/tasks/{task_id}")
def get_task(task_id: int, db: sqlite3.Connection = Depends(get_db)) -> Task:
    row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        log.warning("Завдання %s не знайдено", task_id)
        raise HTTPException(status_code=404, detail="Завдання не знайдено")
    return row_to_task(row)


@app.post("/api/tasks", status_code=status.HTTP_201_CREATED)
def create_task(data: TaskIn, db: sqlite3.Connection = Depends(get_db)) -> Task:
    cur = db.execute("INSERT INTO tasks (title, done) VALUES (?, ?)", (data.title, int(data.done)))
    db.commit()
    log.info("Створено завдання %s: %r", cur.lastrowid, data.title)
    return Task(id=cur.lastrowid, **data.model_dump())


@app.put("/api/tasks/{task_id}")
def replace_task(task_id: int, data: TaskIn, db: sqlite3.Connection = Depends(get_db)) -> Task:
    cur = db.execute("UPDATE tasks SET title = ?, done = ? WHERE id = ?", (data.title, int(data.done), task_id))
    db.commit()
    if cur.rowcount == 0:                       # жоден рядок не змінено → такого id немає
        raise HTTPException(status_code=404, detail="Завдання не знайдено")
    return Task(id=task_id, **data.model_dump())


@app.patch("/api/tasks/{task_id}")
def update_task(task_id: int, data: TaskUpdate, db: sqlite3.Connection = Depends(get_db)) -> Task:
    task = get_task(task_id, db)                            # немає → 404
    updated = task.model_copy(update=data.model_dump(exclude_unset=True))
    db.execute("UPDATE tasks SET title = ?, done = ? WHERE id = ?", (updated.title, int(updated.done), task_id))
    db.commit()
    log.info("Оновлено завдання %s: %s", task_id, data.model_dump(exclude_unset=True))
    return updated


@app.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: sqlite3.Connection = Depends(get_db)) -> None:
    cur = db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Завдання не знайдено")
    log.info("Видалено завдання %s", task_id)


# ---------- HTML: сторінка, яка ходить у це API через fetch ----------
STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")   # style.css та інші файли


@app.get("/", include_in_schema=False)          # include_in_schema=False: не показувати в /docs
def index():
    return FileResponse(STATIC_DIR / "index.html")
