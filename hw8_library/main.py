"""Домашнє завдання 8, варіант 1: API «Бібліотека».

Запуск (з цієї папки):   fastapi dev main.py
Сторінка:                http://127.0.0.1:8000/
Документація:            http://127.0.0.1:8000/docs
"""

import logging
import sqlite3
from datetime import date

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

# ---------- Логування у файл api.log ----------
file_handler = logging.FileHandler("api.log", encoding="utf-8")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[file_handler],
    force=True,
)
logging.getLogger("uvicorn.access").addHandler(file_handler)   # рядки «POST /api/books 422» теж у файл
logging.getLogger("watchfiles").setLevel(logging.WARNING)      # не писати «changes detected»
log = logging.getLogger("library")

# ---------- База даних ----------
DB_FILE = "library.db"

conn = sqlite3.connect(DB_FILE)          # один раз при старті: створити таблицю, якщо її ще немає
conn.execute("""
    CREATE TABLE IF NOT EXISTS books (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        title     TEXT    NOT NULL,
        author    TEXT    NOT NULL,
        year      INTEGER NOT NULL,
        available INTEGER NOT NULL DEFAULT 1
    )
""")
conn.close()


def get_db():
    """Нове з'єднання на кожен запит; після відповіді — закрити."""
    db = sqlite3.connect(DB_FILE, check_same_thread=False)
    db.row_factory = sqlite3.Row         # row["title"] замість row[1]
    try:
        yield db
    except sqlite3.Error:
        log.exception("Помилка бази даних")   # запише і traceback
        raise
    finally:
        db.close()


# ---------- Моделі (що приходить і що віддаємо) ----------
class BookIn(BaseModel):
    title: str = Field(min_length=1)
    author: str = Field(min_length=1)
    year: int = Field(ge=1450, le=date.today().year)   # інакше FastAPI сам поверне 422
    available: bool = True


class Book(BookIn):
    id: int


app = FastAPI(title="Бібліотека")


# ---------- Ендпоінти ----------
@app.get("/api/books")
def list_books(author: str | None = None, available: bool | None = None,
               db: sqlite3.Connection = Depends(get_db)) -> list[Book]:
    rows = db.execute("SELECT * FROM books").fetchall()
    books = [Book(**dict(row)) for row in rows]
    if author is not None:
        books = [b for b in books if b.author == author]
    if available is not None:
        books = [b for b in books if b.available == available]
    return books


@app.get("/api/books/{book_id}")
def get_book(book_id: int, db: sqlite3.Connection = Depends(get_db)) -> Book:
    row = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if row is None:
        log.warning("Книжку %s не знайдено", book_id)
        raise HTTPException(status_code=404, detail="Книжку не знайдено")
    return Book(**dict(row))


@app.post("/api/books", status_code=201)
def add_book(book: BookIn, db: sqlite3.Connection = Depends(get_db)) -> Book:
    cur = db.execute(
        "INSERT INTO books (title, author, year, available) VALUES (?, ?, ?, ?)",
        (book.title, book.author, book.year, book.available),
    )
    db.commit()
    log.info("Додано книжку %s: %s", cur.lastrowid, book.title)
    return Book(id=cur.lastrowid, **book.model_dump())


@app.patch("/api/books/{book_id}/borrow")
def borrow_book(book_id: int, db: sqlite3.Connection = Depends(get_db)) -> Book:
    book = get_book(book_id, db)                       # немає такої → 404
    if not book.available:
        log.warning("Книжку %s вже взяли", book_id)
        raise HTTPException(status_code=409, detail="Книжку вже взяли")
    db.execute("UPDATE books SET available = 0 WHERE id = ?", (book_id,))
    db.commit()
    log.info("Книжку %s взяли", book_id)
    book.available = False
    return book


@app.put("/api/books/{book_id}")
def update_book(book_id: int, book: BookIn, db: sqlite3.Connection = Depends(get_db)) -> Book:
    get_book(book_id, db)                              # немає такої → 404
    db.execute(
        "UPDATE books SET title = ?, author = ?, year = ?, available = ? WHERE id = ?",
        (book.title, book.author, book.year, book.available, book_id),
    )
    db.commit()
    log.info("Змінено книжку %s", book_id)
    return Book(id=book_id, **book.model_dump())


@app.delete("/api/books/{book_id}", status_code=204)
def delete_book(book_id: int, db: sqlite3.Connection = Depends(get_db)):
    get_book(book_id, db)                              # немає такої → 404
    db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    db.commit()
    log.info("Видалено книжку %s", book_id)


# ---------- HTML-сторінка ----------
@app.get("/", include_in_schema=False)
def index():
    return FileResponse("index.html")
