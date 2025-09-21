# Local Link Shortener

## Description

A local URL shortener service built for learning and development purposes. This project demonstrates:
- RESTful API design with FastAPI
- Database integration with PostgreSQL
- Containerized development with Docker
- Modern Python tooling with uv

The service generates unique short URLs for every submission, enabling better analytics and tracking compared to deterministic hashing approaches.

The service generates a base URL: https://shorten.com followed 8 bits characters.
Thanks to 8 bits charaters with random 8 characters length string we get: 8^37 = 2.5961484e+33 shortened URLs.

## Architecture

```mermaid
architecture-beta
    group api(cloud)[Local URL Shortener]

    service client(internet)[Client] in api
    service server(server)[API] in api
    service db(database)[Database] in api
    service disk(disk)[Storage] in api

    server:L -- R:client
    db:L -- R:server
    disk:T -- B:db
```

## Functional flow

```mermaid
sequenceDiagram

rect green
Note Right of Client: Create shortened URL
Client->>Server: POST /api/v1/shorten {"url": "https://www.example.com/very/long/url"}
Server->>Client: 200 {"shortened_url": "http://localhost:8000/abcd1234"}
end

rect green
Note Right of Client: Retrieve shortened URL
Client->>Server: GET /api/v1/abcd1234
Server->>Client: 302 Location: https://www.example.com/very/long/url
end

rect yellow
Note Right of Client: Retrieve missing shortened URL 
Client->>Server: GET /api/v1/missing1
Server->>Client: 404 Not Found
end
```

## Database model

```mermaid
---
title: URL Shortener Model
---
erDiagram
URLS {
    uuid id PK "Auto-generated UUID primary key for unique identification"
    text url "Original long URL (TEXT, not null)"
    varchar(8) shortened_url "8-character alphanumeric code (VARCHAR(8), unique, not null)"
    timestamptz created_at "Timestamp of creation"
    timestamptz updated_at "Timestamp of update"
}
```

## API Design

### Routes

```
/api/v1/shorten
METHOD: POST
ROUTE: /api/v1/shorten
BODY:
    url: string
RESPONSE:
    200: {"shortened_url": "https://shorten.com/abcd1234"}
```

```
GET /api/v1/<urL>
METHOD: GET
ROUTE: /api/v1/<url>
RESPONSE:
    302: redirect to <url>
    404: URL Not Found
```


## Prerequisites

- Docker & Docker Compose
- Python 3.13+ (if running locally)
- uv package manager


## Quick Start

### Using Docker (Recommended)
```bash
# Clone the repository
git clone https://github.com/yourusername/local-link-shortener.git
cd local-link-shortener

# Start services
docker-compose up --watch [-d]

# API will be available at http://localhost:8000
```

### Local Development

```bash
# Install dependencies
uv sync

# Set up environment variables
cp .env.example .env

# Run database migrations
uv run alembic upgrade head

# Start development server
uv run fastapi dev app/main.py
```

## Usage Examples

### Shorten a URL
```bash
curl -X POST "http://localhost:8000/api/v1/shorten" \
     -H "Content-Type: application/json" \
     -d '{"url": "https://www.example.com/very/long/url"}'
```

### Access shorten URL
```bash
curl -L "http://localhost:8000/abcd1234"
```

## Development

### Running Tests

```bash
uv run pytest
```

### Code Formatting

```bash
uv run ruff check .
uv run ruff format .
```

### Database migrations

```bash
# Create new migration
uv run alembic revision --autogenerate -m "description"

# Apply migrations
uv run alembic upgrade head
```

## Configuration

The application uses a unified configuration system powered by Pydantic Settings that automatically loads settings from environment variables and `.env` files.

### Environment Variables

Key configuration variables:

```bash
# Required
DATABASE_URL=postgres://user:password@localhost:5432/link-shortener

# Optional (with defaults shown)
POOL_SIZE=5                    # Database connection pool size
MAX_OVERFLOW=10               # Max pool overflow connections  
POOL_PRE_PING=true           # Enable connection health checks
DEBUG=false                  # Enable debug mode
ECHO=false                   # Enable SQL query logging

# Additional PostgreSQL settings (auto-populated from DATABASE_URL)
POSTGRES_USER=user
POSTGRES_PASSWORD=password
POSTGRES_DB=link-shortener
```

### Configuration Features

- **Unified Settings**: Single source of truth in `app/config.py`
- **Type Safety**: All settings are type-checked with Pydantic
- **Auto URL Conversion**: Automatically converts database URLs between sync/async formats
- **Environment Priority**: Environment variables override `.env` file values
- **Case Insensitive**: Environment variables are case-insensitive
- **Shared by Migrations**: Alembic migrations use the same configuration

### Usage in Code

```python
from app.config import settings

# Access settings anywhere in your code
print(f"Database URL: {settings.database_url}")
print(f"Async URL: {settings.async_database_url}")  
print(f"Sync URL: {settings.sync_database_url}")
print(f"Pool size: {settings.pool_size}")
```

## API Documentation

When running, interactive API docs are available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project structure

<tree of the project structure auto-generated>
