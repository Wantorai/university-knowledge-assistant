from fastapi import FastAPI

app = FastAPI(title="University Knowledge Assistant")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
