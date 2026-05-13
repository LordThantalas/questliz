# levels.py

ANIMALS = [
    {"id": "red_panda",   "name": "Roter Panda",    "emoji": "🦊"},
    {"id": "panda",     "name": "Panda",         "emoji": "🐼"},
    {"id": "cow",    "name": "Kuh",         "emoji": "🐮"},
    {"id": "pig",      "name": "Schwein",           "emoji": "🐷"},
    {"id": "koala",      "name": "Koala",     "emoji": "🐨"},
    {"id": "snow_leopard","name": "Schneeleopard",    "emoji": "🐆"},
    {"id": "octopus",   "name": "Octopus",    "emoji": "🐙"},
    {"id": "sea_otter",   "name": "Seeotter",         "emoji": "🦦"},
    {"id": "wolf","name": "Wolf",  "emoji": "🐺"},
    {"id": "unicorn","name": "Einhorn",   "emoji": "🦄"},
    ]

# Wochen die man braucht um Level X freizuschalten
# Level 1 = 1 Woche, Level 2 = 2 Wochen, ..., Level 5 = 5 Wochen
WEEKS_REQUIRED = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]


def get_level_info(completed_weeks: int) -> dict:
    """Gibt aktuelles Level, freigeschaltete Tiere und Fortschritt zurück."""
    unlocked = []
    total_weeks_needed = 0

    for i, weeks in enumerate(WEEKS_REQUIRED):
        total_weeks_needed += weeks
        if completed_weeks >= total_weeks_needed:
            unlocked.append(i)
        else:
            # Aktuelles Level im Gange
            weeks_into_level = completed_weeks - (total_weeks_needed - weeks)
            return {
                "current_level": i + 1,
                "current_animal": ANIMALS[i],
                "unlocked_indices": unlocked + [i],
                "weeks_into_level": weeks_into_level,
                "weeks_needed": weeks,
                "progress_pct": int((weeks_into_level / weeks) * 100),
                "next_animal": ANIMALS[i + 1] if i + 1 < len(ANIMALS) else None,
            }

    # Alle 10 Tiere freigeschaltet
    return {
        "current_level": len(ANIMALS),
        "current_animal": ANIMALS[-1],
        "unlocked_indices": list(range(len(ANIMALS))),
        "weeks_into_level": 0,
        "weeks_needed": 0,
        "progress_pct": 100,
        "next_animal": None,
    }


def count_completed_weeks(user_id: int) -> int:
    """Zählt Wochen in denen der User mindestens 1 Habit-Ziel erfüllt hat."""
    from database import get_connection
    from datetime import date, timedelta

    conn = get_connection()
    cursor = conn.cursor()

    # Alle Habits des Users mit ihrem Wochenziel
    cursor.execute("SELECT id, times_per_week FROM habits WHERE user_id = ?", (user_id,))
    habits = cursor.fetchall()

    if not habits:
        conn.close()
        return 0

    # Alle Logs gruppiert nach Woche
    cursor.execute(
        "SELECT habit_id, completed_date FROM habit_logs WHERE user_id = ? ORDER BY completed_date ASC",
        (user_id,)
    )
    logs = cursor.fetchall()
    conn.close()

    if not logs:
        return 0

    # Logs nach Woche gruppieren
    from collections import defaultdict
    habit_map = {h["id"]: h["times_per_week"] for h in habits}
    week_habit_counts = defaultdict(lambda: defaultdict(int))

    for log in logs:
        d = date.fromisoformat(log["completed_date"])
        week_start = (d - timedelta(days=d.weekday())).isoformat()
        week_habit_counts[week_start][log["habit_id"]] += 1

    # Eine Woche zählt als "completed" wenn mindestens 1 Habit sein Wochenziel erreicht hat
    completed_weeks = 0
    for week, habit_counts in week_habit_counts.items():
        for habit_id, count in habit_counts.items():
            if habit_id in habit_map and count >= habit_map[habit_id]:
                completed_weeks += 1
                break  # Diese Woche zählt, nächste prüfen

    return completed_weeks
def set_avatar(user_id: int, animal_id: str):
    from database import get_connection
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET avatar = ? WHERE id = ?", (animal_id, user_id))
    conn.commit()
    conn.close()