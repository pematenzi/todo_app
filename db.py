import sqlite3
from datetime import date


class DatabaseManager:

    def __init__(self, db_name="tasks.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_table()

    def create_table(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                due_date TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'To-Do'
            )
        """)
        self.conn.commit()

    ## For the dashboard
    
    def get_stats(self):
        today = date.today().isoformat()

        total_tasks = self.cursor.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        completed_tasks = self.cursor.execute("SELECT COUNT(*) FROM tasks WHERE status = 'Done'").fetchone()[0]
        overdue_tasks = self.cursor.execute(
            "SELECT COUNT(*) FROM tasks WHERE due_date < ? AND status = 'To-Do'", (today,)
        ).fetchone()[0]
        due_today = self.cursor.execute(
            "SELECT COUNT(*) FROM tasks WHERE due_date = ? AND status = 'To-Do'", (today,)
        ).fetchone()[0]

        return {
            "total": total_tasks,
            "completed": completed_tasks,
            "overdue": overdue_tasks,
            "due_today": due_today
        }

    def add_task(self, name, due_date, priority):
        self.cursor.execute(
            "INSERT INTO tasks (name, due_date, priority) VALUES (?, ?, ?)",
            (name, due_date, priority)
        )
        self.conn.commit()

    def get_all_tasks(self):
        self.cursor.execute("SELECT id, name, due_date, priority, status FROM tasks ORDER BY due_date ASC")
        return self.cursor.fetchall()

    def update_task_status(self, task_id, new_status):
        self.cursor.execute("UPDATE tasks SET status = ? WHERE id = ?", (new_status, task_id))
        self.conn.commit()

    def get_priority_distribution(self):
        """Gets the count of active tasks for each priority level."""
        self.cursor.execute("SELECT priority, COUNT(*) FROM tasks WHERE status = 'To-Do' GROUP BY priority")
        return dict(self.cursor.fetchall())

    def search_tasks(self, search_term="", search_date=None):
        query = "SELECT id, name, due_date, priority, status FROM tasks WHERE 1=1"
        params = []
        if search_term:
            query += " AND name LIKE ?"
            params.append(f"%{search_term}%")
        if search_date:
            query += " AND due_date = ?"
            params.append(search_date)

        query += " ORDER BY due_date ASC"
        self.cursor.execute(query, params)
        return self.cursor.fetchall()

    def delete_task(self, task_id):
        self.cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()

    def __del__(self):
        self.conn.close()
