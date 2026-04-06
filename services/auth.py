from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from models.user import User
from utils.hashing import verify_password
from utils.jwt import make_token


def login(db: Session, username: str, password: str) -> dict:
    """Authenticate a user and hand back a JWT. Fails with 401 if credentials are wrong."""
    user = db.query(User).filter(User.username == username, User.is_active == True).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )

    token = make_token(user.id, user.role)
    return {"access_token": token, "token_type": "bearer"}
