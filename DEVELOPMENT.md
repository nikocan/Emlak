# Emlak Development Guide

## Quick Start

### Using the Start Script (Recommended)
```bash
./start.sh
```

This will:
1. Check Docker is running
2. Create .env files if needed
3. Start all Docker containers
4. Wait for PostgreSQL to be ready
5. Run database migrations
6. Optionally seed with sample data

### Manual Setup

#### 1. Environment Setup
```bash
# Backend
cp backend/.env.example backend/.env

# Frontend
cp frontend/.env.local.example frontend/.env.local
```

#### 2. Start Services
```bash
docker-compose up -d
```

#### 3. Run Migrations
```bash
docker-compose exec backend alembic upgrade head
```

#### 4. Seed Database (Optional)
```bash
docker-compose exec backend python scripts/seed_db.py 100
```

---

## Development Workflow

### Backend Development

#### Access Backend Container
```bash
docker-compose exec backend bash
```

#### Run Tests
```bash
docker-compose exec backend pytest
```

#### Create New Migration
```bash
docker-compose exec backend alembic revision --autogenerate -m "description"
```

#### Apply Migrations
```bash
docker-compose exec backend alembic upgrade head
```

#### Rollback Migration
```bash
docker-compose exec backend alembic downgrade -1
```

### Frontend Development

#### Install New Package
```bash
cd frontend
npm install package-name
```

#### Build for Production
```bash
docker-compose exec frontend npm run build
```

### Scraping

#### Trigger Manual Scrape
```bash
curl -X POST "http://localhost:8000/api/scraper/scrape" \
  -H "Content-Type: application/json" \
  -d '{
    "city": "istanbul",
    "district": "kadikoy",
    "listing_type": "sale",
    "property_type": "apartment",
    "max_pages": 2
  }'
```

#### View Scraper Logs
```bash
docker-compose logs -f celery
```

---

## Database Management

### Access PostgreSQL
```bash
docker-compose exec postgres psql -U emlak -d emlak
```

### Useful SQL Queries

#### Count Properties by Source
```sql
SELECT source, COUNT(*) FROM properties GROUP BY source;
```

#### Average Price by District
```sql
SELECT district, AVG(price) as avg_price 
FROM properties 
WHERE is_active = true 
GROUP BY district 
ORDER BY avg_price DESC;
```

#### Properties in Polygon
```sql
SELECT COUNT(*) 
FROM properties 
WHERE ST_Contains(
    ST_GeomFromText('POLYGON((28.9 41.0, 29.1 41.0, 29.1 41.1, 28.9 41.1, 28.9 41.0))', 4326),
    location
);
```

### Backup & Restore

#### Backup
```bash
docker-compose exec postgres pg_dump -U emlak emlak > backup.sql
```

#### Restore
```bash
cat backup.sql | docker-compose exec -T postgres psql -U emlak -d emlak
```

---

## Celery Tasks

### Start Celery Worker
```bash
docker-compose up -d celery
```

### Monitor Tasks
```bash
docker-compose exec celery celery -A app.tasks.celery inspect active
```

### Trigger Periodic Scraping
```bash
docker-compose exec backend python -c "from app.tasks.scraping_tasks import scrape_all_cities; scrape_all_cities.delay()"
```

---

## Debugging

### View All Logs
```bash
docker-compose logs -f
```

### View Specific Service Logs
```bash
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f postgres
```

### Restart Service
```bash
docker-compose restart backend
```

### Rebuild Container
```bash
docker-compose up -d --build backend
```

---

## Production Deployment

### Build Production Images
```bash
docker-compose -f docker-compose.prod.yml build
```

### Environment Variables for Production
Update these in your `.env` files:

#### Backend
```env
DEBUG=False
SECRET_KEY=<strong-random-secret-key>
DATABASE_URL=postgresql://user:pass@host:5432/dbname
BACKEND_CORS_ORIGINS=["https://yourdomain.com"]
```

#### Frontend
```env
NEXT_PUBLIC_API_URL=https://api.yourdomain.com
```

### SSL/HTTPS
Add nginx reverse proxy for SSL termination.

---

## Troubleshooting

### Port Already in Use
```bash
# Find process using port
lsof -i :3000
lsof -i :8000

# Kill process
kill -9 <PID>
```

### Database Connection Issues
```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Restart PostgreSQL
docker-compose restart postgres

# Check logs
docker-compose logs postgres
```

### Frontend Not Loading
```bash
# Clear Next.js cache
rm -rf frontend/.next

# Reinstall dependencies
docker-compose exec frontend npm install

# Rebuild
docker-compose up -d --build frontend
```

### Scraper Not Working
```bash
# Check Playwright installation
docker-compose exec backend playwright install chromium

# Test scraper manually
docker-compose exec backend python -c "
from app.scrapers import SahibindenScraper
import asyncio
scraper = SahibindenScraper()
print(asyncio.run(scraper.scrape_listings('istanbul', 'kadikoy', max_pages=1)))
"
```

---

## Performance Optimization

### Database Indexes
Already created via migrations. Check with:
```sql
\di properties
```

### Redis Caching
Add caching layer for frequently accessed data.

### Database Connection Pooling
Adjust in `backend/app/core/database.py`:
```python
engine = create_engine(
    DATABASE_URL,
    pool_size=20,  # Increase for high load
    max_overflow=40
)
```

---

## API Testing

### Using curl
```bash
# Search properties
curl "http://localhost:8000/api/properties/search?city=istanbul&min_price=1000000&max_price=5000000"

# Get statistics
curl "http://localhost:8000/api/properties/stats/overview"
```

### Using httpie
```bash
# Install httpie
pip install httpie

# Search
http GET "http://localhost:8000/api/properties/search" city==istanbul
```

---

## Monitoring

### Health Check
```bash
curl http://localhost:8000/health
```

### Database Size
```sql
SELECT pg_size_pretty(pg_database_size('emlak'));
```

### Table Sizes
```sql
SELECT 
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

---

## Contributing

1. Create a new branch
2. Make changes
3. Run tests
4. Submit pull request

### Code Style

#### Python (Backend)
```bash
# Format with black
docker-compose exec backend black app/

# Lint with flake8
docker-compose exec backend flake8 app/
```

#### TypeScript (Frontend)
```bash
# Lint
docker-compose exec frontend npm run lint

# Format with prettier (if configured)
docker-compose exec frontend npm run format
```
