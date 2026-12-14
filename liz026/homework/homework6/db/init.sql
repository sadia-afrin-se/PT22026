-- Runs once, the first time the MySQL volume is created.
CREATE TABLE IF NOT EXISTS tasks (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description TEXT,
    priority    ENUM('low','medium','high') NOT NULL DEFAULT 'medium',
    status      ENUM('todo','in_progress','done') NOT NULL DEFAULT 'todo',
    due_date    DATE NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

INSERT INTO tasks (title, description, priority, status, due_date) VALUES
  ('Set up Docker Compose', 'Write docker-compose.yml with frontend, backend and db services', 'high', 'done', '2026-12-10'),
  ('Write the REST API', 'CRUD endpoints for tasks in Flask', 'high', 'in_progress', '2026-12-15'),
  ('Take screenshots', 'Running containers, logs and the web app', 'medium', 'todo', '2026-12-18');
