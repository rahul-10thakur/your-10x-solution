from __future__ import annotations

import base64, hashlib, hmac, json, os, time

_SECRET = os.environ.get("STUDYFLOW_JWT_SECRET") or base64.urlsafe_b64encode(os.urandom(32)).decode()

def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return base64.urlsafe_b64encode(salt + digest).decode()

def verify_password(password: str, stored: str) -> bool:
    try:
        raw = base64.urlsafe_b64decode(stored.encode())
        return hmac.compare_digest(raw[16:], hashlib.pbkdf2_hmac("sha256", password.encode(), raw[:16], 200_000))
    except Exception:
        return False

def create_token(user_id: int, expires_in: int = 3600) -> str:
    header = base64.urlsafe_b64encode(json.dumps({"alg":"HS256","typ":"JWT"}, separators=(",", ":")).encode()).decode().rstrip("=")
    payload = base64.urlsafe_b64encode(json.dumps({"sub":str(user_id),"exp":int(time.time())+expires_in}, separators=(",", ":")).encode()).decode().rstrip("=")
    message = f"{header}.{payload}"
    signature = base64.urlsafe_b64encode(hmac.new(_SECRET.encode(), message.encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return f"{message}.{signature}"

def decode_token(token: str) -> int:
    header, payload, signature = token.split(".")
    message = f"{header}.{payload}"
    expected = base64.urlsafe_b64encode(hmac.new(_SECRET.encode(), message.encode(), hashlib.sha256).digest()).decode().rstrip("=")
    if not hmac.compare_digest(signature, expected): raise ValueError("Invalid token")
    data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    if int(data["exp"]) <= int(time.time()): raise ValueError("Expired token")
    return int(data["sub"])
