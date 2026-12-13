from fastapi import FastAPI

app = FastAPI(title="Tasks API", version="1.0")

@app.get("/hello")
def hello(name: str = "світ"):
    return {"message": f"Привіт, {name}!"}     # dict → JSON