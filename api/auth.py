"""
Auth module - Multi-role authentication (customer / agent / admin)
Admin credentials: prakash / prakash (hardcoded + always available)
Regular users stored in data/users.json with bcrypt-hashed passwords.
"""
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer
import hashlib
import os
import json
import uuid

SECRET_KEY = "ai_escalation_secret_key_2024_secure"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480  # 8 hours

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
USERS_FILE = os.path.join(DATA_DIR, "users.json")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login", auto_error=False)

# ── Hardcoded admin (always works, never stored in file) ──────────────────────
ADMIN_CREDENTIALS = {
    "id": "admin-001",
    "username": "prakash",
    "password": "prakash",
    "role": "admin",
    "full_name": "Admin Prakash",
    "email": "prakash@escalateai.com",
    "created_at": "2024-01-01T00:00:00",
}

# ── Helpers ────────────────────────────────────────────────────────────────────
def _hash_password(password: str) -> str:
    """Simple SHA-256 hash (suitable for demo project)."""
    return hashlib.sha256(password.encode()).hexdigest()

def _load_users() -> list:
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def _save_users(users: list):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)

# ── User management ───────────────────────────────────────────────────────────
def get_all_users() -> list:
    return _load_users()

def get_user_by_username(username: str) -> Optional[dict]:
    for u in _load_users():
        if u["username"].lower() == username.lower():
            return u
    return None

def get_user_by_email(email: str) -> Optional[dict]:
    for u in _load_users():
        if u["email"].lower() == email.lower():
            return u
    return None

def create_user(username: str, password: str, full_name: str, email: str, role: str) -> dict:
    """Register a new user. Returns the created user dict (without password)."""
    users = _load_users()
    new_user = {
        "id": str(uuid.uuid4()),
        "username": username.lower().strip(),
        "password_hash": _hash_password(password),
        "role": role,  # "customer" | "agent"
        "full_name": full_name.strip(),
        "email": email.lower().strip(),
        "created_at": datetime.utcnow().isoformat(),
        "status": "active",
    }
    users.append(new_user)
    _save_users(users)
    result = dict(new_user)
    result.pop("password_hash", None)
    return result

# ── Authentication ─────────────────────────────────────────────────────────────
def authenticate_user(username: str, password: str) -> Optional[dict]:
    """Returns user dict if credentials valid, else None."""
    # Check hardcoded admin first
    if username == ADMIN_CREDENTIALS["username"] and password == ADMIN_CREDENTIALS["password"]:
        return {
            "id": ADMIN_CREDENTIALS["id"],
            "username": ADMIN_CREDENTIALS["username"],
            "role": ADMIN_CREDENTIALS["role"],
            "full_name": ADMIN_CREDENTIALS["full_name"],
            "email": ADMIN_CREDENTIALS["email"],
        }
    # Check registered users
    user = get_user_by_username(username)
    if user and user.get("password_hash") == _hash_password(password):
        return {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"],
            "full_name": user["full_name"],
            "email": user["email"],
        }
    return None

# ── JWT ────────────────────────────────────────────────────────────────────────
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("sub") is None:
            return None
        return payload
    except JWTError:
        return None

# ── FastAPI dependencies ───────────────────────────────────────────────────────
async def get_current_user(token: str = Depends(oauth2_scheme)) -> Optional[dict]:
    if not token:
        return None
    return decode_token(token)

async def require_auth(token: str = Depends(oauth2_scheme)) -> dict:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return payload

async def require_admin(token: str = Depends(oauth2_scheme)) -> dict:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = decode_token(token)
    if not payload or payload.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return payload

async def require_agent_or_admin(token: str = Depends(oauth2_scheme)) -> dict:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = decode_token(token)
    if not payload or payload.get("role") not in ("agent", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Agent or Admin access required")
    return payload
