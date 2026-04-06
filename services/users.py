from sqlalchemy.orm import Session
from fastapi import HTTPException
from models.user import User
from schemas.user import UserCreate, UserUpdate
from utils.hashing import hash_password


def get_users(db: Session):
    """Return all users, active or not."""
    return db.query(User).all()


def get_user(db: Session, user_id: int) -> User:
    """Fetch one user by ID. 404 if missing."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def create_user(db: Session, data: UserCreate) -> User:
    """Create a new user. Rejects duplicate email or username."""
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=409, detail="Username already taken")

    user = User(
        email=data.email,
        username=data.username,
        hashed_password=hash_password(data.password),
        role=data.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, user_id: int, data: UserUpdate) -> User:
    """Patch user fields. Only sends what changed."""
    user = get_user(db, user_id)

    for field, val in data.model_dump(exclude_none=True).items():
        setattr(user, field, val)

    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: int):
    """Hard delete a user. Admin-only, enforced at the router level."""
    user = get_user(db, user_id)
    db.delete(user)
    db.commit()
