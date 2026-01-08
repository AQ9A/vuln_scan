"""
Seed script to create demo workspace and user.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.database import SessionLocal
from app.models import User, Workspace, WorkspaceMember, Scope, UserRole
from app.security import get_password_hash

def seed_database():
    """Seed database with demo data."""
    db = SessionLocal()
    
    try:
        # Create demo user
        demo_user = db.query(User).filter(User.email == "demo@vulnscope.com").first()
        if not demo_user:
            demo_user = User(
                email="demo@vulnscope.com",
                hashed_password=get_password_hash("demo123456"),
                full_name="Demo User",
                is_active=True
            )
            db.add(demo_user)
            db.commit()
            db.refresh(demo_user)
            print(f"Created demo user: {demo_user.email}")
        else:
            print(f"Demo user already exists: {demo_user.email}")
        
        # Create demo workspace
        demo_workspace = db.query(Workspace).filter(Workspace.name == "Demo Workspace").first()
        if not demo_workspace:
            demo_workspace = Workspace(
                name="Demo Workspace",
                description="Demo workspace for testing VulnScope",
                created_by=demo_user.id
            )
            db.add(demo_workspace)
            db.commit()
            db.refresh(demo_workspace)
            print(f"Created demo workspace: {demo_workspace.name}")
            
            # Add user as owner
            member = WorkspaceMember(
                workspace_id=demo_workspace.id,
                user_id=demo_user.id,
                role=UserRole.OWNER
            )
            db.add(member)
            
            # Add example scope (example.com and subdomains)
            scope = Scope(
                workspace_id=demo_workspace.id,
                domain_pattern="*.example.com",
                allow_private_ips=False
            )
            db.add(scope)
            
            # Add another scope for localhost testing (if needed)
            scope_local = Scope(
                workspace_id=demo_workspace.id,
                domain_pattern="localhost",
                allow_private_ips=True
            )
            db.add(scope_local)
            
            db.commit()
            print("Created demo workspace scopes")
        else:
            print(f"Demo workspace already exists: {demo_workspace.name}")
        
        print("\nDemo credentials:")
        print("Email: demo@vulnscope.com")
        print("Password: demo123456")
        print("\nNote: Update workspace scope to include your authorized test targets!")
        
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()

