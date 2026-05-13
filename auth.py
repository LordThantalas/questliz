import hashlib
import os
import sqlite3
from database import get_connection


def hash_password(password: str) -> str:
    salt = os.urandom(32)
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)
    return (salt + key).hex()


def verify_password(password: str, hashed: str) -> bool:
    data = bytes.fromhex(hashed)
    salt, key = data[:32], data[32:]
    return hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000) == key
def register_user(username: str, email: str, password: str) -> tuple[bool, str]:
    if len(password) < 8:
        return False, "Passwort muss mindestens 8 Zeichen lang sein."
    
    conn = get_connection()
    cursor = conn.cursor()
    try:
        password_hash = hash_password(password)
        cursor.execute(
            "INSERT INTO users (username, email, password_hash, display_name) VALUES (?, ?, ?, ?)",
            (username.strip(), email.strip().lower(), password_hash, username.strip())
        )
        conn.commit()
        return True, "Registrierung erfolgreich!"
    except sqlite3.IntegrityError as e:
        if "email" in str(e):
            return False, "Diese E-Mail-Adresse ist bereits registriert."
        return False, "Dieser Benutzername ist bereits vergeben."
    finally:
        conn.close()

def login_user(email: str, password: str) -> tuple[bool, str, dict | None]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),))
    user = cursor.fetchone()
    conn.close()

    if not user:
        return False, "E-Mail oder Passwort falsch.", None
    if not verify_password(password, user["password_hash"]):
        return False, "E-Mail oder Passwort falsch.", None

    return True, "Login erfolgreich!", dict(user)

def get_user_by_id(user_id: int) -> dict | None:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None