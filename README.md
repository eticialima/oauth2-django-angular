# OAuth2 Django + Angular

OAuth2 authentication system using Django OAuth Toolkit (CAS server) and Django + Angular client application.

![Application Preview](preview.png)

## Architecture

```
┌─────────────────┐
│  ClientApp      │  Angular 16 - Web Interface
│  (port 4200)    │  
└────────┬────────┘
         │ HTTP
         ▼
┌─────────────────┐
│  ServerApp      │  Django - OAuth2 Client API
│  (port 8001)    │  Validates tokens with ServerCas
└────────┬────────┘
         │ OAuth2
         ▼
┌─────────────────┐
│  ServerCas      │  Django OAuth Toolkit - CAS
│  (port 9004)    │  Issues OAuth2 tokens
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  PostgreSQL     │  CAS database
└─────────────────┘
```

## Quick Start

### Prerequisites
- Python 3.12+
- Node.js 16+
- Docker & Docker Compose

### Setup

```bash
# 1. Python environment
python -m venv .venv
source .venv/Scripts/activate  # Windows Git Bash
pip install -r ServerApp/requirements.txt

# 2. Reset databases (creates admin user)
chmod +x reset_databases.sh
./reset_databases.sh

# 3. Start services
cd ServerCas && docker compose up -d
cd ../ServerApp && python manage.py runserver 0.0.0.0:8001
cd ../ClientApp && npm start
```

Access: **http://localhost:4200**  
Login: **admin / 123**

## Configuration

### ServerCas
Copy `ServerCas/.env.example` → `ServerCas/.env` (default values work)

### ServerApp
Copy `ServerApp/.env.example` → `ServerApp/.env` (default values work)

## Useful Commands

```bash
# View logs
cd ServerCas && docker compose logs -f

# Reset everything
./reset_databases.sh

# Create new user
cd ServerCas && docker compose exec serveroauth python manage.py createsuperuser

# Django admin
http://127.0.0.1:9004/admin/
```

## API Endpoints

**ServerApp (8001)**
- `POST /api/oauth/auth-url/` - Get login URL
- `POST /api/oauth/token-exchange/` - Exchange code for token
- `GET /api/oauth/user-info/` - User info (requires auth)
- `POST /api/oauth/logout/` - Logout

**ServerCas (9004)**
- `GET /api/oauth/login/` - Login page
- `POST /api/oauth/token-exchange/` - Token exchange
- `GET /api/oauth/user-info/` - User info
- `GET /admin/` - Admin panel

## Troubleshooting

- **Can't login?** Use `admin` / `123` (username, not email)
- **ServerApp not responding?** Check port 8001 and .env file
- **ServerCas error 500?** Check logs: `docker compose logs serveroauth`
- **Token expired?** Access tokens expire in 10 minutes, login again