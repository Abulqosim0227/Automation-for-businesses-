> **RULES — READ BEFORE EVERY FILE**
> 1. Never write code without asking permission first. Explain what you will write and why before writing it.
> 2. After writing code, explain it, then ask permission before moving to the next function/file.
> 3. State which file you are starting with before touching it.
> 4. Code must be: clean, fast, understandable. No unnecessary comments. No emojis. No bloat.
> 5. Shorter and cleaner is better than longer. Every line must earn its place.
> 6. Top priority: privacy and security. Users' data depends on us.
> 7. Check your own code after writing it. Alert on any concerns.
> 8. Never skip or forget these rules.

# 10 — Deployment & Production

## Overview
Production deployment guide covering Docker configuration, SSL/HTTPS setup, domain configuration, monitoring, backup strategy, and security hardening.

## Prerequisites
- VPS with 2+ GB RAM, 2 CPU cores (e.g., Hetzner, DigitalOcean, or local Uzbek hosting)
- Domain name pointing to the VPS IP
- Telegram bot token from @BotFather

## Production Docker Compose Changes

Key differences from development:

```yaml
services:
  app:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: bizbot-app
    restart: always
    environment:
      - UVICORN_WORKERS=2
    # No port exposure — Nginx handles incoming traffic
    networks:
      - bizbot-net

  postgres:
    image: postgres:17-alpine
    restart: always
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    # NOT exposed to host
    networks:
      - bizbot-net
    deploy:
      resources:
        limits:
          memory: 512M

  redis:
    image: redis:7-alpine
    restart: always
    command: >
      redis-server
      --maxmemory 128mb
      --maxmemory-policy allkeys-lru
      --requirepass ${REDIS_PASSWORD}
    # NOT exposed to host
    networks:
      - bizbot-net

  nginx:
    image: nginx:alpine
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./certbot/conf:/etc/letsencrypt:ro
      - ./certbot/www:/var/www/certbot:ro
    depends_on:
      - app
    networks:
      - bizbot-net

  certbot:
    image: certbot/certbot
    volumes:
      - ./certbot/conf:/etc/letsencrypt
      - ./certbot/www:/var/www/certbot
    entrypoint: "/bin/sh -c 'trap exit TERM; while :; do certbot renew; sleep 12h; done'"
```

## Nginx Configuration

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }

    location / {
        return 301 https://$host$request_uri;
    }
}

server {
    listen 443 ssl;
    server_name yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";

    location / {
        proxy_pass http://app:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## SSL Setup

```bash
# Initial certificate
docker-compose run --rm certbot certonly \
  --webroot --webroot-path=/var/www/certbot \
  -d yourdomain.com --email your@email.com --agree-tos

# Auto-renewal handled by certbot container (every 12h check)
```

## Database Backup Strategy

### Automated Daily Backups
Add to crontab on the host:

```bash
# Daily backup at 03:00 Tashkent time (UTC+5 = 22:00 UTC)
0 22 * * * /opt/bizbot/backup.sh
```

### backup.sh
```bash
#!/bin/bash
BACKUP_DIR="/opt/bizbot/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
FILENAME="bizbot_${TIMESTAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"

# Dump and compress
docker exec bizbot-postgres pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | gzip > "$BACKUP_DIR/$FILENAME"

# Keep only last 30 days
find "$BACKUP_DIR" -name "*.sql.gz" -mtime +30 -delete

echo "Backup completed: $FILENAME"
```

### Restore
```bash
gunzip < backups/bizbot_20260222_030000.sql.gz | \
  docker exec -i bizbot-postgres psql -U "$POSTGRES_USER" "$POSTGRES_DB"
```

## Monitoring

### Health Check Endpoint
Built into FastAPI:

```python
@app.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "healthy", "db": "ok", "timestamp": datetime.now().isoformat()}
    except Exception as e:
        return JSONResponse(status_code=503, content={"status": "unhealthy", "error": str(e)})
```

### Log Monitoring
```bash
# View app logs
docker-compose logs -f app

# View last 100 lines
docker-compose logs --tail=100 app
```

### Uptime Monitoring
Use a free service like UptimeRobot or Healthchecks.io to ping `/health` every 5 minutes.

## Security Hardening Checklist

- [ ] Change all default passwords in `.env`
- [ ] Use strong `SECRET_KEY` (64+ random characters)
- [ ] Use strong `TELEGRAM_WEBHOOK_SECRET` (32+ random characters)
- [ ] PostgreSQL not exposed to host (no ports mapping)
- [ ] Redis not exposed to host + password protected
- [ ] Redis `requirepass` set in production
- [ ] Nginx with SSL/TLS only (redirect HTTP → HTTPS)
- [ ] Security headers (X-Frame-Options, X-Content-Type-Options, etc.)
- [ ] Rate limiting on API endpoints
- [ ] Telegram webhook secret token verified
- [ ] Payment webhook signatures verified
- [ ] All DB queries scoped by business_id
- [ ] No sensitive data in logs (mask tokens, passwords)
- [ ] Regular backups tested with restore

## Environment Variables (Production)

```bash
# Generate strong secrets
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

## Scaling Notes

For handling more businesses (1000+):
- Increase `pool_size` in SQLAlchemy engine (default 20)
- Add read replicas for PostgreSQL
- Increase Redis maxmemory
- Add uvicorn workers (`UVICORN_WORKERS=4`)
- Consider CDN for any static assets

For this MVP (targeting <500 businesses), the single-node Docker Compose setup is sufficient.
