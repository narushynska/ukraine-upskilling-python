# База даних із Python: читати, записувати, змінювати

Код до лекції: [database_sqlite.py](database_sqlite.py). Запускайте клітинки по одній через **Run Cell**, результат з'явиться праворуч в Interactive Window.

**SQLite** — це база даних в одному файлі. Вона вбудована в Python, тож нічого встановлювати не треба.

## Схема роботи

```
connect → execute(SQL) → commit (якщо змінювали) → close
```

| Дія | SQL | Python |
|---|---|---|
| Додати | `INSERT` | `execute(...)`, `executemany(...)` |
| Прочитати | `SELECT` | `fetchall()`, `fetchone()` |
| Змінити | `UPDATE` | `rowcount` показує, скільки рядків змінено |
| Видалити | `DELETE` | те саме |

## 1. Підключення і таблиця

```python
import sqlite3

conn = sqlite3.connect("shop.db")      # файла немає, тож він створиться
conn.row_factory = sqlite3.Row         # щоб писати row["name"]
cur = conn.cursor()

cur.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, category TEXT, price REAL, stock INTEGER
    )
""")
```

## 2. Записуємо і читаємо

![INSERT і SELECT у VS Code](images/db_01_insert_select.jpg)

Ліворуч код, праворуч результат:
- `executemany` додає багато рядків за раз
- `conn.commit()` зберігає зміни у файл. **Без commit зміни пропадуть.**
- `fetchall()` повертає всі рядки, `fetchone()` повертає один рядок (або `None`)

Значення передаємо через `?`:

```python
cur.execute("SELECT * FROM products WHERE category = ?", ("техніка",))
```

## 3. Змінюємо і видаляємо

![UPDATE і rowcount](images/db_02_update.jpg)

```python
cur.execute("UPDATE products SET price = ? WHERE name = ?", (420, "Миша"))
cur.execute("UPDATE products SET stock = stock - 2 WHERE name = ?", ("Рюкзак",))
cur.execute("DELETE FROM products WHERE stock = 0")
conn.commit()
```

⚠️ `UPDATE` і `DELETE` **без `WHERE`** змінять або видалять усі рядки таблиці.

`rowcount = 0` означає, що умова `WHERE` нічого не знайшла. Варто перевірити назву.

## 4. Відкат змін

```python
with conn:              # усе пройшло: commit, помилка: rollback
    conn.execute("UPDATE ...")
```

## 5. Чому не f-string

```python
name = "Чашка' OR '1'='1"
f"SELECT * FROM products WHERE name = '{name}'"     # поверне ВСІ товари
conn.execute("SELECT * FROM products WHERE name = ?", (name,))   # безпечно
```

Це SQL-ін'єкція: користувач дописує свою частину запиту. Тому завжди пишемо `?`.

## 6. Бонус: одразу в pandas

```python
import pandas as pd
df = pd.read_sql("SELECT * FROM products", conn)
```

## Завдання

Створіть таблицю `students (id, name, group_name, grade)` і:
1. додайте 5 студенток
2. виведіть тих, у кого оцінка вища за 75
3. підвищте оцінку на 5 усім у групі "А"
4. видаліть студентку з найнижчою оцінкою
