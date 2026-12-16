import os
import sqlite3
from threading import Lock
from time import monotonic
from collections import OrderedDict
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

router = APIRouter(prefix="/auth")
passwords = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)

attempts = OrderedDict()
attempt_lock = Lock()

def throttle(request: Request):
    key = request.client.host if request.client else "unknown"
    now = monotonic()
    with attempt_lock:
        while attempts and next(iter(attempts.values()))[0] <= now - 60:
            attempts.popitem(last=False)
        start, count = attempts.get(key, (now, 0))
        if count >= 10:
            raise HTTPException(429, "Too many authentication attempts", headers={"Retry-After":"60"})
        if key not in attempts and len(attempts) >= 10000:
            raise HTTPException(429, "Authentication temporarily busy")
        attempts[key] = (start, count+1)

def secret():
    value = os.getenv("RAGFORGE_JWT_SECRET", "")
    if len(value) < 32:
        raise HTTPException(503, "Configure RAGFORGE_JWT_SECRET (32+ characters)")
    return value

def db():
    path = Path(os.getenv("RAGFORGE_AUTH_DB", "data/users.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL)")
    return conn

class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=12, max_length=128)

def issue(uid):
    return {"access_token": jwt.encode({"sub": uid, "exp": datetime.now(timezone.utc)+timedelta(hours=1)}, secret(), algorithm="HS256"), "token_type": "bearer"}

@router.post("/register", status_code=201)
def register(body: Credentials, _: None = Depends(throttle)):
    secret()
    uid = uuid4().hex
    conn = db()
    try:
        with conn:
            conn.execute("INSERT INTO users VALUES (?, ?, ?)", (uid, body.username.lower(), passwords.hash(body.password)))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Username unavailable")
    finally:
        conn.close()
    return issue(uid)

@router.post("/login")
def login(body: Credentials, _: None = Depends(throttle)):
    secret()
    conn = db()
    try:
        row = conn.execute("SELECT id,password FROM users WHERE username=?", (body.username.lower(),)).fetchone()
    finally:
        conn.close()
    if not row or not passwords.verify(body.password, row[1]):
        raise HTTPException(401, "Invalid credentials")
    return issue(row[0])

def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    if not credentials:
        raise HTTPException(401, "Sign in required")
    try:
        uid = jwt.decode(credentials.credentials, secret(), algorithms=["HS256"], options={"require":["sub","exp"]})["sub"]
        if len(uid)!=32 or any(c not in "0123456789abcdef" for c in uid):
            raise ValueError("Invalid subject")
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(401, "Invalid or expired session")
    return uid
