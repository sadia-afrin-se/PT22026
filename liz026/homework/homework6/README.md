# Homework 6: Multi-container app with Docker Compose (Task Management System)

A task manager web app built from **three containers** and managed by **one `docker-compose.yml`**:

```
 Browser ──► frontend (Nginx)  ──/api──►  backend (Flask REST API)  ──►  db (MySQL 8.4)
             port 8080 on host            internal only, port 5000        internal only, volume db_data
             └──────── frontend-net ────────┘└──────────── backend-net ─────────────┘
```

| Service | Container | Technology | What it does |
|---|---|---|---|
| `frontend` | `task-frontend` | HTML/CSS/JavaScript + Nginx | serves the web page and forwards `/api/*` to the backend |
| `backend` | `task-backend` | Python, Flask, PyMySQL, gunicorn | REST API with CRUD for tasks |
| `db` | `task-db` | MySQL 8.4 | stores tasks in the named volume `db_data` |

### How the requirements are covered

- **Separate containers:** frontend, backend and database each run in their own container. The frontend and backend have their own Dockerfiles.
- **Docker networks:** `frontend-net` connects frontend and backend, and `backend-net` connects backend and database. The frontend cannot reach the database at all, and only the frontend port is published to the host.
- **Service names:** Nginx proxies to `http://backend:5000`, and the backend connects to `DB_HOST=db`.
- **Persistence:** the MySQL data directory is the named volume `db_data`, so tasks survive `docker compose down` / `up`.
- **Configuration:** the database credentials, the database name and the host port are environment variables from `.env`.
- **Startup order:** health checks plus `depends_on: condition: service_healthy`, so db → backend → frontend.

## Features

- Add tasks with a title, description, priority (low / medium / high), status (to do / in progress / done) and due date
- Edit a task, change its status from the list, and delete it
- Filter by status, with counts per status
- Live "API ok · MySQL ok" indicator (calls `/api/health`)

## REST API

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | backend and database status |
| GET | `/api/tasks?status=todo` | list tasks (filter optional) |
| POST | `/api/tasks` | create a task: `{"title": "...", "priority": "high", "status": "todo", "due_date": "2026-12-20"}` |
| GET | `/api/tasks/<id>` | one task |
| PUT | `/api/tasks/<id>` | update any fields |
| DELETE | `/api/tasks/<id>` | delete a task |
| GET | `/api/stats` | number of tasks per status |

## Files

```
homework6/
├── docker-compose.yml
├── .env                  environment variables (demo credentials)
├── db/init.sql           creates the table + 3 sample tasks on the first start
├── backend/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── index.html, app.js, style.css
│   ├── nginx.conf
│   └── Dockerfile
└── screenshots/
```

## Run

```bash
cd liz026/homework/homework6

docker compose up -d --build     # build images and start all containers
docker compose ps                # running containers and health
```

Open <http://localhost:8080>.

```bash
# logs and inspection
docker compose logs backend
docker compose logs -f           # follow all logs
docker inspect task-backend
docker network inspect task-manager_backend-net

# stop / restart (data is kept in the db_data volume)
docker compose stop
docker compose start
docker compose down              # removes containers + networks, keeps the volume
docker compose up -d

# remove everything, including the database volume
docker compose down -v
```

> The passwords in `.env` are demo values for this homework only.

## Screenshots

| File | Shows |
|---|---|
| `01_compose_up.png` | `docker compose up`: networks, volume and the 3 containers start in order and become healthy |
| `02_web_app.png` | the web app after adding, editing, changing status and deleting tasks |
| `03_web_filter_done.png` | filtering tasks by status |
| `04_communication.png` | frontend → backend → database communication, and frontend/db network isolation |
| `05_networks.png` | the two Docker networks and which containers are on each |
| `06_persistence.png` | `docker compose down` + `up`, with the same tasks still in the database |
| `07_logs_and_inspect.png` | container logs, `docker inspect` and `docker stats` |
| `08_web_after_restart.png` | the web app after the restart, with data preserved |
