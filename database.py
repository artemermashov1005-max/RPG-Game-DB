import sqlite3
from datetime import datetime

class DatabaseManager:
    # Паттерн подключения и создания таблиц взят из:
    # https://github.com/cgatama/Databases-and-SQL-for-Data-Science-with-Python/blob/main/Week4_Insert_Update_SQLite.ipynb
    def __init__(self, db_path="game.db"):
        self.db_path = db_path
        self.init_tables()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def init_tables(self):
        conn = self._get_connection()
        cursor_obj = conn.cursor()

        table_players = """
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            hp INTEGER DEFAULT 100,
            gold INTEGER DEFAULT 50,
            xp INTEGER DEFAULT 0,
            location TEXT DEFAULT 'Деревня новичков'
        );
        """
        table_inventory = """
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_id INTEGER,
            item_name TEXT NOT NULL,
            FOREIGN KEY (player_id) REFERENCES players(id)
        );
        """
        table_sessions = """
        CREATE TABLE IF NOT EXISTS sessions (
            player_id INTEGER PRIMARY KEY,
            username TEXT NOT NULL,
            login_time TEXT NOT NULL
        );
        """

        cursor_obj.execute(table_players)
        cursor_obj.execute(table_inventory)
        cursor_obj.execute(table_sessions)
        conn.commit()
        conn.close()

    # Паттерн вставки и выборки пользователя по логину и паролю взят из:
    # https://gist.github.com/PolBaladas/07bfcdefb5c1c57cdeb5
    def login_or_register(self, username, password):
        con = self._get_connection()
        cur = con.cursor()
        cur.execute("SELECT id, password FROM players WHERE username = ?", (username,))
        user_row = cur.fetchone()

        if user_row:
            if user_row[1] == password:
                player_id = user_row[0]
                con.close()
                self.start_session(player_id, username)
                return True, player_id, "Вход выполнен!"
            con.close()
            return False, None, "Неверный пароль!"

        cur.execute("INSERT INTO players (username, password) VALUES (?, ?)", (username, password))
        player_id = cur.lastrowid
        cur.execute("INSERT INTO inventory (player_id, item_name) VALUES (?, ?)", (player_id, "Ржавый меч"))
        con.commit()
        con.close()
        self.start_session(player_id, username)
        return True, player_id, "Новый герой создан!"

    def start_session(self, player_id, username):
        con = self._get_connection()
        cur = con.cursor()
        now = datetime.now().strftime("%H:%M:%S")
        cur.execute(
            "INSERT OR REPLACE INTO sessions (player_id, username, login_time) VALUES (?, ?, ?)",
            (player_id, username, now)
        )
        con.commit()
        con.close()

    def end_session(self, player_id):
        con = self._get_connection()
        cur = con.cursor()
        cur.execute("DELETE FROM sessions WHERE player_id = ?", (player_id,))
        con.commit()
        con.close()

    # Паттерн извлечения записей (fetchone / fetchall) и закрытия соединения взят из:
    # https://gist.github.com/thomasthaddeus/c2f0ce5d62910f6bc8c875bd7a17b678
    def get_player_data(self, player_id):
        con = self._get_connection()
        cur = con.cursor()
        data = cur.execute(
            "SELECT username, hp, gold, xp, location FROM players WHERE id = ?",
            (player_id,)
        ).fetchone()
        items = [
            row[0] for row in cur.execute(
                "SELECT item_name FROM inventory WHERE player_id = ?",
                (player_id,)
            ).fetchall()
        ]
        con.close()
        return data, items

    def update_player_state(self, player_id, hp, gold, xp, location):
        con = self._get_connection()
        cur = con.cursor()
        cur.execute(
            "UPDATE players SET hp = ?, gold = ?, xp = ?, location = ? WHERE id = ?",
            (hp, gold, xp, location, player_id)
        )
        con.commit()
        con.close()

    def add_item(self, player_id, item_name):
        con = self._get_connection()
        cur = con.cursor()
        cur.execute("INSERT INTO inventory (player_id, item_name) VALUES (?, ?)", (player_id, item_name))
        con.commit()
        con.close()

    def get_leaderboard(self):
        con = self._get_connection()
        cur = con.cursor()
        rows = cur.execute(
            "SELECT username, xp, gold FROM players ORDER BY xp DESC, gold DESC LIMIT 10"
        ).fetchall()
        con.close()
        return rows

    def get_active_sessions(self):
        con = self._get_connection()
        cur = con.cursor()
        rows = cur.execute("SELECT username, login_time FROM sessions").fetchall()
        con.close()
        return rows

    # Паттерн дебета/кредита с проверкой баланса и откатом транзакции при сбое взят из:
    # https://github.com/resonatehq-examples/example-money-transfer-py
    # https://github.com/agiledragon/transfer-money-python/blob/master/domain/model/local_account/local_money_dest.py
    def transfer_gold(self, sender_id, target_username, amount):
        con = self._get_connection()
        cur = con.cursor()
        try:
            sender_row = cur.execute("SELECT gold FROM players WHERE id = ?", (sender_id,)).fetchone()
            if not sender_row or sender_row[0] < amount or amount <= 0:
                con.close()
                return False, "Недостаточно золота!"

            target_row = cur.execute("SELECT id FROM players WHERE username = ?", (target_username,)).fetchone()
            if not target_row:
                con.close()
                return False, "Игрок с таким именем не найден!"

            target_id = target_row[0]
            if target_id == sender_id:
                con.close()
                return False, "Нельзя отправить золото самому себе!"

            # Шаг 1: Debit (списание со счёта отправителя)
            cur.execute("UPDATE players SET gold = gold - ? WHERE id = ?", (amount, sender_id))
            # Шаг 2: Credit (зачисление на счёт получателя)
            cur.execute("UPDATE players SET gold = gold + ? WHERE id = ?", (amount, target_id))
            con.commit()
            con.close()
            return True, f"Передано {amount} золота игроку {target_username}!"
        except sqlite3.Error as err:
            # Компенсация (откат) при сбое транзакции
            con.rollback()
            con.close()
            return False, f"Ошибка транзакции: {err}"