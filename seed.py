"""
Run this once to populate the DB with test users and sample records.

    python seed.py

Creates:
    admin    / admin123    (role: admin)
    analyst  / analyst123  (role: analyst)
    viewer   / viewer123   (role: viewer)

Plus 30 random financial records spread across the last 6 months.
"""

import random
from datetime import datetime, timedelta
from database import SessionLocal, engine, Base
from models.user import User
from models.record import FinancialRecord
from utils.hashing import hash_password

# make sure tables exist
Base.metadata.create_all(bind=engine)

CATEGORIES = [
    "salary", "rent", "groceries", "utilities",
    "freelance", "entertainment", "healthcare", "transport",
]


def seed():
    db = SessionLocal()

    if db.query(User).count() > 0:
        print("DB already seeded. Delete finance.db and re-run if you want a fresh start.")
        db.close()
        return

    users = [
        User(
            email="admin@example.com",
            username="admin",
            hashed_password=hash_password("admin123"),
            role="admin",
        ),
        User(
            email="analyst@example.com",
            username="analyst",
            hashed_password=hash_password("analyst123"),
            role="analyst",
        ),
        User(
            email="viewer@example.com",
            username="viewer",
            hashed_password=hash_password("viewer123"),
            role="viewer",
        ),
    ]
    db.add_all(users)
    db.commit()
    for u in users:
        db.refresh(u)

    admin_id = users[0].id
    now = datetime.utcnow()

    records = []
    for i in range(30):
        rec_date = now - timedelta(days=random.randint(0, 180))
        rec_type = random.choice(["income", "expense"])
        records.append(
            FinancialRecord(
                amount=round(random.uniform(50, 5000), 2),
                type=rec_type,
                category=random.choice(CATEGORIES),
                date=rec_date,
                notes=f"Seeded record #{i + 1}",
                created_by=admin_id,
            )
        )

    db.add_all(records)
    db.commit()
    db.close()

    print("Seeded successfully!")
    print("  admin    / admin123")
    print("  analyst  / analyst123")
    print("  viewer   / viewer123")


if __name__ == "__main__":
    seed()
