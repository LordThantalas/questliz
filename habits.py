#habits.py
import sqlite3
from database import get_connection
from datetime import date, timedelta


def init_habits_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            icon TEXT DEFAULT '✅',
            times_per_week INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS habit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            completed_date TEXT NOT NULL,
            UNIQUE(habit_id, completed_date),
            FOREIGN KEY (habit_id) REFERENCES habits(id)
        )
    """)

    conn.commit()
    conn.close()


DEFAULT_HABITS = [
    ("🏃 Laufen gehen", "🏃", 3),
    ("📚 Lesen", "📚", 5),
    ("🧘 Dehnen", "🧘", 4),
    ("🎓 Uni machen", "🎓", 5),
    ("💧 Wasser trinken", "💧", 7),
    ("🧠 Meditieren", "🧠", 3),
    ("💪 Sport", "💪", 3),
    ("🛏️ Früh schlafen", "🛏️", 5),
    ("🥗 Gesund essen", "🥗", 5),
    ("📝 Tagebuch", "📝", 3),
]


def get_user_habits(user_id: int) -> list:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM habits WHERE user_id = ?", (user_id,))
    habits = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return habits


def add_habit(user_id: int, name: str, icon: str, times_per_week: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO habits (user_id, name, icon, times_per_week) VALUES (?, ?, ?, ?)",
        (user_id, name, icon, times_per_week)
    )
    conn.commit()
    conn.close()


def delete_habit(habit_id: int, user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM habits WHERE id = ? AND user_id = ?", (habit_id, user_id))
    cursor.execute("DELETE FROM habit_logs WHERE habit_id = ? AND user_id = ?", (habit_id, user_id))
    conn.commit()
    conn.close()


def toggle_habit_log(habit_id: int, user_id: int, log_date: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id FROM habit_logs WHERE habit_id = ? AND completed_date = ?",
        (habit_id, log_date)
    )
    existing = cursor.fetchone()
    if existing:
        cursor.execute("DELETE FROM habit_logs WHERE habit_id = ? AND completed_date = ?",
                       (habit_id, log_date))
        done = False
    else:
        cursor.execute(
            "INSERT OR IGNORE INTO habit_logs (habit_id, user_id, completed_date) VALUES (?, ?, ?)",
            (habit_id, user_id, log_date)
        )
        done = True
    conn.commit()
    conn.close()
    return done


def get_logs_for_week(user_id: int, week_start: date) -> set:
    conn = get_connection()
    cursor = conn.cursor()
    week_end = week_start + timedelta(days=6)
    cursor.execute(
        "SELECT habit_id, completed_date FROM habit_logs WHERE user_id = ? AND completed_date BETWEEN ? AND ?",
        (user_id, week_start.isoformat(), week_end.isoformat())
    )
    logs = {(row["habit_id"], row["completed_date"]) for row in cursor.fetchall()}
    conn.close()
    return logs


def get_streak(habit_id: int, user_id: int, times_per_week: int) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT completed_date FROM habit_logs WHERE habit_id = ? AND user_id = ? ORDER BY completed_date DESC",
        (habit_id, user_id)
    )
    logs = {row["completed_date"] for row in cursor.fetchall()}
    conn.close()

    streak = 0
    today = date.today()
    # Aktuelle Woche prüfen, dann rückwärts
    check_date = today - timedelta(days=today.weekday())  # Montag dieser Woche
    while True:
        week_end = check_date + timedelta(days=6)
        count = sum(
            1 for i in range(7)
            if (check_date + timedelta(days=i)).isoformat() in logs
        )
        if count >= times_per_week:
            streak += 1
            check_date -= timedelta(weeks=1)
        else:
            break
    return streak