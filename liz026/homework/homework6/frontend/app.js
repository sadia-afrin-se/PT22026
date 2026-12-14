// Task Manager frontend. Calls the backend through Nginx at /api (see nginx.conf).
const API = "/api";
const STATUS_LABELS = { todo: "To do", in_progress: "In progress", done: "Done" };
let currentFilter = "";

const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (res.status === 204) return null;
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || `Request failed (${res.status})`);
  return body;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

async function checkHealth() {
  const el = $("health");
  try {
    const h = await api("/health");
    el.className = "health ok";
    el.textContent = `API ok · MySQL ${h.mysql_version} ok`;
  } catch (err) {
    el.className = "health down";
    el.textContent = "API or database unavailable";
  }
}

async function loadStats() {
  const s = await api("/stats");
  $("count-todo").textContent = s.todo;
  $("count-in_progress").textContent = s.in_progress;
  $("count-done").textContent = s.done;
  $("count-all").textContent = s.todo + s.in_progress + s.done;
}

function renderTask(t) {
  const li = document.createElement("li");
  li.className = `task ${t.status}`;
  const due = t.due_date ? `<span class="due">Due ${t.due_date}</span>` : "";
  li.innerHTML = `
    <div class="task-main">
      <div class="task-title">${escapeHtml(t.title)}</div>
      ${t.description ? `<div class="task-desc">${escapeHtml(t.description)}</div>` : ""}
      <div class="meta">
        <span class="badge prio-${t.priority}">${t.priority}</span>
        <span class="badge status-${t.status}">${STATUS_LABELS[t.status]}</span>
        ${due}
      </div>
    </div>
    <div class="task-actions">
      <select aria-label="Change status">
        ${Object.entries(STATUS_LABELS).map(([v, l]) =>
          `<option value="${v}" ${v === t.status ? "selected" : ""}>${l}</option>`).join("")}
      </select>
      <button class="secondary edit">Edit</button>
      <button class="danger delete">Delete</button>
    </div>`;
  li.querySelector("select").addEventListener("change", async (e) => {
    await api(`/tasks/${t.id}`, { method: "PUT", body: JSON.stringify({ status: e.target.value }) });
    refresh();
  });
  li.querySelector(".edit").addEventListener("click", () => startEdit(t));
  li.querySelector(".delete").addEventListener("click", async () => {
    if (!confirm(`Delete "${t.title}"?`)) return;
    await api(`/tasks/${t.id}`, { method: "DELETE" });
    refresh();
  });
  return li;
}

async function loadTasks() {
  const tasks = await api(`/tasks${currentFilter ? `?status=${currentFilter}` : ""}`);
  const list = $("task-list");
  list.replaceChildren(...tasks.map(renderTask));
  $("empty").hidden = tasks.length > 0;
}

async function refresh() {
  try {
    await Promise.all([loadTasks(), loadStats()]);
  } catch (err) {
    $("form-error").textContent = err.message;
  }
}

function startEdit(t) {
  $("task-id").value = t.id;
  $("title").value = t.title;
  $("description").value = t.description || "";
  $("priority").value = t.priority;
  $("status").value = t.status;
  $("due_date").value = t.due_date || "";
  $("form-title").textContent = `Edit task #${t.id}`;
  $("submit-btn").textContent = "Save changes";
  $("cancel-btn").hidden = false;
  $("title").focus();
}

function resetForm() {
  $("task-form").reset();
  $("task-id").value = "";
  $("form-title").textContent = "Add a task";
  $("submit-btn").textContent = "Add task";
  $("cancel-btn").hidden = true;
  $("form-error").textContent = "";
}

$("task-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = $("task-id").value;
  const payload = {
    title: $("title").value,
    description: $("description").value,
    priority: $("priority").value,
    status: $("status").value,
    due_date: $("due_date").value || null,
  };
  try {
    if (id) await api(`/tasks/${id}`, { method: "PUT", body: JSON.stringify(payload) });
    else await api("/tasks", { method: "POST", body: JSON.stringify(payload) });
    resetForm();
    refresh();
  } catch (err) {
    $("form-error").textContent = err.message;
  }
});

$("cancel-btn").addEventListener("click", resetForm);

$("filters").addEventListener("click", (e) => {
  const btn = e.target.closest("button");
  if (!btn) return;
  currentFilter = btn.dataset.status;
  document.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c === btn));
  loadTasks();
});

checkHealth();
refresh();
setInterval(checkHealth, 15000);
