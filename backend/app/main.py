"""Her Guard prototype API.

The classifiers here are deliberately small heuristics for fictional demo inputs.
They are not a moderation system, threat assessment, or link reputation service.
Submitted links are parsed as text and never fetched.
"""
import os
from datetime import date
from urllib.parse import urlparse

import httpx
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, ConfigDict

app = FastAPI(title="Her Guard API", version="0.1.0", description="Demo-only message and URL checks")
origins = [origin.strip() for origin in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class CheckRequest(BaseModel):
    content: str = Field(min_length=1, max_length=10_000)


class EventCreate(BaseModel):
    title: str = Field(min_length=2, max_length=140)
    event_date: date
    venue: str = Field(default="Location to be announced", max_length=200)
    ticket_price: int = Field(default=0, ge=0, le=10_000_000)


class EventRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    title: str
    event_date: date
    venue: str
    ticket_price: int
    attendees: int = 0
    status: str


bearer = HTTPBearer(auto_error=False)


def supabase_settings() -> tuple[str, str]:
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_ANON_KEY", "")
    if not url or not key:
        raise HTTPException(status_code=503, detail="Account-backed features are not configured on this server.")
    return url, key


async def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in to access this resource.")
    url, key = supabase_settings()
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            response = await client.get(f"{url}/auth/v1/user", headers={"apikey": key, "Authorization": f"Bearer {credentials.credentials}"})
        if response.status_code != 200:
            raise HTTPException(status_code=401, detail="Your session is invalid or expired. Please sign in again.")
        return response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Could not verify your session. Please retry.") from exc


async def supabase_rest(method: str, path: str, token: str, *, params: dict | None = None, payload: dict | None = None) -> httpx.Response:
    url, key = supabase_settings()
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.request(method, f"{url}/rest/v1/{path}", params=params, json=payload,
                headers={"apikey": key, "Authorization": f"Bearer {token}", "Content-Type": "application/json", "Prefer": "return=representation"})
        if response.status_code >= 400:
            # Do not forward database diagnostics or policy details to clients.
            raise HTTPException(status_code=503 if response.status_code >= 500 else 400, detail="The event request could not be completed.")
        return response
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="The event service is temporarily unavailable.") from exc


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": "prototype"}


@app.get("/api/me")
async def me(user: dict = Depends(get_current_user)) -> dict[str, str | None]:
    return {"id": user["id"], "email": user.get("email")}


@app.get("/api/events", response_model=list[EventRecord])
async def list_events(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), user: dict = Depends(get_current_user)):
    assert credentials is not None
    response = await supabase_rest("GET", "events", credentials.credentials,
        params={"select": "id,title,event_date,venue,ticket_price,attendees,status", "user_id": f"eq.{user['id']}", "order": "event_date.asc"})
    return response.json()


@app.post("/api/events", response_model=EventRecord, status_code=201)
async def create_event(event: EventCreate, credentials: HTTPAuthorizationCredentials | None = Depends(bearer), user: dict = Depends(get_current_user)):
    assert credentials is not None
    payload = {"user_id": user["id"], "title": event.title.strip(), "event_date": event.event_date.isoformat(),
        "venue": event.venue.strip() or "Location to be announced", "ticket_price": event.ticket_price}
    response = await supabase_rest("POST", "events", credentials.credentials,
        params={"select": "id,title,event_date,venue,ticket_price,attendees,status"}, payload=payload)
    rows = response.json()
    if not rows:
        raise HTTPException(status_code=503, detail="The event was not saved.")
    return rows[0]


@app.delete("/api/events/{event_id}", status_code=204)
async def delete_event(event_id: str, credentials: HTTPAuthorizationCredentials | None = Depends(bearer), user: dict = Depends(get_current_user)):
    assert credentials is not None
    await supabase_rest("DELETE", "events", credentials.credentials,
        params={"id": f"eq.{event_id}", "user_id": f"eq.{user['id']}", "select": "id"})
    return None


@app.post("/api/check/message")
def check_message(request: CheckRequest) -> dict[str, str | bool]:
    text = request.content.casefold()
    threat_terms = ["kill", "hurt", "find you", "blackmail", "pay me", "threat", "expose", "leak"]
    abuse_terms = ["idiot", "stupid", "hate", "shut up", "ugly"]
    hits = [term for term in threat_terms if term in text]
    if hits:
        level, label = "high", "Potential threat or coercion signs"
        explanation = "The demo found wording sometimes associated with threats or coercion. A phrase match can be wrong; consider the context and prioritize your safety."
    elif any(term in text for term in abuse_terms):
        level, label = "medium", "Possible abusive language"
        explanation = "The demo found wording sometimes associated with abuse. This is only a rough signal; context and your own judgment matter."
    else:
        level, label = "low", "No common warning phrase detected"
        explanation = "The demo did not find common warning phrases. That does not mean the message is safe; consider the context and your instincts."
    return {"level": level, "label": label, "explanation": explanation, "demo": True}


@app.post("/api/check/link")
def check_link(request: CheckRequest) -> dict[str, str | bool]:
    raw = request.content.strip()
    candidate = raw if "://" in raw else f"https://{raw}"
    parsed = urlparse(candidate)
    hostname = (parsed.hostname or "").casefold()
    suspicious = not hostname or parsed.scheme != "https" or "xn--" in hostname or len(hostname.split(".")) > 4
    if suspicious:
        level, label = "high", "Link has warning signs"
        explanation = "This address has a format that can appear in suspicious links. The demo does not visit the URL or check threat databases."
    else:
        level, label = "low", "No obvious format warning found"
        explanation = "The visible address did not match a few basic warning patterns. It may still be harmful; the demo does not check reputation databases or visit it."
    return {"level": level, "label": label, "explanation": explanation, "demo": True}
