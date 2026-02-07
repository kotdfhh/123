import sqlite3
import time

DB_NAME = "bot_database.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        # Белый список (водители)
        cursor.execute('CREATE TABLE IF NOT EXISTS whitelist (user_id INTEGER PRIMARY KEY, username TEXT)')
        # Логи (для сайта)
        cursor.execute('CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT, action TEXT, reason TEXT, timestamp REAL)')
        # Авто-рассылка
        cursor.execute('CREATE TABLE IF NOT EXISTS auto_messages (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT, photo_path TEXT, interval_minutes INTEGER, last_sent REAL DEFAULT 0)')
        conn.commit()

def is_driver(user_id):
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("SELECT 1 FROM whitelist WHERE user_id = ?", (user_id,)).fetchone() is not None

def add_log(user_id, username, action, reason):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("INSERT INTO logs (user_id, username, action, reason, timestamp) VALUES (?, ?, ?, ?, ?)",
                     (user_id, username, action, reason, time.time()))

def get_logs(limit=100):
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("SELECT * FROM logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()

# Остальные функции для рассылки и водителей (утилиты)
def add_driver(uid, name):
    with sqlite3.connect(DB_NAME) as conn: conn.execute("INSERT OR REPLACE INTO whitelist VALUES (?, ?)", (uid, name))
def get_drivers():
    with sqlite3.connect(DB_NAME) as conn: return conn.execute("SELECT * FROM whitelist").fetchall()
def remove_driver(uid):
    with sqlite3.connect(DB_NAME) as conn: conn.execute("DELETE FROM whitelist WHERE user_id = ?", (uid,))
def add_auto_msg(t, p, i):
    with sqlite3.connect(DB_NAME) as conn: conn.execute("INSERT INTO auto_messages (text, photo_path, interval_minutes) VALUES (?, ?, ?)", (t, p, i))
def get_auto_msgs():
    with sqlite3.connect(DB_NAME) as conn: return conn.execute("SELECT * FROM auto_messages").fetchall()
def delete_auto_msg(mid):
    with sqlite3.connect(DB_NAME) as conn: conn.execute("DELETE FROM auto_messages WHERE id = ?", (mid,))
def update_last_sent(mid):
    with sqlite3.connect(DB_NAME) as conn: conn.execute("UPDATE auto_messages SET last_sent = ? WHERE id = ?", (time.time(), mid))

init_db()