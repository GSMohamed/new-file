from app.db.session import SessionLocal, init_db
from app.services.auth_service import create_user, get_by_email

def seed_users():
    init_db()
    db = SessionLocal()
    
    users = [
        {"email": "admin@analyzer.com", "display_name": "System Admin", "password": "admin", "role": "admin"},
        {"email": "manager@analyzer.com", "display_name": "General Manager", "password": "password", "role": "manager"},
        {"email": "analyst@analyzer.com", "display_name": "Data Analyst", "password": "password", "role": "analyst"},
        {"email": "employee@analyzer.com", "display_name": "Regular Employee", "password": "password", "role": "employee"},
    ]
    
    for u in users:
        existing = get_by_email(db, u["email"])
        if not existing:
            create_user(db, email=u["email"], display_name=u["display_name"], password=u["password"], role=u["role"])
            print(f"Created user: {u['email']}")
        else:
            print(f"User already exists: {u['email']}")
            
    db.close()

if __name__ == "__main__":
    seed_users()
