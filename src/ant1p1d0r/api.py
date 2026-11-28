from functools import lru_cache
from secrets import compare_digest

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Query

from .settings import get_settings
from .storage import CaseStore


@lru_cache
def get_store() -> CaseStore:
    return CaseStore(get_settings().database_path)


def require_token(authorization: str = Header(default="")) -> None:
    expected = f"Bearer {get_settings().api_token}"
    if not compare_digest(authorization, expected) or get_settings().api_token == "change-me":
        raise HTTPException(status_code=401, detail="Invalid or unconfigured API token")


app = FastAPI(title="Ant1p1d0r API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ant1p1d0r-api"}


@app.get("/api/v1/cases", dependencies=[Depends(require_token)])
def cases(guild_id: int | None = None, limit: int = Query(default=50, ge=1, le=200)):
    return {"items": get_store().list_cases(guild_id=guild_id, limit=limit)}


@app.get("/api/v1/statistics", dependencies=[Depends(require_token)])
def statistics(guild_id: int | None = None):
    return {"actions": get_store().stats(guild_id=guild_id)}


def run() -> None:
    settings = get_settings()
    uvicorn.run("ant1p1d0r.api:app", host=settings.api_host, port=settings.api_port, reload=False)
