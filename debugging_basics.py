# %% [markdown]
# # Дебагінг: як знайти й виправити помилку
#
# План:
# 1. Читаємо повідомлення про помилку (traceback)
# 2. Типові помилки і що вони означають
# 3. print-дебагінг і f"{x=}"
# 4. Дебагер: breakpoint() і VS Code
# 5. try / except: обробляємо очікувані помилки
# 6. Практика: знайдіть 3 баги
#
# Файл поділено на клітинки (# %%). Запускайте їх по одній у VS Code (Run Cell).

# %% [markdown]
# ## 1. Traceback читаємо ЗНИЗУ ВГОРУ
#
# ```
# Traceback (most recent call last):
#   File "shop.py", line 7, in <module>
#     print(average([]))
#   File "shop.py", line 3, in average
#     return sum(prices) / len(prices)
# ZeroDivisionError: division by zero
# ```
#
# - **Останній рядок** — тип помилки і пояснення: `ZeroDivisionError: division by zero`
# - **Над ним** — файл, номер рядка і сам рядок, де впало
# - **Ще вище** — хто викликав цю функцію (ланцюжок викликів)
#
# Порада: скопіюйте останній рядок у пошук — майже завжди хтось уже мав таку помилку.

# %%
import traceback


def average(prices):
    return sum(prices) / len(prices)


try:
    print(average([]))
except ZeroDivisionError:
    traceback.print_exc()  # друкує traceback, але програма не зупиняється

# %% [markdown]
# ## 2. Типові помилки
#
# | Помилка | Що сталося | Приклад |
# |---|---|---|
# | `SyntaxError` | Python не розуміє запис | забули `:` або дужку |
# | `IndentationError` | неправильні відступи | змішали пробіли й таби |
# | `NameError` | змінної/функції не існує | опечатка: `pirnt`, `totl` |
# | `TypeError` | не той тип даних | `"5" + 3` |
# | `ValueError` | тип правильний, значення ні | `int("п'ять")` |
# | `KeyError` | немає такого ключа в словнику | `d["email"]` |
# | `IndexError` | індекс за межами списку | `lst[10]` у списку з 3 |
# | `AttributeError` | у об'єкта немає такого методу | `None.upper()` |
# | `FileNotFoundError` | файл не знайдено | неправильний шлях |

# %%
examples = [
    lambda: "5" + 3,
    lambda: int("п'ять"),
    lambda: {"name": "Оля"}["email"],
    lambda: [1, 2, 3][10],
    lambda: None.upper(),
]

for f in examples:
    try:
        f()
    except Exception as e:
        print(f"{type(e).__name__}: {e}")

# %% [markdown]
# ## 3. print-дебагінг
#
# Найпростіший спосіб — подивитися, що насправді лежить у змінних.
# Трюк: `f"{x=}"` друкує і назву, і значення.

# %%
price = "120"
qty = 3

print(f"{price=}, {qty=}")
print(f"{type(price)=}")  # ага, рядок, а не число!

total = int(price) * qty
print(f"{total=}")

# %% [markdown]
# ## 4. Дебагер
#
# **У VS Code:**
# 1. Клацніть лівіше номера рядка — з'явиться червона крапка (breakpoint)
# 2. `F5` → Python File — програма зупиниться на цьому рядку
# 3. Ліворуч у панелі **Variables** видно всі змінні
# 4. Кнопки: **Step Over** (`F10`) — наступний рядок, **Step Into** (`F11`) — зайти у функцію,
#    **Continue** (`F5`) — до наступного breakpoint
#
# **Без VS Code:** вставте `breakpoint()` у код. Програма зупиниться в консолі:
# - `p x` — показати змінну `x`
# - `n` — наступний рядок, `s` — зайти у функцію
# - `c` — продовжити, `q` — вийти

# %%
def apply_discount(price, percent):
    # breakpoint()   # розкоментуйте і запустіть файл через python debugging_basics.py
    discount = price * percent / 100
    return price - discount


print(apply_discount(200, 15))

# %% [markdown]
# ## 5. try / except
#
# Ловимо помилки, які **очікуємо** (користувач ввів не число, файлу немає).
# Не ховайте всі помилки підряд через `except:` — так баг стане невидимим.

# %%
def to_number(text):
    try:
        return float(text.replace(",", "."))
    except ValueError:
        print(f"Не вдалося перетворити {text!r} на число")
        return None


print(to_number("12,5"))
print(to_number("дванадцять"))

# %% [markdown]
# `assert` — швидка перевірка «так має бути». Якщо умова хибна, програма падає з поясненням.

# %%
result = apply_discount(100, 10)
assert result == 90, f"Очікували 90, отримали {result}"
print("Перевірка пройшла")

# %% [markdown]
# ## 6. Практика: знайдіть 3 баги
#
# Функція має порахувати середню оцінку студентів, які склали (оцінка >= 60).
# Очікуваний результат: `{'склали': 3, 'середня': 80.0}`
#
# Запустіть, прочитайте помилку, виправте. Потім наступна. Використайте `print` або дебагер.

# %%
grades = {"Оля": "90", "Ірина": 55, "Марта": 70, "Ліна": 80}


def passed_stats(grades):
    passed = []
    for name in grades:
        score = grades[name]
        if score >= 60:
            passed.append(score)
    avg = sum(passed) / len(grades)
    return {"склали": len(passed), "середня": avg}


try:
    print(passed_stats(grades))
except Exception:
    traceback.print_exc()

# баг 3: що буде, якщо ніхто не склав? Спробуйте passed_stats({"Аня": 10})

# %% [markdown]
# ### Розв'язок (не підглядайте одразу)

# %%
def passed_stats_fixed(grades):
    passed = [int(score) for score in grades.values() if int(score) >= 60]
    if not passed:
        return {"склали": 0, "середня": None}
    return {"склали": len(passed), "середня": sum(passed) / len(passed)}


print(passed_stats_fixed(grades))
print(passed_stats_fixed({"Аня": 10}))

# %% [markdown]
# ## Алгоритм, коли щось не працює
#
# 1. Прочитайте **останній рядок** помилки
# 2. Знайдіть **рядок у своєму коді**, де впало
# 3. Подивіться, **що лежить у змінних** (print або дебагер)
# 4. Змініть **одну річ** і перезапустіть
# 5. Не допомогло — зменшіть код до найменшого прикладу, що відтворює помилку
