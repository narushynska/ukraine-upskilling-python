"""Синхронні і асинхронні ендпоінти: хто кого блокує.

Запуск (з папки api_demo):
    fastapi dev sync_async.py
Перевірка (в іншому терміналі): python sync_async.py
    — відправляє 10 одночасних запитів на кожен ендпоінт і міряє час.
"""

import asyncio
import time

from fastapi import FastAPI

app = FastAPI(title="sync vs async")


@app.get("/sync")
def sync_endpoint():
    """def: FastAPI запускає в окремому потоці (thread pool), інші запити не чекають."""
    time.sleep(1)                 # «повільна» робота: запит до БД, файл, requests.get(...)
    return {"kind": "def + time.sleep"}


@app.get("/async")
async def async_endpoint():
    """async def + await: поки чекаємо, цикл подій обслуговує інші запити."""
    await asyncio.sleep(1)        # асинхронне очікування: httpx.AsyncClient, asyncpg, ...
    return {"kind": "async def + await asyncio.sleep"}


@app.get("/bad")
async def bad_endpoint():
    """ПОМИЛКА: блокуючий виклик усередині async def зупиняє ВЕСЬ сервер."""
    time.sleep(1)                 # без await — цикл подій стоїть, інші запити в черзі
    return {"kind": "async def + time.sleep (погано)"}


async def measure(url: str, n: int = 10) -> float:
    import httpx                  # асинхронний HTTP-клієнт (pip install httpx)

    async with httpx.AsyncClient(timeout=60) as client:
        start = time.perf_counter()
        await asyncio.gather(*(client.get(url) for _ in range(n)))   # n запитів одночасно
        return time.perf_counter() - start


if __name__ == "__main__":
    for path in ("/sync", "/async", "/bad"):
        seconds = asyncio.run(measure("http://127.0.0.1:8000" + path))
        print(f"{path:7} 10 запитів по 1 с → {seconds:.1f} с")
