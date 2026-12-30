import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TASKS_FILE = BASE_DIR / "tasks.json"


def load_tasks() -> list:
    if TASKS_FILE.exists():
        try:
            return json.loads(TASKS_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
    return []


def save_tasks(tasks: list) -> None:
    TASKS_FILE.write_text(json.dumps(tasks, indent=2), encoding="utf-8")


def add_task(title: str, due: str = "No due date") -> str:
    """Add a new task to tasks.json."""
    tasks = load_tasks()
    new_id = max((t["id"] for t in tasks), default=0) + 1
    tasks.append({"id": new_id, "title": title, "due": due, "done": False})
    save_tasks(tasks)
    return f"Added task #{new_id}: {title} (Due: {due})"


def list_tasks(show_all: bool = False) -> str:
    """List pending tasks (or all tasks if show_all=True)."""
    tasks = load_tasks()
    if not tasks:
        return "No tasks found."
    filtered = tasks if show_all else [t for t in tasks if not t["done"]]
    if not filtered:
        return "No pending tasks! All done."
    lines = []
    for t in filtered:
        status = "Done" if t["done"] else "Pending"
        lines.append(f"- #{t['id']} [{status}]: {t['title']} (Due: {t['due']})")
    return "\n".join(lines)


def mark_task_done(task_id: int) -> str:
    """Mark a task as done by its ID."""
    tasks = load_tasks()
    for t in tasks:
        if t["id"] == task_id:
            t["done"] = True
            save_tasks(tasks)
            return f"Marked task #{task_id} ({t['title']}) as done."
    return f"Task #{task_id} not found."