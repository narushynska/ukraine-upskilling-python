# API «Бібліотека»

Домашнє завдання 8, варіант 1. API на FastAPI з базою SQLite, логуванням у файл і HTML-сторінкою.

## Як запустити

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
fastapi dev main.py
```

- сторінка: http://127.0.0.1:8000/
- документація: http://127.0.0.1:8000/docs
- база створюється сама: файл `library.db`
- лог пишеться у файл `api.log`

## Ендпоінти

| Метод  | Адреса                     | Що робить                         | Коди          |
|--------|----------------------------|-----------------------------------|---------------|
| GET    | /api/books                 | список; фільтри `?author=`, `?available=` | 200     |
| GET    | /api/books/{id}            | одна книжка                       | 200, 404      |
| POST   | /api/books                 | додати книжку                     | 201, 422      |
| PATCH  | /api/books/{id}/borrow     | взяти книжку                      | 200, 404, 409 |
| PUT    | /api/books/{id}            | змінити книжку                    | 200, 404, 422 |
| DELETE | /api/books/{id}            | видалити книжку                   | 204, 404      |

Приклад тіла для POST і PUT:

```json
{"title": "Кобзар", "author": "Тарас Шевченко", "year": 1840}
```
