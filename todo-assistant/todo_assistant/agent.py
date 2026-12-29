import json
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load GEMINI_API_KEY from parent repo's .env file
load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")

BASE_DIR = Path(__file__).resolve().parent
TASKS_FILE = BASE_DIR / "tasks.json"
PROFILE_FILE = BASE_DIR / "user_profile.json"


# --- Local JSON Helpers ---
def load_json(path: Path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return default
    return default


def save_json(path: Path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


# --- 3 Agent Tools ---
def add_task(title: str, due_date: str = "Not specified") -> str:
    """Add a new to-do task or calendar event to the local JSON file.

    Args:
        title: Short description of the task or event.
        due_date: Optional due date or time (e.g., '2026-12-30' or 'Tomorrow 10 AM').
    """
    tasks = load_json(TASKS_FILE, [])
    new_id = max((t["id"] for t in tasks), default=0) + 1
    task = {
        "id": new_id,
        "title": title,
        "due_date": due_date,
        "done": False,
    }
    tasks.append(task)
    save_json(TASKS_FILE, tasks)
    return f"Added task #{new_id}: '{title}' (Due: {due_date})."


def list_tasks(status: str = "all") -> str:
    """List tasks from the local JSON file.

    Args:
        status: Filter by 'all', 'pending', or 'done'.
    """
    tasks = load_json(TASKS_FILE, [])
    if status == "pending":
        tasks = [t for t in tasks if not t["done"]]
    elif status == "done":
        tasks = [t for t in tasks if t["done"]]

    if not tasks:
        return f"No {status} tasks found."

    lines = []
    for t in tasks:
        mark = "[x]" if t["done"] else "[ ]"
        lines.append(f"{mark} #{t['id']}: {t['title']} (Due: {t['due_date']})")
    return "\n".join(lines)


def mark_task_done(task_id: int) -> str:
    """Mark a task as completed by its numeric ID.

    Args:
        task_id: The ID number of the task to mark done.
    """
    tasks = load_json(TASKS_FILE, [])
    for t in tasks:
        if t["id"] == task_id:
            t["done"] = True
            save_json(TASKS_FILE, tasks)
            return f"Marked task #{task_id} ('{t['title']}') as done."
    return f"Task #{task_id} not found."


# --- Session Memory Setup ---
def get_or_create_profile():
    profile = load_json(PROFILE_FILE, {})
    if not profile.get("name"):
        profile["name"] = input("What is your name? ").strip() or "User"
    if not profile.get("preferences"):
        profile["preferences"] = input(
            "Any preferences? (e.g., concise replies, morning reminders): "
        ).strip() or "Keep responses clear and concise."
    save_json(PROFILE_FILE, profile)
    return profile


def main():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not found in .env file.")

    profile = get_or_create_profile()
    client = genai.Client(api_key=api_key)

    system_instruction = (
        f"You are a helpful To-Do and Calendar Assistant for {profile['name']}. "
        f"User preferences: {profile['preferences']}. "
        "Always use the provided tools (add_task, list_tasks, mark_task_done) "
        "to manage tasks in the local JSON file. Address the user by name when helpful."
    )

    chat = client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=[add_task, list_tasks, mark_task_done],
        ),
    )

    print(f"\nWelcome back, {profile['name']}! To-Do & Calendar Assistant is ready.")
    print("Type 'exit' to quit.\n")

    while True:
        user_msg = input("You: ").strip()
        if user_msg.lower() in {"exit", "quit"}:
            print("Goodbye! Your tasks and preferences are saved.")
            break
        if not user_msg:
            continue

        response = chat.send_message(user_msg)
        print(f"Assistant: {response.text}\n")


if __name__ == "__main__":
    main()