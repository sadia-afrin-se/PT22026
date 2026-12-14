"""Task Manager REST API (Flask + MySQL).

Endpoints
  GET    /api/health           backend + database status
  GET    /api/tasks            list tasks (optional ?status=todo|in_progress|done)
  POST   /api/tasks            create a task
  GET    /api/tasks/<id>       get one task
  PUT    /api/tasks/<id>       update a task (any subset of fields)
  DELETE /api/tasks/<id>       delete a task
  GET    /api/stats            number of tasks per status
"""
import logging
import os
import time
from contextlib import contextmanager
from datetime import date, datetime

import pymysql
from flask import Flask, jsonify, request

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("task-api")

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "db"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ["DB_USER"],
    "password": os.environ["DB_PASSWORD"],
    "database": os.environ["DB_NAME"],
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
    "connect_timeout": 5,
}

STATUSES = ("todo", "in_progress", "done")
PRIORITIES = ("low", "medium", "high")

app = Flask(__name__)


@contextmanager
def db_cursor():
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            yield cur
    finally:
        conn.close()


def wait_for_db(retries: int = 30, delay: float = 2.0) -> None:
    for attempt in range(1, retries + 1):
        try:
            with db_cursor() as cur:
                cur.execute("SELECT 1")
            log.info("Connected to MySQL at %s:%s", DB_CONFIG["host"], DB_CONFIG["port"])
            return
        except pymysql.MySQLError as exc:
            log.warning("Database not ready (attempt %d/%d): %s", attempt, retries, exc)
            time.sleep(delay)
    raise RuntimeError("Could not connect to the database")


def init_schema() -> None:
    with db_cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id          INT AUTO_INCREMENT PRIMARY KEY,
                title       VARCHAR(200) NOT NULL,
                description TEXT,
                priority    ENUM('low','medium','high') NOT NULL DEFAULT 'medium',
                status      ENUM('todo','in_progress','done') NOT NULL DEFAULT 'todo',
                due_date    DATE NULL,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
            """
        )


def serialize(row: dict) -> dict:
    return {k: (v.isoformat() if isinstance(v, (date, datetime)) else v) for k, v in row.items()}


def validate(data: dict, partial: bool) -> tuple[dict, str | None]:
    fields = {}
    if "title" in data or not partial:
        title = str(data.get("title") or "").strip()
        if not title:
            return {}, "Title is required."
        if len(title) > 200:
            return {}, "Title must be at most 200 characters."
        fields["title"] = title
    if "description" in data:
        fields["description"] = str(data.get("description") or "").strip()
    if "priority" in data:
        if data["priority"] not in PRIORITIES:
            return {}, f"Priority must be one of {', '.join(PRIORITIES)}."
        fields["priority"] = data["priority"]
    if "status" in data:
        if data["status"] not in STATUSES:
            return {}, f"Status must be one of {', '.join(STATUSES)}."
        fields["status"] = data["status"]
    if "due_date" in data:
        due = data.get("due_date") or None
        if due:
            try:
                date.fromisoformat(due)
            except (TypeError, ValueError):
                return {}, "Due date must be in YYYY-MM-DD format."
        fields["due_date"] = due
    return fields, None


def get_task(task_id: int) -> dict | None:
    with db_cursor() as cur:
        cur.execute("SELECT * FROM tasks WHERE id = %s", (task_id,))
        return cur.fetchone()


@app.get("/api/health")
def health():
    try:
        with db_cursor() as cur:
            cur.execute("SELECT VERSION() AS version, COUNT(*) AS tasks FROM tasks")
            row = cur.fetchone()
        return jsonify({"backend": "ok", "database": "ok", "mysql_version": row["version"],
                        "tasks": row["tasks"], "db_host": DB_CONFIG["host"]})
    except pymysql.MySQLError as exc:
        log.error("Health check failed: %s", exc)
        return jsonify({"backend": "ok", "database": "error", "detail": str(exc)}), 503


@app.get("/api/tasks")
def list_tasks():
    status = request.args.get("status")
    sql = ("SELECT * FROM tasks {where} ORDER BY FIELD(status,'todo','in_progress','done'), "
           "FIELD(priority,'high','medium','low'), due_date IS NULL, due_date, id")
    with db_cursor() as cur:
        if status in STATUSES:
            cur.execute(sql.format(where="WHERE status = %s"), (status,))
        else:
            cur.execute(sql.format(where=""))
        rows = cur.fetchall()
    return jsonify([serialize(r) for r in rows])


@app.post("/api/tasks")
def create_task():
    fields, error = validate(request.get_json(silent=True) or {}, partial=False)
    if error:
        return jsonify({"error": error}), 400
    cols = ", ".join(fields)
    marks = ", ".join(["%s"] * len(fields))
    with db_cursor() as cur:
        cur.execute(f"INSERT INTO tasks ({cols}) VALUES ({marks})", tuple(fields.values()))
        new_id = cur.lastrowid
    log.info("Created task %s: %s", new_id, fields["title"])
    return jsonify(serialize(get_task(new_id))), 201


@app.get("/api/tasks/<int:task_id>")
def read_task(task_id: int):
    task = get_task(task_id)
    if not task:
        return jsonify({"error": "Task not found."}), 404
    return jsonify(serialize(task))


@app.put("/api/tasks/<int:task_id>")
def update_task(task_id: int):
    if not get_task(task_id):
        return jsonify({"error": "Task not found."}), 404
    fields, error = validate(request.get_json(silent=True) or {}, partial=True)
    if error:
        return jsonify({"error": error}), 400
    if fields:
        assignments = ", ".join(f"{col} = %s" for col in fields)  # column names are whitelisted
        with db_cursor() as cur:
            cur.execute(f"UPDATE tasks SET {assignments} WHERE id = %s", (*fields.values(), task_id))
        log.info("Updated task %s: %s", task_id, ", ".join(fields))
    return jsonify(serialize(get_task(task_id)))


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id: int):
    with db_cursor() as cur:
        deleted = cur.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
    if not deleted:
        return jsonify({"error": "Task not found."}), 404
    log.info("Deleted task %s", task_id)
    return "", 204


@app.get("/api/stats")
def stats():
    with db_cursor() as cur:
        cur.execute("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status")
        counts = {r["status"]: r["n"] for r in cur.fetchall()}
    return jsonify({s: counts.get(s, 0) for s in STATUSES})


wait_for_db()
init_schema()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
