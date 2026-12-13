# %% [markdown]
# # База даних у Python: читаємо, записуємо, змінюємо
#
# Використовуємо **SQLite** — база в одному файлі, вбудована в Python (`import sqlite3`, нічого ставити не треба).
#
# Чотири дії (CRUD):
# | Дія | SQL |
# |---|---|
# | Create — додати | `INSERT` |
# | Read — прочитати | `SELECT` |
# | Update — змінити | `UPDATE` |
# | Delete — видалити | `DELETE` |
#
# Схема роботи завжди однакова: **підключитися → виконати SQL → commit (для змін) → закрити**.

# %%
import sqlite3
from pathlib import Path

DB_FILE = Path("shop.db")
DB_FILE.unlink(missing_ok=True)  # починаємо з чистої бази при кожному запуску

conn = sqlite3.connect(DB_FILE)   # якщо файлу немає — він створиться
conn.row_factory = sqlite3.Row    # рядки можна читати як словник: row["name"]
cur = conn.cursor()

# %% [markdown]
# ## 1. Створюємо таблицю

# %%
cur.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        name     TEXT    NOT NULL,
        category TEXT,
        price    REAL,
        stock    INTEGER DEFAULT 0
    )
""")
conn.commit()

# %% [markdown]
# ## 2. Записуємо дані (INSERT)
#
# Значення передаємо через `?`, а **не** вклеюємо у рядок через f-string.
# Інакше — SQL-ін'єкція (див. кінець файлу).

# %%
cur.execute(
    "INSERT INTO products (name, category, price, stock) VALUES (?, ?, ?, ?)",
    ("Ноутбук", "техніка", 25000, 5),
)
print("id нового запису:", cur.lastrowid)

# багато рядків одразу
products = [
    ("Миша", "техніка", 450, 30),
    ("Чашка", "дім", 180, 50),
    ("Рюкзак", "аксесуари", 1200, 12),
    ("Навушники", "техніка", 1800, 0),
]
cur.executemany(
    "INSERT INTO products (name, category, price, stock) VALUES (?, ?, ?, ?)",
    products,
)
conn.commit()  # без commit зміни не збережуться у файл!

# %% [markdown]
# ## 3. Читаємо дані (SELECT)
#
# - `fetchall()` — усі рядки списком
# - `fetchone()` — один рядок (або `None`)

# %%
cur.execute("SELECT * FROM products")
for row in cur.fetchall():
    print(row["id"], row["name"], row["price"], row["stock"])

# %%
# з умовою і сортуванням
cur.execute(
    "SELECT name, price FROM products WHERE category = ? ORDER BY price DESC",
    ("техніка",),   # кома обов'язкова: це кортеж з одного елемента
)
print([dict(row) for row in cur.fetchall()])

# %%
# один запис
cur.execute("SELECT * FROM products WHERE name = ?", ("Чашка",))
cup = cur.fetchone()
print(dict(cup) if cup else "Не знайдено")

# %%
# агрегація
cur.execute("SELECT category, COUNT(*) AS n, AVG(price) AS avg_price FROM products GROUP BY category")
for row in cur.fetchall():
    print(f"{row['category']:<10} {row['n']} шт., середня ціна {row['avg_price']:.0f}")

# %% [markdown]
# ## 4. Змінюємо дані (UPDATE)
#
# `rowcount` показує, скільки рядків змінилося. Якщо 0 — умова `WHERE` нічого не знайшла.

# %%
cur.execute("UPDATE products SET price = ? WHERE name = ?", (420, "Миша"))
print("Змінено рядків:", cur.rowcount)

# знижка 10% на всю техніку
cur.execute("UPDATE products SET price = price * 0.9 WHERE category = ?", ("техніка",))
print("Змінено рядків:", cur.rowcount)

# продали 2 рюкзаки
cur.execute("UPDATE products SET stock = stock - 2 WHERE name = ?", ("Рюкзак",))
conn.commit()

cur.execute("SELECT name, price, stock FROM products")
print([tuple(row) for row in cur.fetchall()])

# %% [markdown]
# ## 5. Видаляємо дані (DELETE)
#
# ⚠️ `UPDATE` і `DELETE` **без `WHERE`** змінять/видалять ВСІ рядки таблиці.

# %%
cur.execute("DELETE FROM products WHERE stock = 0")
print("Видалено рядків:", cur.rowcount)
conn.commit()

# %% [markdown]
# ## 6. Скасування змін: rollback
#
# Якщо щось пішло не так до `commit()` — можна відкотити.
# `with conn:` робить це автоматично: успіх → commit, помилка → rollback.

# %%
try:
    with conn:
        conn.execute("UPDATE products SET stock = stock - 100 WHERE name = ?", ("Чашка",))
        raise ValueError("На складі лише 50 чашок!")  # імітуємо перевірку, що не пройшла
except ValueError as e:
    print("Помилка:", e)

print(dict(conn.execute("SELECT name, stock FROM products WHERE name = 'Чашка'").fetchone()))
# stock залишився 50 — зміна відкотилася

# %% [markdown]
# ## 7. Бонус: база → pandas
#
# Для аналізу зручно одразу отримати DataFrame.

# %%
try:
    import pandas as pd

    df = pd.read_sql("SELECT * FROM products", conn)
    print(df)

    # і назад: DataFrame → нова таблиця в базі
    df.assign(value=df["price"] * df["stock"]).to_sql("stock_value", conn, if_exists="replace", index=False)
    print(pd.read_sql("SELECT name, value FROM stock_value ORDER BY value DESC", conn))
except ImportError:
    print("pandas не встановлено: pip install pandas")

# %% [markdown]
# ## 8. Чому не f-string: SQL-ін'єкція
#
# Якщо вклеїти введення користувача прямо в SQL, він може дописати свою команду.

# %%
user_input = "Чашка' OR '1'='1"

bad_sql = f"SELECT name FROM products WHERE name = '{user_input}'"
print("Небезпечно:", [r["name"] for r in conn.execute(bad_sql)])     # повернуло ВСЕ

good = conn.execute("SELECT name FROM products WHERE name = ?", (user_input,))
print("Безпечно:  ", [r["name"] for r in good])                      # нічого — такої назви немає

# %%
conn.close()  # закриваємо з'єднання наприкінці

# %% [markdown]
# ## Шпаргалка
#
# ```python
# conn = sqlite3.connect("file.db")
# conn.execute("INSERT INTO t (a, b) VALUES (?, ?)", (1, 2))
# rows = conn.execute("SELECT * FROM t WHERE a = ?", (1,)).fetchall()
# conn.execute("UPDATE t SET b = ? WHERE a = ?", (5, 1))
# conn.execute("DELETE FROM t WHERE a = ?", (1,))
# conn.commit()
# conn.close()
# ```
#
# **Завдання:** створіть таблицю `students (id, name, group_name, grade)`, додайте 5 студенток,
# виведіть тих, у кого оцінка вище 75, підвищте всім у групі "А" оцінку на 5 і видаліть студентку з найнижчою оцінкою.
#
# Переглянути файл `shop.db` візуально можна у [DB Browser for SQLite](https://sqlitebrowser.org/) або розширенням SQLite Viewer у VS Code.
