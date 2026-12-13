# Крок 3: сторінка на Streamlit, яка бере дані з нашого API.
# Термінал 1:  fastapi dev api.py
# Термінал 2:  streamlit run app.py

import logging

import pandas as pd
import requests
import streamlit as st

API = "http://127.0.0.1:8000"

# ---------- Логи у файл app.log ----------
# Streamlit виконує цей файл заново після кожного кліку,
# тому файл логу підключаємо лише один раз
log = logging.getLogger("ui")
if not log.handlers:
    handler = logging.FileHandler("app.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(name)s | %(levelname)s | %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)


def get_from_api(path, params=None):
    """GET-запит до API. Якщо API не запущене — показати підказку і зупинитися."""
    try:
        response = requests.get(API + path, params=params)
    except requests.ConnectionError:
        log.error("API недоступне: %s", path)
        st.error("Не вдалося з'єднатися з API. Запустіть в іншому терміналі: fastapi dev api.py")
        st.stop()        # далі сторінку не виконувати
    return response.json()


st.title("Червоне вино: що робить його смачним")
st.caption("Дані: Red Wine Quality, Kaggle. Оцінка якості від 0 до 10.")

tab_data, tab_stats, tab_add = st.tabs(["Дані", "Аналітика", "Додати вино"])

# ---------- Вкладка 1: дані з фільтрами ----------
with tab_data:
    level = st.selectbox("Якість", ["усі", "висока", "середня", "низька"])
    min_alcohol = st.slider("Алкоголь від, %", 8.0, 15.0, 8.0)

    wines = get_from_api("/api/wines", {"level": level, "min_alcohol": min_alcohol})
    log.info("Фільтр: якість=%s, алкоголь від %s, знайдено %s", level, min_alcohol, len(wines))

    if len(wines) == 0:
        st.info("За таким фільтром вин немає. Спробуйте змінити фільтр.")
    else:
        st.write("Знайдено вин:", len(wines))
        st.dataframe(pd.DataFrame(wines))

# ---------- Вкладка 2: аналітика ----------
with tab_stats:
    st.subheader("1. Скільки вин отримали кожну оцінку?")
    counts = pd.DataFrame(get_from_api("/api/stats/quality-counts"))
    st.bar_chart(counts, x="quality", y="count")
    st.write("Більшість вин мають оцінку 5 або 6. Дуже поганих і дуже хороших мало.")

    st.subheader("2. Як змінюються алкоголь і кислотність з ростом оцінки?")
    by_quality = pd.DataFrame(get_from_api("/api/stats/by-quality"))
    st.line_chart(by_quality, x="quality", y="alcohol")
    st.line_chart(by_quality, x="quality", y="volatile_acidity")
    st.write("Що вища оцінка, то більше алкоголю і менше леткої кислотності (вона дає запах оцту).")

    st.subheader("3. Які вина найкращі?")
    top = pd.DataFrame(get_from_api("/api/stats/top"))
    st.dataframe(top)

    st.subheader("4. Яка характеристика найсильніше пов'язана з оцінкою?")
    corr = pd.DataFrame(get_from_api("/api/stats/correlation"))
    st.bar_chart(corr, x="feature", y="correlation")
    st.write("Кореляція від −1 до 1. Близько до 0 — зв'язку майже немає. "
             "Додатна — разом ростуть. Від'ємна — одне росте, інше падає.")

# ---------- Вкладка 3: додати своє вино ----------
with tab_add:
    with st.form("add_wine"):
        alcohol = st.number_input("Алкоголь, %", value=10.0)
        volatile_acidity = st.number_input("Летка кислотність", value=0.5)
        sulphates = st.number_input("Сульфати", value=0.6)
        quality = st.slider("Ваша оцінка", 0, 10, 6)
        submitted = st.form_submit_button("Додати")

    if submitted:
        new_wine = {
            "alcohol": alcohol,
            "volatile_acidity": volatile_acidity,
            "sulphates": sulphates,
            "quality": quality,
        }
        response = requests.post(API + "/api/wines", json=new_wine)

        if response.status_code == 201:
            st.success(f"Додано вино №{response.json()['id']}")
        else:
            # 422: API перевірило дані й знайшло помилку
            log.warning("Некоректне вино: %s", new_wine)
            for error in response.json()["detail"]:
                st.error(f"Поле {error['loc'][-1]}: {error['msg']}")
