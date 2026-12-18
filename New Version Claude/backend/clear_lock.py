import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app.db.session import SessionLocal
from app.models.user import User

db = SessionLocal()
user = db.query(User).filter_by(email='admin@example.com').first()
if user:
    user.locked_until = None
    user.failed_attempts = 0
    db.commit()
    print('Lock cleared')
else:
    print('User not found')
db.close()
