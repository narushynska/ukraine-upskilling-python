# Крок 1: прочитати CSV з Kaggle, почистити і зберегти в базу wine.db.
# Датасет: https://www.kaggle.com/datasets/uciml/red-wine-quality-cortez-et-al-2009
# Запуск з цієї папки:  python prepare.py

import logging
import os
import sqlite3

import pandas as pd

logging.basicConfig(
    filename="app.log",
    encoding="utf-8",
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
log = logging.getLogger("prepare")

# ---------- 1. Прочитати CSV ----------
if not os.path.exists("winequality-red.csv"):
    log.error("Немає файла winequality-red.csv")
    print("Не знайдено winequality-red.csv. Скачайте його з Kaggle і покладіть у цю папку.")
    exit()

df = pd.read_csv("winequality-red.csv")
log.info("Прочитано рядків: %s", len(df))

# ---------- 2. Назви колонок без пробілів ----------
# "fixed acidity" → "fixed_acidity": так зручніше писати SQL
df.columns = df.columns.str.replace(" ", "_")

# ---------- 3. Усі колонки мають бути числами ----------
# якщо десь трапиться текст, він стане пропуском (NaN)
for column in df.columns:
    df[column] = pd.to_numeric(df[column], errors="coerce")

# ---------- 4. Пропуски ----------
before = len(df)
df = df.dropna()
log.info("Видалено рядків із пропусками: %s", before - len(df))

# ---------- 5. Дублікати ----------
before = len(df)
df = df.drop_duplicates()
log.info("Видалено дублікатів: %s", before - len(df))

# ---------- 6. Неможливі значення ----------
before = len(df)
df = df[(df["alcohol"] > 0) & (df["alcohol"] < 20)]
log.info("Видалено рядків з неможливим алкоголем: %s", before - len(df))

# ---------- 7. Нові колонки ----------
def quality_level(quality):
    if quality <= 4:
        return "низька"
    elif quality <= 6:
        return "середня"
    else:
        return "висока"

df["quality"] = df["quality"].astype(int)
df["quality_level"] = df["quality"].apply(quality_level)
df["source"] = "kaggle"          # вина, які додасть користувач, матимуть "user"

# ---------- 8. Зберегти в базу ----------
db = sqlite3.connect("wine.db")
df.to_sql("wines", db, if_exists="replace", index=False)
db.close()

log.info("Збережено в wine.db рядків: %s", len(df))
print("Готово! Вин у базі:", len(df))
print(df["quality_level"].value_counts())
