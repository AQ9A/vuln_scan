"""
Test data seed script for verification tests
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine
from app.models import Base, User, Workspace, Scope, UserRole
from app.security import get_password_hash

def seed_test_data():
    """Seed test users and workspace"""
    db = SessionLocal()
    
    try:
        # Create admin user
        admin = db.query(User).filter(User.email == "admin@vulnscope.test").first()
        if not admin:
            admin = User(
                email="admin@vulnscope.test",
                hashed_password=get_password_hash("Admin123456!"),
                full_name="Admin User",
                is_active=True
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)
            print(f"Created admin user: {admin.email}")
        else:
            print(f"Admin user already exists: {admin.email}")
        
        # Create viewer user
        viewer = db.query(User).filter(User.email == "viewer@vulnscope.test").first()
        if not viewer:
            viewer = User(
                email="viewer@vulnscope.test",
                hashed_password=get_password_hash("Viewer123456!"),
                full_name="Viewer User",
                is_active=True
            )
            db.add(viewer)
            db.commit()
            db.refresh(viewer)
            print(f"Created viewer user: {viewer.email}")
        else:
            print(f"Viewer user already exists: {viewer.email}")
        
        # Create test workspace (must be after admin is created)
        workspace = db.query(Workspace).filter(Workspace.name == "Test Workspace").first()
        if not workspace:
            if not admin:
                raise ValueError("Admin user must be created before workspace")
            workspace = Workspace(
                name="Test Workspace",
                description="Workspace for automated testing",
                created_by=admin.id
            )
            db.add(workspace)
            db.commit()
            db.refresh(workspace)
            print(f"Created workspace: {workspace.name}")
        else:
            print(f"Workspace already exists: {workspace.name}")
        
        # Add admin to workspace as owner
        if admin and workspace:
            from app.models import WorkspaceMember
            member = db.query(WorkspaceMember).filter(
                WorkspaceMember.workspace_id == workspace.id,
                WorkspaceMember.user_id == admin.id
            ).first()
            if not member:
                member = WorkspaceMember(
                    workspace_id=workspace.id,
                    user_id=admin.id,
                    role=UserRole.OWNER
                )
                db.add(member)
                print(f"Added admin as owner to workspace")
        
        # Add viewer to workspace as viewer
        if viewer and workspace:
            from app.models import WorkspaceMember
            member = db.query(WorkspaceMember).filter(
                WorkspaceMember.workspace_id == workspace.id,
                WorkspaceMember.user_id == viewer.id
            ).first()
            if not member:
                member = WorkspaceMember(
                    workspace_id=workspace.id,
                    user_id=viewer.id,
                    role=UserRole.VIEWER
                )
                db.add(member)
                print(f"Added viewer as viewer to workspace")
        
        # Add scope rules for test target
        if workspace:
            # Allow test-target (with private IPs allowed for test environment)
            scope1 = db.query(Scope).filter(
                Scope.workspace_id == workspace.id,
                Scope.domain_pattern == "test-target"
            ).first()
            if not scope1:
                scope1 = Scope(
                    workspace_id=workspace.id,
                    domain_pattern="test-target",
                    allow_private_ips=True,  # Allow private IPs for test target in docker network
                    cidr_block="172.18.0.0/16"  # Docker network CIDR for test environment
                )
                db.add(scope1)
                print(f"Added scope rule: test-target (with private IPs allowed)")
            else:
                # Update existing scope to allow private IPs
                scope1.allow_private_ips = True
                if not scope1.cidr_block:
                    scope1.cidr_block = "172.18.0.0/16"
                print(f"Updated scope rule: test-target (with private IPs allowed)")
            
            # Allow localtest.me wildcard
            scope2 = db.query(Scope).filter(
                Scope.workspace_id == workspace.id,
                Scope.domain_pattern == "*.localtest.me"
            ).first()
            if not scope2:
                scope2 = Scope(
                    workspace_id=workspace.id,
                    domain_pattern="*.localtest.me",
                    allow_private_ips=False
                )
                db.add(scope2)
                print(f"Added scope rule: *.localtest.me")
        
        db.commit()
        print("Test data seeded successfully!")
        
    except Exception as e:
        db.rollback()
        print(f"Error seeding test data: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_test_data()

