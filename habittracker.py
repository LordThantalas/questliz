# habittracker.py
import streamlit as st
from levels import get_level_info, count_completed_weeks, ANIMALS, set_avatar
from database import init_db
from auth import register_user, login_user
from habits import (init_habits_tables, get_user_habits, add_habit,
                    delete_habit, toggle_habit_log, get_logs_for_week,
                    get_streak, DEFAULT_HABITS)
from datetime import date, timedelta

# DB initialisieren
init_db()
init_habits_tables()

st.set_page_config(page_title="Habit Tracker App 🎯", page_icon="🎯", layout="centered")

if "user" not in st.session_state:
    st.session_state.user = None


def logout():
    st.session_state.user = None
    st.rerun()


def show_main_app():
    user = st.session_state.user
    user_id = user["id"]

    completed_weeks = count_completed_weeks(user_id)
    level_info = get_level_info(completed_weeks)
    current_avatar_id = user.get("avatar", "red_panda")
    animal = next((a for a in ANIMALS if a["id"] == current_avatar_id), level_info["current_animal"])

    col_avatar, col_info = st.columns([1, 4])
    with col_avatar:
        st.markdown(f"<div style='font-size:64px;text-align:center'>{animal['emoji']}</div>",
                    unsafe_allow_html=True)
    with col_info:
        st.title(f"Hey {user['display_name']}!")
        st.markdown(f"**Level {level_info['current_level']}** · {animal['name']}")
        if level_info["next_animal"]:
            st.progress(level_info["progress_pct"] / 100,
                        text=f"{level_info['weeks_into_level']}/{level_info['weeks_needed']} Wochen → {level_info['next_animal']['emoji']} {level_info['next_animal']['name']}")
        else:
            st.success("🏆 Alle Tiere freigeschaltet!")

    with st.expander("🐾 Meine Tiere / Avatar wählen"):
        current_avatar = user.get("avatar", "red_panda")
        cols = st.columns(5)
        for i, idx in enumerate(level_info["unlocked_indices"]):
            a = ANIMALS[idx]
            with cols[i % 5]:
                is_selected = current_avatar == a["id"]
                st.markdown(f"<div style='text-align:center;font-size:36px'>{a['emoji']}</div>", unsafe_allow_html=True)
                if is_selected:
                    st.caption(f"✅ {a['name']}")
                else:
                    if st.button("Wählen", key=f"avatar_{a['id']}"):
                        set_avatar(user_id, a["id"])
                        st.session_state.user["avatar"] = a["id"]
                        st.rerun()

        locked = [i for i in range(len(ANIMALS)) if i not in level_info["unlocked_indices"]]
        if locked:
            st.divider()
            st.caption("🔒 Noch gesperrt:")
            cols2 = st.columns(5)
            for i, idx in enumerate(locked):
                a = ANIMALS[idx]
                with cols2[i % 5]:
                    st.markdown(f"<div style='text-align:center;font-size:36px;filter:grayscale(1);opacity:0.3'>{a['emoji']}</div>", unsafe_allow_html=True)
                    st.caption(f"🔒 Level {idx+1}")

    st.divider()

    habits = get_user_habits(user_id)

    st.subheader("📅 Wochenkalender")

    if "week_offset" not in st.session_state:
        st.session_state.week_offset = 0

    col_prev, col_title, col_next = st.columns([1, 4, 1])
    with col_prev:
        if st.button("◀"):
            st.session_state.week_offset -= 1
    with col_next:
        if st.button("▶"):
            st.session_state.week_offset += 1
    with col_title:
        today = date.today()
        week_start = today - timedelta(days=today.weekday()) + timedelta(weeks=st.session_state.week_offset)
        week_end = week_start + timedelta(days=6)
        st.markdown(f"**{week_start.strftime('%d.%m.')} – {week_end.strftime('%d.%m.%Y')}**")

    DAYS = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
    logs = get_logs_for_week(user_id, week_start)

    if not habits:
        st.info("Füge unten deine ersten Habits hinzu!")
    else:
        cols = st.columns([3] + [1]*7 + [1, 1])
        cols[0].markdown("**Habit**")
        for i, day in enumerate(DAYS):
            day_date = week_start + timedelta(days=i)
            is_today = day_date == today
            label = f"**{day}**" if is_today else day
            cols[i+1].markdown(label)
        cols[8].markdown("**Ziel**")
        cols[9].markdown("**🔥**")

        st.divider()

        for habit in habits:
            cols = st.columns([3] + [1]*7 + [1, 1])
            cols[0].markdown(f"{habit['icon']} {habit['name'].split(' ', 1)[-1]}")

            done_this_week = 0
            for i in range(7):
                day_date = week_start + timedelta(days=i)
                day_str = day_date.isoformat()
                is_done = (habit["id"], day_str) in logs
                done_this_week += int(is_done)

                if cols[i+1].button("✅" if is_done else "⬜", key=f"h{habit['id']}_{day_str}"):
                    toggle_habit_log(habit["id"], user_id, day_str)
                    st.rerun()

            goal = habit["times_per_week"]
            cols[8].markdown(f"{done_this_week}/{goal}")

            streak = get_streak(habit["id"], user_id, goal)
            cols[9].markdown(f"{streak}🔥" if streak > 0 else "–")

    st.divider()

    st.subheader("⚙️ Meine Habits verwalten")

    with st.expander("➕ Habit aus Vorschlägen hinzufügen"):
        existing_names = {h["name"] for h in habits}
        suggestions = [(name, icon, twp) for name, icon, twp in DEFAULT_HABITS if name not in existing_names]

        if suggestions:
            for name, icon, default_twp in suggestions:
                col1, col2, col3 = st.columns([4, 2, 1])
                col1.markdown(f"{icon} {name.split(' ', 1)[-1]}")
                twp = col2.number_input("x/Woche", 1, 7, default_twp, key=f"twp_{name}")
                if col3.button("＋", key=f"add_{name}"):
                    add_habit(user_id, name, icon, twp)
                    st.success(f"{name} hinzugefügt!")
                    st.rerun()
        else:
            st.info("Alle Vorschläge bereits hinzugefügt!")

    with st.expander("✏️ Eigenes Habit erstellen"):
        with st.form("custom_habit_form"):
            col1, col2, col3 = st.columns([1, 3, 2])
            custom_icon = col1.text_input("Icon", "⭐")
            custom_name = col2.text_input("Name")
            custom_twp = col3.number_input("x pro Woche", 1, 7, 3)
            if st.form_submit_button("Habit erstellen", use_container_width=True):
                if custom_name:
                    add_habit(user_id, f"{custom_icon} {custom_name}", custom_icon, custom_twp)
                    st.success(f"'{custom_name}' erstellt!")
                    st.rerun()
                else:
                    st.error("Bitte einen Namen eingeben.")

    if habits:
        with st.expander("🗑️ Habit löschen"):
            for habit in habits:
                col1, col2 = st.columns([5, 1])
                col1.markdown(f"{habit['icon']} {habit['name'].split(' ', 1)[-1]}")
                if col2.button("🗑️", key=f"del_{habit['id']}"):
                    delete_habit(habit["id"], user_id)
                    st.rerun()

    if st.button("Ausloggen", type="secondary"):
        logout()


def show_auth_page():
    st.title("Habit Tracker App 🎯")
    st.markdown("→ Baue einen Habit-Streak auf")
    st.divider()

    tab_login, tab_register = st.tabs(["Login", "Registrieren"])

    with tab_login:
        st.subheader("Einloggen")
        with st.form("login_form"):
            email = st.text_input("E-Mail")
            password = st.text_input("Passwort", type="password")
            submitted = st.form_submit_button("Einloggen", use_container_width=True)

        if submitted:
            if not email or not password:
                st.error("Bitte alle Felder ausfüllen.")
            else:
                success, message, user = login_user(email, password)
                if success:
                    st.session_state.user = user
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    with tab_register:
        st.subheader("Neues Konto erstellen")
        with st.form("register_form"):
            username = st.text_input("Benutzername")
            email_reg = st.text_input("E-Mail", key="reg_email")
            password_reg = st.text_input("Passwort (min. 8 Zeichen)", type="password", key="reg_pw")
            password_confirm = st.text_input("Passwort bestätigen", type="password", key="reg_pw2")
            submitted_reg = st.form_submit_button("Registrieren", use_container_width=True)

        if submitted_reg:
            if not username or not email_reg or not password_reg:
                st.error("Bitte alle Felder ausfüllen.")
            elif password_reg != password_confirm:
                st.error("Passwörter stimmen nicht überein.")
            else:
                success, message = register_user(username, email_reg, password_reg)
                if success:
                    st.success(message + " Du kannst dich jetzt einloggen.")
                else:
                    st.error(message)


if st.session_state.user:
    show_main_app()
else:
    show_auth_page()