from app.database import SessionLocal
from app.models import User
from app.security import verify_password, get_password_hash

db = SessionLocal()
user = db.query(User).filter(User.email == 'aq9@hotmail.com').first()

if user:
    print(f"User found: {user.email}")
    print(f"Current hash: {user.hashed_password[:50]}...")
    print(f"Testing password verification...")
    result = verify_password('Aas51580155*', user.hashed_password)
    print(f"Password correct: {result}")
    
    if not result:
        print("\nPassword doesn't match. Updating password hash...")
        new_hash = get_password_hash('Aas51580155*')
        user.hashed_password = new_hash
        db.commit()
        print("Password hash updated!")
        print(f"New hash: {new_hash[:50]}...")
        print(f"Verifying new hash: {verify_password('Aas51580155*', new_hash)}")
else:
    print("User not found!")

db.close()

