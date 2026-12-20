# Library Management System (Dockerized)

IT 120 – Integrative Programming and Technologies 2 · Final Project · 1st Semester, 2026–2027

A web-based library system for managing **books**, **members**, and **borrowing and returning**. It runs as two
Docker containers (a Flask web app and a PostgreSQL database) managed with Docker Compose, and it uses the
**Repository** design pattern.

**Group:** Team Spirit  
**Group members:** Edquilag, Glein Ardian · Garay, Aldrin Jode · Soreno, Owen Kliezer

## Features

- **Books:** add, view, search, edit and delete books, and track how many copies are available
- **Members:** register, view, search, edit and delete members, and see each member's borrowing history
- **Loans:** borrow a book (due in 14 days), return it, and see current loans and the full history
- **Dashboard:** totals, copies on loan, and a list of overdue loans
- **Rules:** a book can't be borrowed when no copies are left, a member can have at most 3 books, ISBNs
  and emails can't repeat, and books or members with loan history can't be deleted
- `/health` shows that the web container can reach the database container

## Technologies

| Part             | Technology                          |
|------------------|-------------------------------------|
| Language         | Python 3.12                         |
| Web framework    | Flask 3.1 with Jinja2 templates     |
| Web server       | Gunicorn                            |
| Database         | PostgreSQL 16 (psycopg 3 driver)    |
| Containers       | Docker, Docker Compose              |
| Tests            | pytest                              |

## Architecture

```
Browser ──http://localhost:8000──▶ [ library-web ]  ──library-net──▶ [ library-db ]
                                     Flask + Gunicorn                  PostgreSQL 16
                                     container port 5000               port 5432 (not published)
                                                                          │
                                                                  volume "pgdata"
```

- **web** is built from the `Dockerfile`. Host port 8000 is mapped to container port 5000.
- **db** uses the official `postgres:16-alpine` image. Its data is kept in the named volume `pgdata`. On first
  start it runs `db/init/*.sql`, which is bind-mounted into the container, to create the tables and sample data.
- The two containers talk over the Compose network `library-net`. The web app reaches the database at the
  hostname `db`. The database port is not published to the host.
- Passwords and settings come from environment variables in `.env`. That file is never committed.

## Software Design Pattern: Repository

```
routes/ (controllers) ──▶ LibraryService (business rules) ──▶ BookRepository / MemberRepository / LoanRepository  (interfaces)
                                                                     ▲                          ▲
                                                          PostgresXxxRepository        InMemoryXxxRepository
                                                          (used in Docker)              (used in unit tests)
```

| File | Role |
|------|------|
| [app/repositories/base.py](app/repositories/base.py) | The abstract repository interfaces |
| [app/repositories/postgres.py](app/repositories/postgres.py) | PostgreSQL implementation. The only file with SQL in it |
| [app/repositories/memory.py](app/repositories/memory.py) | In-memory implementation, used by the tests |
| [app/services/library_service.py](app/services/library_service.py) | Business rules. Only knows the interfaces |
| [app/db.py](app/db.py) | Connects the PostgreSQL repositories to the service for each request |
| [tests/test_library_service.py](tests/test_library_service.py) | Runs the same service on in-memory repositories, with no database |

## Prerequisites

- Docker Engine 24 or newer with the Docker Compose plugin (`docker --version`, `docker compose version`).
  On Windows and macOS, install Docker Desktop.
- Git
- Port 8000 free on your computer. To use another port, change `WEB_PORT` in `.env`.

## Setup and run

```bash
# 1. Get the code
git clone <repository-url>
cd library-system

# 2. Create your settings file, then open .env and change the passwords
cp .env.example .env          # Windows PowerShell: copy .env.example .env

# 3. Build the image and start both containers
docker compose up --build -d

# 4. Check that both are running and "healthy"
docker compose ps
```

Open **http://localhost:8000** in a browser. Open **http://localhost:8000/health** to check the database connection.

Stop the app with `docker compose down`. The data is kept in the volume. Run `docker compose down -v` to also
delete the volume and start over with the sample data.

## Useful Docker commands

| Purpose | Command |
|---------|---------|
| Build the image only | `docker build -t library-web:1.0 .` |
| List images | `docker images` |
| Running containers | `docker ps` |
| All containers | `docker ps -a` |
| Compose services | `docker compose ps` |
| Logs | `docker logs library-web` · `docker compose logs -f` |
| Inspect a container | `docker inspect library-web` |
| Port mapping | `docker port library-web` |
| Stop / start a container | `docker stop library-web` · `docker start library-web` |
| Remove a container | `docker rm -f library-web` (then `docker compose up -d` brings it back) |
| List volumes | `docker volume ls` · `docker volume inspect library_pgdata` |
| Open the database | `docker exec -it library-db psql -U library -d library` |
| Stop everything | `docker compose down` |

## Running the unit tests (optional, without Docker)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt     # Windows: .venv\Scripts\pip ...
.venv/bin/python -m pytest
```

## Documentation

- [docs/IT120_Final_Project_Documentation.pdf](docs/IT120_Final_Project_Documentation.pdf): full project documentation,
  including the *Software Design Pattern Implementation* section and the testing results
- [docs/screenshots/](docs/screenshots/): screenshots of the Docker implementation, the application and the code
- [docs/diagrams/](docs/diagrams/): Docker architecture, Repository pattern class diagram, sequence diagram

## Project structure

```
library-system/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── config.py            # settings from environment variables
│   ├── db.py                # connection + wiring repositories into the service
│   ├── models.py            # Book, Member, Loan data classes
│   ├── repositories/        # Repository pattern (base, postgres, memory)
│   ├── services/            # LibraryService: business rules
│   ├── routes/              # Flask blueprints: main, books, members, loans
│   ├── templates/           # HTML pages
│   └── static/style.css
├── db/init/                 # 01_schema.sql, 02_seed.sql (run on first DB start)
├── tests/                   # unit tests
├── Dockerfile
├── compose.yaml
├── .env.example             # copy to .env
├── requirements.txt
└── README.md
```
