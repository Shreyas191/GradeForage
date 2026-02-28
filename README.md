# AutoGrader — Intelligent Automated Grading System

A production-ready web application that automatically grades student assignment submissions by comparing them against predefined reference files. Built with **Django REST Framework**, **React**, **Celery**, **Redis**, and **PostgreSQL**, the system supports both text-based and code-based grading with asynchronous processing.

---

## Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌──────────────┐
│   React SPA  │────▶│  nginx (proxy)   │────▶│  Django API  │
│  (Frontend)  │     │  Port 3000       │     │  Port 8000   │
└─────────────┘     └──────────────────┘     └──────┬───────┘
                                                     │
                           ┌─────────────────────────┼─────────────────┐
                           │                         │                 │
                    ┌──────▼──────┐           ┌──────▼──────┐  ┌──────▼──────┐
                    │    Redis    │           │ PostgreSQL  │  │   Celery    │
                    │  (Broker)   │◀──────────│  (Database) │  │  (Worker)   │
                    │  Port 6379  │           │  Port 5432  │  │  (Grading)  │
                    └─────────────┘           └─────────────┘  └─────────────┘
```

### Request Flow

1. **Student uploads a file** via the React frontend
2. **nginx** proxies the request to the Django backend
3. **Django** validates the file, saves the Submission record, and pushes a grading task to the **Redis** message queue
4. **API returns immediately** with HTTP 202 and a task ID (non-blocking)
5. **Celery worker** picks up the task from Redis, runs the grading logic, saves the `GradeResult` to **PostgreSQL**, and sends a **WebSocket** notification
6. **Frontend receives** the real-time update via WebSocket and displays the grade

---

## Grading Logic

### Text-Based (.txt, .pdf)

| Metric | Weight | Description |
|--------|--------|-------------|
| TF-IDF Cosine Similarity | 50% | Semantic/topical similarity via TF-IDF vectors |
| Levenshtein Distance | 30% | Character-level edit distance |
| Keyword Coverage | 20% | Presence of key terms from reference |

**Grade Scale**: A (≥90%) · B (≥75%) · C (≥60%) · D (<60%)  
**Plagiarism Flag**: Triggered at >95% similarity

### Code-Based (.py, .java)

| Component | Weight | Description |
|-----------|--------|-------------|
| Functional Correctness | 70% | Test case pass rate via sandboxed execution |
| AST Structural Similarity | 20% | Node-type distribution comparison |
| Code Similarity | 10% | SequenceMatcher on normalized source |

**Plagiarism Penalty**: 50% score reduction if similarity >85%

---

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Git

### Launch

```bash
git clone <repository-url>
cd AutoGrader
docker-compose up --build
```

Wait for all services to start, then open: **http://localhost:3000**

### Default Credentials

| Role | Email | Password |
|------|-------|----------|
| Instructor | admin@autograder.com | admin123 |

Register as a student through the UI, then log in to submit assignments.

---

## API Endpoints

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/api/auth/register/` | Register new user | Public |
| POST | `/api/auth/login/` | Get JWT tokens | Public |
| POST | `/api/auth/refresh/` | Refresh access token | Public |
| GET | `/api/auth/profile/` | Get user profile | JWT |
| GET | `/api/assignments/` | List all assignments | JWT |
| POST | `/api/assignments/` | Create assignment | Instructor |
| POST | `/api/submissions/` | Upload file for grading | JWT |
| GET | `/api/submissions/list/` | List user submissions | JWT |
| GET | `/api/submissions/<id>/` | Get submission + result | JWT |
| GET | `/api/submissions/<id>/status/` | Check grading status | JWT |
| WS | `/ws/grading/` | Real-time grading updates | Auth |

---

## Project Structure

```
AutoGrader/
├── backend/
│   ├── autograder/          # Django project config
│   │   ├── settings.py      # All settings with env vars
│   │   ├── celery.py        # Celery app initialization
│   │   └── asgi.py          # ASGI + WebSocket routing
│   ├── accounts/            # User model + JWT auth
│   ├── assignments/         # Core grading app
│   │   ├── models.py        # Assignment, Submission, GradeResult
│   │   ├── views.py         # REST API endpoints
│   │   ├── tasks.py         # Celery grading task
│   │   ├── consumers.py     # WebSocket consumer
│   │   └── grading/
│   │       ├── text_grader.py   # TF-IDF + Levenshtein + keywords
│   │       └── code_grader.py   # Test cases + AST + plagiarism
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/           # Login, Dashboard, Upload, Result
│   │   ├── components/      # Navbar, SubmissionCard, GradeBreakdown
│   │   ├── context/         # Auth state management
│   │   └── api/             # Axios with JWT interceptors
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml       # All 5 services
└── README.md
```

---

## Scaling Guide

### Horizontal Scaling Strategy

#### 1. Celery Workers (Grading Throughput)
Scale grading capacity by adding more Celery workers — each is stateless.

```bash
# Run 3 worker containers
docker-compose up --scale celery=3
```

Each worker processes grading tasks independently from the Redis queue.

#### 2. Django Backend (API Throughput)
Add more backend instances behind a load balancer:

```bash
docker-compose up --scale backend=3
```

Use nginx upstream or a cloud load balancer to distribute traffic.

#### 3. Database Scaling
- **Read replicas**: Separate read-heavy queries (submission list) from writes
- **Connection pooling**: Use PgBouncer for efficient connection reuse
- **Indexing**: Models include indexes on frequently queried fields

#### 4. Redis Scaling
- **Redis Cluster**: For high-throughput message brokering
- **Redis Sentinel**: For high availability with automatic failover

### Performance Targets

| Metric | Target | Architecture Support |
|--------|--------|---------------------|
| Concurrent submissions | 10,000+ | Multiple Celery workers |
| API response time | <200ms | Async task dispatch, no blocking |
| Grading throughput | 4 tasks/worker/min | Worker concurrency + scaling |
| WebSocket connections | Unlimited | Redis channel layer |

---

## Security Measures

| Layer | Protection |
|-------|-----------|
| File Upload | Extension whitelist, size limits (10MB) |
| Authentication | JWT with refresh token rotation |
| Code Execution | Subprocess sandbox with timeout (10s), no shell=True |
| Reference Files | Stored in protected path, never exposed via API |
| API Access | Role-based permissions (student vs instructor) |
| CORS | Configured allowed origins whitelist |

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DJANGO_SECRET_KEY` | dev key | Django secret key |
| `DJANGO_DEBUG` | True | Debug mode |
| `POSTGRES_DB` | autograder | Database name |
| `POSTGRES_USER` | autograder | Database user |
| `POSTGRES_PASSWORD` | autograder_pass | Database password |
| `REDIS_URL` | redis://redis:6379/0 | Redis connection |
| `CELERY_BROKER_URL` | redis://redis:6379/1 | Celery broker |
| `CORS_ALLOWED_ORIGINS` | localhost:3000,5173 | Allowed CORS origins |

---

## Development

```bash
# Backend (local)
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver

# Celery worker (local)
celery -A autograder worker -l info

# Frontend (local)
cd frontend
npm install
npm run dev
```

---

## License

MIT
