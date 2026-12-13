"""Tasks API на FastAPI: CRUD, логування, HTML-сторінки.

Запуск (з папки api_demo):
    pip install "fastapi[standard]"
    fastapi dev main.py

Що відкрити:
    http://127.0.0.1:8000/docs        Swagger UI: тестуємо API
    http://127.0.0.1:8000/redoc       ReDoc: лише документація
    http://127.0.0.1:8000/            HTML + JavaScript (fetch) → API
    http://127.0.0.1:8000/tasks-page  HTML, зібраний на сервері (Jinja2)
"""

import logging
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Path as PathParam, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).parent

# =====================================================================
# 1. ЛОГУВАННЯ
# =====================================================================
LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"

console = logging.StreamHandler()                 # у термінал
console.setLevel(logging.INFO)

file_handler = RotatingFileHandler(               # у файл: до 1 МБ, 3 старі копії
    BASE_DIR / "api.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
)
file_handler.setLevel(logging.DEBUG)              # у файл пишемо навіть DEBUG

logging.basicConfig(level=logging.INFO, format=LOG_FORMAT, handlers=[console, file_handler])
log = logging.getLogger("tasks_api")
log.setLevel(logging.DEBUG)                       # наш логер: від DEBUG, чужі бібліотеки: від INFO

# =====================================================================
# 2. ЗАСТОСУНОК
# =====================================================================
app = FastAPI(
    title="Tasks API",
    version="1.0",
    description="Навчальне API: список завдань.",
)

# CORS: дозволяє HTML-сторінці з ІНШОГО адреса (напр. Live Server :5500) звертатися до API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Пише в лог кожен запит: метод, шлях, код відповіді, час."""
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    log.info("%s %s -> %s (%.1f ms)", request.method, request.url.path, response.status_code, ms)
    return response


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    """Будь-який непійманий виняток: traceback у лог, клієнту — 500 без деталей."""
    log.exception("Помилка під час %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Внутрішня помилка сервера"})


# =====================================================================
# 3. МОДЕЛІ (Pydantic)
# =====================================================================
class TaskIn(BaseModel):
    """Що клієнт надсилає в POST і PUT."""
    title: str = Field(min_length=1, max_length=100, examples=["Купити каву"])
    done: bool = False


class TaskUpdate(BaseModel):
    """PATCH: усі поля необов'язкові, змінюємо лише надіслані."""
    title: str | None = Field(default=None, min_length=1, max_length=100)
    done: bool | None = None


class Task(TaskIn):
    """Що повертає сервер."""
    id: int


# «База даних» у пам'яті (після перезапуску все зникне)
tasks: dict[int, Task] = {}
next_id = 1


def find_task(task_id: int) -> Task:
    if task_id not in tasks:
        log.warning("Завдання %s не знайдено", task_id)
        raise HTTPException(status_code=404, detail="Завдання не знайдено")
    return tasks[task_id]


# =====================================================================
# 4. API: /api/tasks
# =====================================================================
@app.get("/api/tasks", tags=["tasks"], summary="Список завдань")
def list_tasks(
    done: bool | None = Query(default=None, description="Фільтр: виконані чи ні"),
    q: str | None = Query(default=None, description="Пошук у назві"),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[Task]:
    log.debug("Фільтри: done=%s q=%s limit=%s", done, q, limit)
    result = list(tasks.values())
    if done is not None:
        result = [t for t in result if t.done == done]
    if q:
        result = [t for t in result if q.lower() in t.title.lower()]
    return result[:limit]


@app.get("/api/tasks/{task_id}", tags=["tasks"], summary="Одне завдання")
def get_task(task_id: int = PathParam(ge=1)) -> Task:
    return find_task(task_id)


@app.post("/api/tasks", status_code=status.HTTP_201_CREATED, tags=["tasks"], summary="Створити")
def create_task(data: TaskIn) -> Task:
    global next_id
    task = Task(id=next_id, **data.model_dump())
    tasks[next_id] = task
    next_id += 1
    log.info("Створено завдання %s: %r", task.id, task.title)
    return task


@app.put("/api/tasks/{task_id}", tags=["tasks"], summary="Замінити повністю")
def replace_task(task_id: int, data: TaskIn) -> Task:
    find_task(task_id)
    tasks[task_id] = Task(id=task_id, **data.model_dump())
    log.info("Замінено завдання %s", task_id)
    return tasks[task_id]


@app.patch("/api/tasks/{task_id}", tags=["tasks"], summary="Змінити частину")
def update_task(task_id: int, data: TaskUpdate) -> Task:
    task = find_task(task_id)
    changes = data.model_dump(exclude_unset=True)     # лише поля, які надіслали
    updated = task.model_copy(update=changes)
    tasks[task_id] = updated
    log.info("Оновлено завдання %s: %s", task_id, changes)
    return updated


@app.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["tasks"], summary="Видалити")
def delete_task(task_id: int) -> None:
    find_task(task_id)
    del tasks[task_id]
    log.info("Видалено завдання %s", task_id)


@app.get("/api/debug/error", tags=["debug"], summary="Навмисна помилка 500")
def broken():
    try:
        return {"result": 1 / 0}
    except ZeroDivisionError:
        log.exception("Не вдалося порахувати результат")   # рівень ERROR + traceback
        raise HTTPException(status_code=500, detail="Внутрішня помилка сервера")


# =====================================================================
# 5. HTML
# =====================================================================
# Спосіб 1: статична сторінка + JavaScript fetch → /api/...
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


# Спосіб 2: сервер сам збирає HTML із шаблону Jinja2
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/tasks-page", include_in_schema=False)
def tasks_page(request: Request):
    return templates.TemplateResponse(request, "tasks.html", {"tasks": list(tasks.values())})


@app.post("/tasks-page", include_in_schema=False)
def tasks_page_add(title: str = Form(min_length=1)):
    create_task(TaskIn(title=title))
    return RedirectResponse("/tasks-page", status_code=303)   # 303: після POST відкрити GET
