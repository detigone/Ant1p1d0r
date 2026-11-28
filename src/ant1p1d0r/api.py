from dataclasses import asdict
from functools import lru_cache
from secrets import compare_digest
from typing import Literal

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from .moderation.policy import ModerationPolicy
from .settings import get_settings
from .storage import CaseStore


@lru_cache
def get_store() -> CaseStore:
    return CaseStore(get_settings().database_path)


def require_token(authorization: str = Header(default="")) -> None:
    configured = get_settings().api_token
    if configured in {"", "change-me"}:
        raise HTTPException(status_code=503, detail="API token is not configured")
    if not compare_digest(authorization, f"Bearer {configured}"):
        raise HTTPException(status_code=401, detail="Invalid API token")


class PolicyPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    log_threshold: float | None = Field(default=None, ge=0, le=1)
    review_threshold: float | None = Field(default=None, ge=0, le=1)
    delete_threshold: float | None = Field(default=None, ge=0, le=1)
    toxicity_review_threshold: float | None = Field(default=None, ge=0, le=1)
    threat_review_threshold: float | None = Field(default=None, ge=0, le=1)
    scam_review_threshold: float | None = Field(default=None, ge=0, le=1)
    spam_review_threshold: float | None = Field(default=None, ge=0, le=1)
    flood_review_threshold: float | None = Field(default=None, ge=0, le=1)
    mention_flood_review_threshold: float | None = Field(default=None, ge=0, le=1)
    advertisement_review_threshold: float | None = Field(default=None, ge=0, le=1)
    suspicious_link_review_threshold: float | None = Field(default=None, ge=0, le=1)
    caps_spam_review_threshold: float | None = Field(default=None, ge=0, le=1)
    max_message_length: int | None = Field(default=None, ge=100, le=4000)
    max_urls: int | None = Field(default=None, ge=0, le=20)
    max_mentions: int | None = Field(default=None, ge=0, le=50)
    duplicate_window_seconds: float | None = Field(default=None, ge=1, le=120)
    duplicate_limit: int | None = Field(default=None, ge=1, le=20)
    burst_window_seconds: float | None = Field(default=None, ge=1, le=60)
    burst_limit: int | None = Field(default=None, ge=2, le=50)
    auto_delete: bool | None = None
    blocked_domains: list[str] | None = Field(default=None, max_length=100)
    allowed_domains: list[str] | None = Field(default=None, max_length=100)
    ignored_channels: list[int] | None = Field(default=None, max_length=100)
    trusted_roles: list[int] | None = Field(default=None, max_length=100)


class CaseReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reviewer_id: int = Field(gt=0)
    decision: Literal["confirmed", "dismissed"]
    note: str = Field(default="", max_length=500)


app = FastAPI(title="Ant1p1d0r API", version="0.7.0",
              description="Private control and reporting API for Ant1p1d0r.")


@app.get("/health")
def health():
    return {"status": "ok", "service": "ant1p1d0r-api"}


@app.get("/ready")
def readiness():
    try:
        database_ready = get_store().ping()
    except Exception:
        database_ready = False
    if not database_ready:
        raise HTTPException(status_code=503, detail="Database is unavailable")
    return {"status": "ready", "database": "ok"}


@app.get("/api/v1/cases", dependencies=[Depends(require_token)])
def cases(guild_id: int | None = None, limit: int = Query(default=50, ge=1, le=200)):
    return {"items": get_store().list_cases(guild_id=guild_id, limit=limit)}


@app.get("/api/v1/cases/{guild_id}/{message_id}", dependencies=[Depends(require_token)])
def case_detail(guild_id: int, message_id: int):
    store = get_store()
    result = store.get_case(message_id, guild_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Case not found")
    result["review"] = store.get_case_review(guild_id, message_id)
    return result


@app.post("/api/v1/cases/{guild_id}/{message_id}/review",
          dependencies=[Depends(require_token)])
def review_case(guild_id: int, message_id: int, body: CaseReviewRequest):
    store = get_store()
    try:
        review = store.review_case(
            guild_id, message_id, body.reviewer_id, body.decision, body.note
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    store.log_action(
        guild_id, body.reviewer_id, None, "case_review",
        body.note or body.decision,
        {"message_id": message_id, "decision": body.decision},
    )
    return review


@app.get("/api/v1/statistics", dependencies=[Depends(require_token)])
def statistics(guild_id: int | None = None):
    store = get_store()
    actions = store.stats(guild_id=guild_id)
    reviews = store.review_stats(guild_id=guild_id)
    reviewed = sum(reviews.values())
    dismissed = reviews.get("dismissed", 0)
    return {
        "actions": actions,
        "reviews": reviews,
        "reviewed_cases": reviewed,
        "dismissal_rate": round(dismissed / reviewed, 4) if reviewed else None,
    }


@app.get("/api/v1/guilds/{guild_id}/policy", dependencies=[Depends(require_token)])
def get_policy(guild_id: int):
    return asdict(get_store().get_policy(guild_id))


@app.patch("/api/v1/guilds/{guild_id}/policy", dependencies=[Depends(require_token)])
def patch_policy(guild_id: int, patch: PolicyPatch):
    store = get_store()
    current = asdict(store.get_policy(guild_id))
    updates = patch.model_dump(exclude_unset=True, exclude_none=True)
    for key in ("blocked_domains", "allowed_domains", "ignored_channels", "trusted_roles"):
        if key in updates:
            updates[key] = tuple(updates[key])
    current.update(updates)
    policy = ModerationPolicy(**current)
    if not policy.log_threshold <= policy.review_threshold <= policy.delete_threshold:
        raise HTTPException(status_code=422, detail="Thresholds must satisfy log ≤ review ≤ delete")
    store.set_policy(guild_id, policy)
    return asdict(policy)


@app.get("/api/v1/guilds/{guild_id}/members/{user_id}/warnings",
         dependencies=[Depends(require_token)])
def warnings(guild_id: int, user_id: int):
    return {"count": get_store().warning_count(guild_id, user_id),
            "items": get_store().list_warnings(guild_id, user_id)}


@app.get("/api/v1/guilds/{guild_id}/actions", dependencies=[Depends(require_token)])
def action_log(guild_id: int, limit: int = Query(default=50, ge=1, le=200)):
    return {"items": get_store().list_actions(guild_id, limit)}


def run():
    settings = get_settings()
    uvicorn.run("ant1p1d0r.api:app", host=settings.api_host, port=settings.api_port, reload=False)
