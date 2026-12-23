import tkinter as tk
from tkinter import messagebox, simpledialog
import random
from database import DatabaseManager

# Модель игрока адаптирована из:
# https://github.com
class Player:
    def __init__(self, player_id=None, username="", hp=100, gold=50, xp=0, location="Деревня новичков", inventory=None):
        self.player_id = player_id
        self.username = username
        self.hp = hp
        self.gold = gold
        self.xp = xp
        self.location = location
        self.inventory = inventory if inventory is not None else []

    def is_alive(self):
        return self.hp > 10

# Главный контроллер GUI взят по архитектуре из:
# https://github.com
# https://github.com
class RPGGameApp:
    # Константы мира и лута по структуре из:
    # https://github.com
    LOCATIONS = ["Деревня новичков", "Тёмный лес", "Заброшенные руины", "Логово дракона"]
    LOOT_ITEMS = ["Зелье лечения", "Стальной щит", "Древний амулет", "Кольцо удачи", "Серебряный кинжал"]

    def __init__(self, root):
        self.root = root
        self.root.title("RPG Project — Текстовая ролевая игра с БД")
        self.root.geometry("700x520")
        self.root.resizable(False, False)

        self.db = DatabaseManager()
        self.player = Player()

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.show_login_screen()

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    # Экран входа и регистрации адаптирован из:
    # https://github.com
    def show_login_screen(self):
        self.clear_window()
        frame = tk.Frame(self.root, pady=60)
        frame.pack()

        tk.Label(frame, text="ВХОД В ИГРУ", font=("Arial", 18, "bold")).pack(pady=10)
        tk.Label(
            frame,
            text="Введите имя героя и пароль.\nЕсли героя нет — он создастся автоматически.",
            font=("Arial", 10)
        ).pack(pady=5)

        tk.Label(frame, text="Имя героя (Логин):", font=("Arial", 11)).pack(pady=(15, 2))
        self.entry_user = tk.Entry(frame, font=("Arial", 12), width=25)
        self.entry_user.pack()

        tk.Label(frame, text="Пароль:", font=("Arial", 11)).pack(pady=(10, 2))
        self.entry_pass = tk.Entry(frame, font=("Arial", 12), width=25, show="*")
        self.entry_pass.pack()

        btn_login = tk.Button(
            frame,
            text="Войти / Создать героя",
            font=("Arial", 12, "bold"),
            bg="#4CAF50",
            fg="white",
            width=22,
            command=self.handle_login
        )
        btn_login.pack(pady=20)

    def handle_login(self):
        user = self.entry_user.get().strip()
        pwd = self.entry_pass.get().strip()

        if not user or not pwd:
            messagebox.showwarning("Ошибка", "Заполните логин и пароль!")
            return

        success, p_id, msg = self.db.login_or_register(user, pwd)
        if success:
            self.player.player_id = p_id
            messagebox.showinfo("Успех", msg)
            self.load_player()
            self.show_game_screen()
        else:
            messagebox.showerror("Ошибка входа", msg)

    def load_player(self):
        data, items = self.db.get_player_data(self.player.player_id)
        self.player.username, self.player.hp, self.player.gold, self.player.xp, self.player.location = data
        self.player.inventory = items

    def save_player(self):
        self.db.update_player_state(
            self.player.player_id,
            self.player.hp,
            self.player.gold,
            self.player.xp,
            self.player.location
        )




    # Компоновка игрового окна (верхняя панель, журнал, инвентарь, кнопки действий) взята из:
    # https://github.com
    # https://github.com
    def show_game_screen(self):
        self.clear_window()

        top_frame = tk.Frame(self.root, bg="#2c3e50", pady=10, padx=15)
        top_frame.pack(fill="x")

        self.lbl_stats = tk.Label(top_frame, text="", font=("Arial", 11, "bold"), bg="#2c3e50", fg="white")
        self.lbl_stats.pack(side="left")

        btn_logout = tk.Button(top_frame, text="Выйти из аккаунта", bg="#e74c3c", fg="white", command=self.logout)
        btn_logout.pack(side="right")

        mid_frame = tk.Frame(self.root, padx=15, pady=10)
        mid_frame.pack(fill="both", expand=True)

        left_frame = tk.Frame(mid_frame)
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

        tk.Label(left_frame, text="Журнал приключений:", font=("Arial", 11, "bold")).pack(anchor="w")
        self.log_text = tk.Text(left_frame, height=14, width=48, font=("Arial", 10), state="disabled", wrap="word")
        self.log_text.pack(fill="both", expand=True, pady=5)

        right_frame = tk.Frame(mid_frame, width=200)
        right_frame.pack(side="right", fill="y")

        tk.Label(right_frame, text="Инвентарь:", font=("Arial", 11, "bold")).pack(anchor="w")
        self.inv_listbox = tk.Listbox(right_frame, height=14, width=25, font=("Arial", 10))
        self.inv_listbox.pack(fill="both", expand=True, pady=5)

        action_frame = tk.LabelFrame(self.root, text="Действия в мире", font=("Arial", 10, "bold"), padx=10, pady=8)
        action_frame.pack(fill="x", padx=15, pady=5)

        tk.Button(action_frame, text="Сменить локацию", width=18, command=self.change_location).grid(row=0, column=0, padx=5, pady=3)
        tk.Button(action_frame, text="Искать приключения", width=18, bg="#f39c12", fg="white", command=self.explore).grid(row=0, column=1, padx=5, pady=3)
        tk.Button(action_frame, text="Отдохнуть (20 зол.)", width=18, command=self.rest).grid(row=0, column=2, padx=5, pady=3)

        db_frame = tk.LabelFrame(self.root, text="Взаимодействие и статистика (База данных)", font=("Arial", 10, "bold"), padx=10, pady=8)
        db_frame.pack(fill="x", padx=15, pady=(0, 10))

        tk.Button(db_frame, text="Таблица лидеров", width=18, command=self.show_leaderboard).grid(row=0, column=0, padx=5, pady=3)
        tk.Button(db_frame, text="Кто сейчас в игре", width=18, command=self.show_sessions).grid(row=0, column=1, padx=5, pady=3)
        tk.Button(db_frame, text="Передать золото", width=18, bg="#3498db", fg="white", command=self.send_gold).grid(row=0, column=2, padx=5, pady=3)

        self.refresh_ui()
        self.add_log(f"Добро пожаловать, {self.player.username}! Вы находитесь в локации: {self.player.location}.")

    def refresh_ui(self):
        self.load_player()
        self.lbl_stats.config(
            text=f"Герой: {self.player.username}  |  Здоровье: {self.player.hp} HP  |  Золото: {self.player.gold}  |  Опыт: {self.player.xp} XP  |  Локация: {self.player.location}"
        )
        self.inv_listbox.delete(0, tk.END)
        for item in self.player.inventory:
            self.inv_listbox.insert(tk.END, f"• {item}")

    # Паттерн безопасной записи в read-only текстовый виджет с автопрокруткой взят из:
    # https://github.com
    def add_log(self, message):
        self.log_text.config(state="normal")
        self.log_text.insert(tk.END, message + "\n\n")
        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")

    # Логика перемещения по локациям, случайных боёв, лута и лечения адаптирована из:
    # https://github.com
    # https://github.com
    def change_location(self):
        current_idx = self.LOCATIONS.index(self.player.location) if self.player.location in self.LOCATIONS else 0
        self.player.location = self.LOCATIONS[(current_idx + 1) % len(self.LOCATIONS)]
        self.save_player()
        self.refresh_ui()
        self.add_log(f"Вы перешли в локацию: {self.player.location}. Прогресс сохранён в БД.")

    def explore(self):
        if not self.player.is_alive():
            messagebox.showwarning("Мало здоровья", "У вас слишком мало здоровья! Отдохните перед походом.")
            return

        event = random.choice(["monster", "chest", "nothing"])

        if event == "monster":
            dmg = random.randint(10, 25)
            reward_gold = random.randint(15, 40)
            reward_xp = random.randint(10, 30)
            self.player.hp = max(1, self.player.hp - dmg)
            self.player.gold += reward_gold
            self.player.xp += reward_xp
            self.add_log(
                f"[{self.player.location}] На вас напал монстр! Вы победили, потеряв {dmg} HP, "
                f"но получили {reward_gold} золота и {reward_xp} опыта."
            )
        elif event == "chest":
            loot = random.choice(self.LOOT_ITEMS)
            self.db.add_item(self.player.player_id, loot)
            self.player.xp += 15
            self.add_log(
                f"[{self.player.location}] Вы нашли сундук! Внутри обнаружен предмет: «{loot}» (+15 XP). "
                f"Предмет добавлен в инвентарь."
            )
        else:
            self.add_log(f"[{self.player.location}] Вы осмотрели окрестности, но ничего интересного не нашли.")

        self.save_player()
        self.refresh_ui()

    def rest(self):
        if self.player.hp >= 100:
            self.add_log("Ваше здоровье и так на максимуме (100 HP).")
            return
        if self.player.gold < 20:
            messagebox.showwarning("Нет золота", "Для отдыха в таверне нужно 20 золота!")
            return
        self.player.gold -= 20
        self.player.hp = 100
        self.save_player()
        self.refresh_ui()
        self.add_log("Вы отдохнули в таверне за 20 золота. Здоровье полностью восстановлено (100 HP)!")

    def show_leaderboard(self):
        leaders = self.db.get_leaderboard()
        text = "ТОП ИГРОКОВ (по опыту и золоту):\n\n"
        for i, (name, xp, gold) in enumerate(leaders, 1):
            text += f"{i}. {name} — {xp} XP | {gold} золота\n"
        messagebox.showinfo("Таблица лидеров", text)

    def show_sessions(self):
        sessions = self.db.get_active_sessions()
        text = "АКТИВНЫЕ СЕССИИ (кто сейчас онлайн):\n\n"
        for name, time_in in sessions:
            text += f"• {name} (вошёл в {time_in})\n"
        messagebox.showinfo("Игроки онлайн", text)

    # Диалоговый ввод получателя и суммы перевода адаптирован из:
    # https://github.com
    # https://github.com
    def send_gold(self):
        target = simpledialog.askstring("Передача золота", "Введите имя (логин) игрока, которому хотите отправить золото:")
        if not target:
            return
        amount = simpledialog.askinteger("Передача золота", f"Сколько золота отправить игроку {target}?", minvalue=1)
        if not amount:
            return

        ok, msg = self.db.transfer_gold(self.player.player_id, target.strip(), amount)
        if ok:
            self.refresh_ui()
            self.add_log(f"[Транзакция БД] {msg}")
            messagebox.showinfo("Успех", msg)
        else:
            messagebox.showerror("Ошибка", msg)

    def logout(self):
        if self.player.player_id:
            self.db.end_session(self.player.player_id)
        self.player = Player()
        self.show_login_screen()

    def on_closing(self):
        if self.player.player_id:
            self.db.end_session(self.player.player_id)
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = RPGGameApp(root)
    root.mainloop()