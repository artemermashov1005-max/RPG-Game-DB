import sqlite3
from datetime import datetime

DB_NAME = "game.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
   
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS players (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        hp INTEGER DEFAULT 100,
        gold INTEGER DEFAULT 50,
        xp INTEGER DEFAULT 0,
        location TEXT DEFAULT 'Деревня новичков'
    )
    """)
   
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        player_id INTEGER,
        item_name TEXT NOT NULL,
        FOREIGN KEY (player_id) REFERENCES players(id)
    )
    """)
   
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        player_id INTEGER PRIMARY KEY,
        username TEXT NOT NULL,
        login_time TEXT NOT NULL
    )
    """)
   
    conn.commit()
    conn.close()

def login_or_register(username, password):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
   
    cursor.execute("SELECT id, password FROM players WHERE username = ?", (username,))
    user = cursor.fetchone()
   
    if user:
        if user[1] == password:
            player_id = user[0]
            start_session(player_id, username)
            conn.close()
            return True, player_id, "Вход выполнен!"
        else:
            conn.close()
            return False, None, "Неверный пароль!"
    else:
        cursor.execute("INSERT INTO players (username, password) VALUES (?, ?)", (username, password))
        player_id = cursor.lastrowid
        cursor.execute("INSERT INTO inventory (player_id, item_name) VALUES (?, ?)", (player_id, "Ржавый меч"))
        conn.commit()
        start_session(player_id, username)
        conn.close()
        return True, player_id, "Новый герой создан!"

def start_session(player_id, username):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    now = datetime.now().strftime("%H:%M:%S")
    cursor.execute("INSERT OR REPLACE INTO sessions (player_id, username, login_time) VALUES (?, ?, ?)",
                   (player_id, username, now))
    conn.commit()
    conn.close()

def end_session(player_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sessions WHERE player_id = ?", (player_id,))
    conn.commit()
    conn.close()

def get_player_data(player_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT username, hp, gold, xp, location FROM players WHERE id = ?", (player_id,))
    data = cursor.fetchone()
   
    cursor.execute("SELECT item_name FROM inventory WHERE player_id = ?", (player_id,))
    items = [row[0] for row in cursor.fetchall()]
   
    conn.close()
    return data, items

def update_player_state(player_id, hp, gold, xp, location):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE players
        SET hp = ?, gold = ?, xp = ?, location = ?
        WHERE id = ?
    """, (hp, gold, xp, location, player_id))
    conn.commit()
    conn.close()

def add_item(player_id, item_name):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO inventory (player_id, item_name) VALUES (?, ?)", (player_id, item_name))
    conn.commit()
    conn.close()

def get_leaderboard():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT username, xp, gold FROM players ORDER BY xp DESC, gold DESC LIMIT 10")
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_active_sessions():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT username, login_time FROM sessions")
    rows = cursor.fetchall()
    conn.close()
    return rows

def transfer_gold(sender_id, target_username, amount):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
   
    cursor.execute("SELECT gold FROM players WHERE id = ?", (sender_id,))
    sender_gold = cursor.fetchone()[0]
   
    if sender_gold < amount or amount <= 0:
        conn.close()
        return False, "Недостаточно золота!"
       
    cursor.execute("SELECT id FROM players WHERE username = ?", (target_username,))
    target = cursor.fetchone()
   
    if not target:
        conn.close()
        return False, "Игрок с таким именем не найден!"
       
    target_id = target[0]
    if target_id == sender_id:
        conn.close()
        return False, "Нельзя отправить золото самому себе!"
       
    cursor.execute("UPDATE players SET gold = gold - ? WHERE id = ?", (amount, sender_id))
    cursor.execute("UPDATE players SET gold = gold + ? WHERE id = ?", (amount, target_id))
    conn.commit()
    conn.close()
    return True, f"Передано {amount} золота игроку {target_username}!"