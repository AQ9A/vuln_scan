from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, workspaces, scans, findings, reports, findings_dismissal, metrics
from app.database import engine, Base
from app.config import settings
import os

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="VulnScope API",
    description="Production-grade vulnerability scanning platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware - only allow wide CORS in dev/test environments
# In production, restrict to specific origins
if settings.ENVIRONMENT in ["dev", "development", "test"]:
    # Dev/test: allow localhost and 127.0.0.1 for E2E testing
    cors_origins = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
    ]
else:
    # Production: restrict to specific allowed origins (configure via env)
    cors_origins = os.getenv("CORS_ORIGINS", "").split(",") if os.getenv("CORS_ORIGINS") else []

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
# v1 API routes (for compatibility)
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(workspaces.router, prefix="/api/v1/workspaces", tags=["workspaces"])
app.include_router(scans.router, prefix="/api/v1/scans", tags=["scans"])
app.include_router(findings.router, prefix="/api/v1/findings", tags=["findings"])
app.include_router(findings_dismissal.router, prefix="/api/v1/findings", tags=["findings"])
app.include_router(reports.router, prefix="/api/v1/reports", tags=["reports"])
app.include_router(metrics.router, prefix="/api/v1/metrics", tags=["metrics"])

# Legacy routes (without v1) for backward compatibility
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(workspaces.router, prefix="/api/workspaces", tags=["workspaces"])
app.include_router(scans.router, prefix="/api/scans", tags=["scans"])
app.include_router(findings.router, prefix="/api/findings", tags=["findings"])
app.include_router(findings_dismissal.router, prefix="/api/findings", tags=["findings"])
app.include_router(reports.router, prefix="/api/reports", tags=["reports"])
app.include_router(metrics.router, prefix="/api/metrics", tags=["metrics"])


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.get("/api/v1/health")
async def api_health_check():
    """API health check endpoint for testing"""
    return {"status": "healthy", "api_version": "1.0.0"}


@app.get("/")
async def root():
    return {"message": "VulnScope API", "version": "1.0.0"}


# E2E seed: ensure admin user exists when E2E_SEED=true
# Only runs in dev/test environments for security
if settings.E2E_SEED and settings.ENVIRONMENT in ["dev", "development", "test"]:
    from app.database import SessionLocal
    from app.models import User
    from app.security import get_password_hash
    
    def seed_e2e_user():
        """Idempotent seed of admin user for E2E tests"""
        db = SessionLocal()
        try:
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
                print("✓ E2E: Created admin user (admin@vulnscope.test)")
            else:
                # Update password in case it changed (idempotent)
                admin.hashed_password = get_password_hash("Admin123456!")
                admin.is_active = True
                db.commit()
                print("✓ E2E: Admin user already exists, password updated")
        except Exception as e:
            db.rollback()
            print(f"✗ E2E seed error: {e}")
        finally:
            db.close()
    
    # Seed on startup
    seed_e2e_user()

