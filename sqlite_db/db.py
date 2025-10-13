from aiogram import types

import sqlite3


con = sqlite3.connect("ToDo.db")
cur = con.cursor()
con.execute("PRAGMA foreign_keys = ON;")

cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    first_name TEXT
    )
""")
cur.execute("""
    CREATE TABLE IF NOT EXISTS tasks(
    task_id INTEGER PRIMARY KEY AUTOINCREMENT,
    list_id INTEGER,
    task_text TEXT,
    is_done INTEGER DEFAULT 0,
    due_date DATETIME,
    FOREIGN KEY(list_id) REFERENCES lists(list_id) ON DELETE CASCADE
    )
""")
cur.execute("""
    CREATE TABLE IF NOT EXISTS lists(
    list_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    list_name TEXT,
    FOREIGN KEY(user_id) REFERENCES users(user_id)
    )    
""")
con.commit()

def add_user(user: types.User):
    cur.execute("INSERT OR IGNORE INTO users (user_id, username, first_name) VALUES (?, ?, ?)",
                (user.id, user.username, user.first_name)
                )
    con.commit()

def add_task(list_id, task_text, due_date):
    cur.execute(
        "INSERT OR IGNORE INTO tasks (list_id, task_text, due_date) VALUES (?, ?, ?)",
        (list_id, task_text, due_date)
    )
    con.commit()

def delete_list_with_tasks(list_id):
    # list_id = get_list_id(list_name, user_id)
    if list_id:
        cur.execute("DELETE FROM lists WHERE list_id = ?", (list_id,))
        con.commit()
    else:
        print("No such list found")

def list_checker_in_db(user_id):
    cur.execute("SELECT 1 FROM lists WHERE user_id = ? LIMIT 1", (user_id,))
    return cur.fetchone()[0]

def get_list_id(list_name, user_id):
    cur.execute("SELECT list_id FROM lists WHERE user_id = ? AND list_name = ?", (user_id, list_name))
    row = cur.fetchone()
    return row[0] if row else None

def get_list_name(list_id, user_id):
    cur.execute("SELECT list_name FROM lists WHERE user_id = ? AND list_id = ?", (user_id, list_id))
    row = cur.fetchone()
    return row[0] if row else None

def get_all_lists(user_id):
    cur.execute("SELECT list_name FROM lists WHERE user_id = ?", (user_id,))
    return cur.fetchall()

def show_tasks_by_list_id(list_name, user_id):
    list_id = get_list_id(list_name, user_id)
    cur.execute("SELECT task_text, is_done, due_date FROM tasks WHERE list_id = ?", (list_id,))
    tasks = cur.fetchall()
    formatted_tasks = []
    for i, (text, done, due) in enumerate(tasks):
        status = "✅" if done else "🕓"
        formatted_tasks.append(f"{i+1}: {text} {status} {due}")
    return "\n".join(formatted_tasks) if formatted_tasks else "No tasks found", formatted_tasks

def show_task_by_task_id(task_text, user_id):
    cur.execute("SELECT task_id FROM tasks WHERE task_text = ? AND user_id = ?", (task_text, user_id))
    row = cur.fetchone()
    return row[0] if row else None

def get_task_id(list_id , task_text):
    cur.execute("SELECT task_id from tasks WHERE list_id = ? AND task_text = ?", (list_id, task_text))
    row = cur.fetchone()
    return row[0] if row else None

def edit_task_in_db(task_id: int, *, new_text: str | None = None, new_due_date: str | None = None, is_done: int | None = None):
    updates = []
    values = []
    if new_text:
        updates.append("task_text = ?")
        values.append(new_text)
    if new_due_date:
        updates.append("due_date = ?")
        values.append(new_due_date)
    if is_done is not None:
        updates.append("is_done = ?")
        values.append(is_done)
    values.append(task_id)
    cur.execute(f"UPDATE tasks SET {", ".join(updates)} WHERE task_id = ?", tuple(values))
    con.commit()
    return

def delete_all_lists(user_id):
    cur.execute("DELETE FROM lists WHERE user_id = ?", (user_id,))
    con.commit()
    return

s = ['1: test 1 🕓 2025-10-11 21:30:00', '2: Test test test 🕓 2025-10-20 20:00:00']
task_number = "1"
match = next((t for t in s if t.startswith(task_number + ":")), None)
print(match)
