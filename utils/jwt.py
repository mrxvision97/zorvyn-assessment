from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone
from typing import Optional

SECRET_KEY = "change-this-in-production-please"
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60 * 24  # tokens last 24h — fine for this use case


def make_token(user_id: int, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
