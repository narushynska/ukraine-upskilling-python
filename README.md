# Ukraine Upskilling: Python

Навчальні матеріали курсу **AI Programming in Python** (програма цифрового перекваліфікації для українських жінок, біженок і ВПО).

## Що тут є

| Файл | Що це |
|---|---|
| `dates_in_pandas.py` | Дати в Pandas: тип `datetime64`, `to_datetime`, формати `%d.%m.%Y`, `.dt`, `NaT`, групування за місяцями. Файл поділено на клітинки (`# %%`), їх можна запускати по одній у VS Code |
| `lecture_debugging.md` | Лекція «Дебагінг» зі скріншотами з VS Code: traceback, breakpoint, панель Variables, кнопки дебагера |
| `lecture_database.md` | Лекція «База даних із Python» зі скріншотами: INSERT/SELECT/UPDATE/DELETE у VS Code Interactive Window |
| `debugging_basics.py` | Дебагінг: як читати traceback, типові помилки, `print(f"{x=}")`, дебагер VS Code і `breakpoint()`, `try/except`, практика «знайди 3 баги» |
| `database_sqlite.py` | База даних SQLite з Python: створити таблицю, `INSERT`, `SELECT`, `UPDATE`, `DELETE`, `commit`/`rollback`, pandas `read_sql`, чому не можна f-string у SQL. Під час запуску створює `shop.db` |

## Фінальний проєкт (останній тиждень курсу)

Папка `final_project/`: дата-застосунок на датасеті з Kaggle (pandas → SQLite → аналітика → Streamlit та/або FastAPI, логи, обробка помилок, README).

| Файл | Що це |
|---|---|
| `final_project/УМОВА — фінальний проєкт.md` | що обов'язково, формати на вибір, датасети з посиланнями, оцінювання, захист, що здати |
| `final_project/ІНСТРУКЦІЯ — як зробити проєкт крок за кроком.md` | від вибору датасету до здачі, з фрагментами коду і таблицею типових помилок |
| `final_project/example_wine/` | готовий приклад на Red Wine Quality: `prepare.py` (чистка → база), `api.py` (FastAPI), `app.py` (Streamlit, який кличе API) |

## Як скачати

**Найпростіше (без Git):** зелена кнопка **Code** → **Download ZIP** → розпакуйте папку.

**Командою:**

```bash
git clone https://github.com/narushynska/ukraine-upskilling-python.git
cd ukraine-upskilling-python
```

**GitHub Desktop:** File → Clone repository… → вкладка URL → вставте адресу вище → Clone.

## Як запустити

1. Потрібен Python 3 і pandas: `pip install pandas`.
2. Для прикладів із даними покладіть поруч файли `service_requests.csv` і `food_waste_dataset.csv` із теми 3 курсу. Без них код використає вбудовану маленьку таблицю, а блок про Food Waste пропустить.
3. Запуск усього файла: `python dates_in_pandas.py`. Або відкрийте файл у VS Code (з розширенням Python/Jupyter) і натискайте **Run Cell** над кожною клітинкою.

## Що можна робити в цьому репозиторії

- переглядати код і пояснення просто на сторінці GitHub;
- скачувати файли та експериментувати на своєму комп'ютері;
- за бажанням зробити свою копію (**Fork**) і змінювати її без ризику для оригіналу.

> Дані в прикладах навчальні та вигадані.
