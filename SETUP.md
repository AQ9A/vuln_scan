# VulnScope Setup Guide

## Quick Start

1. **Clone and navigate to the project:**
```bash
cd test
```

2. **Start all services:**
```bash
docker compose up --build
```

This will:
- Start PostgreSQL database
- Start Redis
- Start FastAPI backend (runs migrations and seeds data)
- Start Celery worker
- Start Next.js frontend

3. **Access the application:**
- Frontend: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Default Credentials

After first startup:
- Email: `demo@vulnscope.com`
- Password: `demo123456`

## First Steps

1. **Login** with the demo credentials
2. **Create or select a workspace**
3. **Add scope rules** to your workspace:
   - Go to workspace settings
   - Add domain patterns (e.g., `*.example.com` or `example.com`)
   - Optionally add CIDR blocks
   - Enable "Allow Private IPs" if testing localhost/internal networks
4. **Start a scan:**
   - Click "New Scan"
   - Enter an authorized target URL
   - Select scan modules
   - Start scan
5. **Review findings:**
   - View real findings with evidence
   - Export professional reports

## Development

### Backend Development

```bash
cd services/api
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL="postgresql://vulnscope:vulnscope_dev@localhost:5432/vulnscope"
export REDIS_URL="redis://localhost:6379/0"
export SECRET_KEY="dev-secret-key"

# Run migrations
alembic upgrade head

# Seed database
python seed.py

# Run server
uvicorn app.main:app --reload
```

### Frontend Development

```bash
cd apps/web
npm install
npm run dev
```

### Worker Development

```bash
cd services/worker
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Set environment variables (same as backend)
export DATABASE_URL="..."
export REDIS_URL="..."

# Run worker
celery -A app.celery_app worker --loglevel=info
```

## Database Migrations

```bash
cd services/api
alembic revision --autogenerate -m "description"
alembic upgrade head
```

## Troubleshooting

### Database connection errors
- Ensure PostgreSQL is running: `docker compose ps`
- Check database credentials in docker-compose.yml

### Worker not processing tasks
- Check Redis is running: `docker compose ps`
- Check worker logs: `docker compose logs worker`

### Frontend not connecting to API
- Check NEXT_PUBLIC_API_URL in apps/web/.env.local
- Ensure CORS is configured in services/api/app/main.py

## Production Deployment

⚠️ **Important for production:**

1. Change `SECRET_KEY` in docker-compose.yml
2. Use strong database passwords
3. Configure proper CORS origins
4. Set up SSL/TLS for API and frontend
5. Use environment variables for all secrets
6. Review and update security settings

## Security Notes

- All scans require workspace scope validation
- Private IPs are blocked by default
- SSRF protection is enabled
- Rate limiting is enforced
- Secrets are automatically redacted in evidence

See [SECURITY.md](./SECURITY.md) for detailed security policies.

