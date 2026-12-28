# A small AI question API with logins, API keys, rate limits,
# request IDs, logs, metrics and CORS.
# Run this file to see the demo. The uvicorn command is in the
# lesson text. This file does not start a server.
import itertools
import math
import time
from typing import Annotated
from uuid import uuid4

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer
from fastapi.testclient import TestClient
from pydantic import BaseModel
from starlette.exceptions import (
    HTTPException as StarletteHTTPException,
)

from prod_logs import get_logger, request_id_var
from prod_ratelimit import FakeClock, FixedWindowLimiter
from prod_security import (
    hash_password,
    make_token,
    owner_for_api_key,
    read_token,
    verify_password,
)

LOG = get_logger()
# A fake clock keeps the one-minute window fixed for this demo.
CLOCK = FakeClock()
# Each API key may ask 3 questions per minute.
ASK_LIMITER = FixedWindowLimiter(limit=3, window_seconds=60,
                                 clock=CLOCK)
# Says where the login route is and where to read the token.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

USERS = {
    "alice": {"password_hash": hash_password("alice-password"),
              "role": "user"},
    "admin": {"password_hash": hash_password("admin-password"),
              "role": "admin"},
}
NOTES = [
    {"owner": "alice", "text": "Ask the model about refunds"},
    {"owner": "bob", "text": "A private note from Bob"},
]
READY = True  # a real app checks its database and model here


class ModelUnavailable(Exception):
    # Our own error type, for when the AI service is down.
    pass


class LoginBody(BaseModel):
    username: str
    password: str


class AskBody(BaseModel):
    question: str


class Metrics:
    # Counts requests and errors. Real apps send these to a
    # metrics system.
    def __init__(self):
        self.requests = 0
        self.errors = 0
        self.latencies = []  # seconds, one number per request

    def record(self, status_code, seconds):
        self.requests += 1
        if status_code >= 400:
            self.errors += 1
        self.latencies.append(seconds)


METRICS = Metrics()
app = FastAPI()


def percentile(values, p):
    # Nearest-rank method: sort the numbers, then pick by rank.
    ordered = sorted(values)
    rank = math.ceil(p / 100 * len(ordered))
    return ordered[max(rank, 1) - 1]


def current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> dict:
    # Authentication: who is calling? Reads the bearer token.
    try:
        payload = read_token(token)
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"username": payload["sub"], "role": payload["role"]}


def require_admin(
    user: Annotated[dict, Depends(current_user)],
) -> dict:
    # Authorisation: is this user allowed to do this?
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admins only")
    return user


def api_key_owner(
    x_api_key: Annotated[str | None, Header()] = None,
) -> str:
    # Checks the X-API-Key header that /ask needs.
    if x_api_key is None:
        raise HTTPException(
            status_code=401, detail="Missing API key"
        )
    owner = owner_for_api_key(x_api_key)
    if owner is None:
        # Log that it failed, but never log the key itself.
        LOG.warning("api key rejected",
                    extra={"fields": {"reason": "unknown"}})
        raise HTTPException(
            status_code=401, detail="Unknown API key"
        )
    return owner


def ask_limit(owner: Annotated[str, Depends(api_key_owner)]) -> str:
    # Rate limit: each key may ask only a few questions a minute.
    if not ASK_LIMITER.allow(owner):
        wait = str(ASK_LIMITER.seconds_until_reset())
        raise HTTPException(
            status_code=429,
            detail="Too many questions this minute",
            headers={"Retry-After": wait},
        )
    return owner


# CORS: only pages from this site may call the API from a browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://ai-notes.example"],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "X-API-Key", "Content-Type"],
)


@app.middleware("http")
async def observe(request: Request, call_next):
    # Request ID: reuse the caller's ID if sent, else make one.
    sent = request.headers.get("X-Request-ID", "")
    request_id = sent[:64] or uuid4().hex
    token = request_id_var.set(request_id)
    started = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - started
    METRICS.record(response.status_code, elapsed)
    LOG.info(
        "request finished",
        extra={"fields": {
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
        }},
    )
    response.headers["X-Request-ID"] = request_id
    request_id_var.reset(token)
    return response


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    # One error shape for every HTTP error, with the request ID.
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "request_id": request_id_var.get(),
        },
        headers=exc.headers,
    )


@app.exception_handler(ModelUnavailable)
async def model_down(request: Request, exc: ModelUnavailable):
    LOG.error("model unavailable")
    return JSONResponse(
        status_code=503,
        content={
            "error": "The AI model is down. Try again soon.",
            "request_id": request_id_var.get(),
        },
    )


@app.get("/health")
def health():
    # Liveness: the process is running and can answer.
    return {"status": "ok"}


@app.get("/ready")
def ready():
    # Readiness: is it safe to send real traffic yet?
    if not READY:
        raise HTTPException(status_code=503, detail="Not ready yet")
    return {"ready": True}


@app.post("/login")
def login(body: LoginBody):
    user = USERS.get(body.username)
    if user is None or not verify_password(body.password,
                                           user["password_hash"]):
        LOG.warning("login failed",
                    extra={"fields": {"username": body.username}})
        raise HTTPException(
            status_code=401,
            detail="Wrong username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = make_token(body.username, user["role"])
    return {"access_token": token, "token_type": "bearer"}


@app.get("/me")
def me(user: Annotated[dict, Depends(current_user)]):
    return user


@app.get("/notes")
def my_notes(user: Annotated[dict, Depends(current_user)]):
    # Scoping: return only the notes that belong to the caller.
    return [n for n in NOTES if n["owner"] == user["username"]]


@app.post("/ask")
def ask(body: AskBody, owner: Annotated[str, Depends(ask_limit)]):
    # Log the length of the question, not the question itself.
    LOG.info(
        "question received",
        extra={"fields": {"owner": owner,
                          "question_length": len(body.question)}},
    )
    if "boom" in body.question:
        raise ModelUnavailable()
    return {"answer": "Demo answer to: " + body.question,
            "asked_by": owner}


@app.get("/metrics")
def metrics(admin: Annotated[dict, Depends(require_admin)]):
    return {"requests": METRICS.requests, "errors": METRICS.errors}


if __name__ == "__main__":
    client = TestClient(app)
    counter = itertools.count(1)

    def send(method, path, **kwargs):
        # Give each demo request a fixed ID, so logs never change.
        headers = dict(kwargs.pop("headers", {}))
        headers["X-Request-ID"] = "demo-" + str(next(counter))
        return client.request(
            method, path, headers=headers, **kwargs
        )

    alice_key = {"X-API-Key": "key-alice-demo"}
    bob_key = {"X-API-Key": "key-bob-demo"}

    r = send("GET", "/health")
    print("1. Health:", r.status_code, r.json())

    r = send("POST", "/ask", json={"question": "What is RAG?"})
    print("2. Ask with no key:", r.status_code, r.json()["error"])

    r = send("POST", "/ask", json={"question": "Hi"},
             headers={"X-API-Key": "wrong"})
    print("3. Ask with wrong key:", r.status_code,
          r.json()["error"])

    for i in range(1, 5):
        question = {"question": "Question " + str(i)}
        r = send("POST", "/ask", json=question,
                 headers=alice_key)
        print("4." + str(i) + " Alice asks:", r.status_code)
    print("   Retry-After on the last one:",
          r.headers["Retry-After"])

    wrong = {"username": "alice", "password": "x"}
    r = send("POST", "/login", json=wrong)
    print("5. Login with wrong password:", r.status_code)

    r = send("POST", "/login",
             json={"username": "alice",
                   "password": "alice-password"})
    print("6. Login ok:", r.status_code, r.json()["token_type"])
    alice_token = r.json()["access_token"]
    alice_bearer = {"Authorization": "Bearer " + alice_token}

    r = send("GET", "/me", headers=alice_bearer)
    print("7. Who am I:", r.json())

    r = send("GET", "/notes", headers=alice_bearer)
    print("8. Alice's notes only:", r.json())

    r = send("GET", "/me")
    print("9. No token:", r.status_code)

    r = send("GET", "/metrics", headers=alice_bearer)
    print("10. Metrics as a normal user:", r.status_code,
          r.json()["error"])

    r = send("POST", "/login",
             json={"username": "admin",
                   "password": "admin-password"})
    admin_token = r.json()["access_token"]
    admin_bearer = {"Authorization": "Bearer " + admin_token}
    r = send("GET", "/metrics", headers=admin_bearer)
    print("11. Metrics as admin:", r.status_code, r.json())

    boom = {"question": "boom now"}
    r = send("POST", "/ask", json=boom, headers=bob_key)
    print("12. Model down:", r.status_code, r.json()["error"])

    r = send("GET", "/ready")
    print("13. Ready:", r.status_code, r.json())

    cors = {"Access-Control-Request-Method": "POST"}
    r = send("OPTIONS", "/ask",
             headers={**cors, "Origin": "https://ai-notes.example"})
    print("14. Browser from allowed site:", r.status_code,
          r.headers.get("access-control-allow-origin"))
    r = send("OPTIONS", "/ask",
             headers={**cors, "Origin": "https://evil.example"})
    print("15. Browser from other site:", r.status_code,
          r.headers.get("access-control-allow-origin"))

    sample_ms = [12, 15, 18, 20, 22, 25, 30, 41, 95, 480]
    p50 = percentile(sample_ms, 50)
    p95 = percentile(sample_ms, 95)
    print("16. Example latencies in ms, p50:", p50)
    print("    Example latencies in ms, p95:", p95)
