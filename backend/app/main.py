from fastapi import FastAPI

from app.api.documents import router as documents_router
from app.api.search import router as search_router
from app.api.ask import router as ask_router

app = FastAPI(title="University Knowledge Assistant")

app.include_router(documents_router)
app.include_router(search_router)
app.include_router(ask_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
