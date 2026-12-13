"""Збирає PDF зі слайдів у HTML (960x540, один <section> = один слайд).

Запуск з кореня проєкту:
    python presentations/build_pdf.py                      # API_FastAPI_Python.html
    python presentations/build_pdf.py інша_презентація.html

Потрібно один раз: pip install playwright && playwright install chromium
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
src = HERE / (sys.argv[1] if len(sys.argv) > 1 else "API_FastAPI_Python.html")
out = src.with_suffix(".pdf")

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto(src.resolve().as_uri())
    page.wait_for_load_state("networkidle")
    page.emulate_media(media="print")  # усі слайди підряд, без режиму показу

    # попередження, якщо щось вилазить за нижній край слайда
    overflow = page.evaluate("""
        [...document.querySelectorAll('section.s')].map((s, i) => {
            const top = s.getBoundingClientRect().top;
            let bottom = 0;
            s.querySelectorAll('*').forEach(el => {
                if (!el.classList.contains('n')) bottom = Math.max(bottom, el.getBoundingClientRect().bottom - top);
            });
            return [i + 1, Math.round(bottom)];
        }).filter(([, b]) => b > 530)
    """)
    for num, bottom in overflow:
        print(f"Слайд {num}: вміст виходить за край ({bottom}px з 540)")

    page.pdf(path=str(out), width="960px", height="540px", print_background=True)
    browser.close()

print("Готово:", out)
