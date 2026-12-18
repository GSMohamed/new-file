import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.services.auth_service import create_user, get_by_email

db = SessionLocal()
email = "admin@example.com"
password = "admin"

user = get_by_email(db, email)
if not user:
    create_user(db, email=email, display_name="Admin", password=password, role="admin")
    print(f"Created user {email} with password '{password}'")
else:
    print(f"User {email} already exists")

db.close()
