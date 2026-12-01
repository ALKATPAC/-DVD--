import tkinter as tk
from tkinter import ttk, messagebox
from database import DatabaseManager

class LoginWindow:
    """Окно авторизации пользователей"""
    def __init__(self, root):
        self.root = root
        self.db = DatabaseManager()
        
        # Скрыть главное окно до авторизации
        self.root.withdraw()
        
        # Создание окна авторизации
        self.login_window = tk.Toplevel()
        self.login_window.title("Авторизация")
        self.login_window.geometry("400x300")
        self.login_window.resizable(False, False)
        self.login_window.protocol("WM_DELETE_WINDOW", self.on_close)
        
        # Центрирование окна
        self.center_window(self.login_window, 400, 300)
        
        # Создание элементов интерфейса
        self.create_widgets()
    
    def center_window(self, window, width, height):
        """Центрирование окна на экране"""
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        window.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """Создание элементов интерфейса окна авторизации"""
        # Заголовок
        header_frame = tk.Frame(self.login_window, pady=15)
        header_frame.pack(fill="x")
        
        header_label = tk.Label(header_frame, text="Система управления DVD-прокатом", 
                               font=("Arial", 14, "bold"))
        header_label.pack()
        
        subtitle_label = tk.Label(header_frame, text="Пожалуйста, войдите в систему", 
                                 font=("Arial", 10))
        subtitle_label.pack(pady=5)
        
        # Форма авторизации
        form_frame = tk.Frame(self.login_window, padx=50)
        form_frame.pack(fill="both", expand=True)
        
        # Логин
        username_label = tk.Label(form_frame, text="Имя пользователя:", anchor="w")
        username_label.pack(fill="x", pady=(10, 0))
        
        self.username_entry = ttk.Entry(form_frame, width=30)
        self.username_entry.pack(fill="x", pady=(5, 10))
        
        # Пароль
        password_label = tk.Label(form_frame, text="Пароль:", anchor="w")
        password_label.pack(fill="x")
        
        self.password_entry = ttk.Entry(form_frame, width=30, show="*")
        self.password_entry.pack(fill="x", pady=(5, 20))
        
        # Кнопка входа
        login_button = ttk.Button(form_frame, text="Войти", command=self.login)
        login_button.pack(fill="x")
        
        # Привязка Enter к функции входа
        self.login_window.bind("<Return>", lambda event: self.login())
        
        # Фокус на поле логина
        self.username_entry.focus()
    
    def login(self):
        """Обработка входа пользователя"""
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not username or not password:
            messagebox.showerror("Ошибка", "Пожалуйста, введите имя пользователя и пароль")
            return
        
        # Проверка учетных данных
        user = self.db.authenticate_user(username, password)
        
        if user:
            # Запись в лог
            self.db.add_log(user['id'], "login", f"Пользователь {username} вошел в систему")
            
            # Закрытие окна авторизации
            self.login_window.destroy()
            
            # Отображение главного окна
            self.root.deiconify()
            
            # Импорт здесь для избежания циклических импортов
            from gui import MainApplication
            
            # Создание главного приложения
            app = MainApplication(self.root, user)
        else:
            messagebox.showerror("Ошибка", "Неверное имя пользователя или пароль")
    
    def on_close(self):
        """Обработка закрытия окна авторизации"""
        if messagebox.askokcancel("Выход", "Вы действительно хотите выйти?"):
            self.root.destroy()


class UserManager:
    def __init__(self, db):
        self.db = db
    
    def get_all_users(self):
        self.db.connect()
        self.db.cursor.execute("SELECT * FROM users ORDER BY username")
        users = self.db.fetchall()
        self.db.close()
        return users
    
    def add_user(self, username, password, role, full_name):
        self.db.connect()
        try:
            self.db.cursor.execute("INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)",
                                  (username, password, role, full_name))
            self.db.commit()
            return True, "Пользователь успешно добавлен"
        except sqlite3.IntegrityError:
            return False, "Пользователь с таким именем уже существует"
        finally:
            self.db.close()
    
    def update_user(self, user_id, username, password, role, full_name):
        """Обновление данных пользователя"""
        self.db.connect()
        try:
            if password:
                self.db.cursor.execute("UPDATE users SET username = ?, password = ?, role = ?, full_name = ? WHERE id = ?",
                                      (username, password, role, full_name, user_id))
            else:
                self.db.cursor.execute("UPDATE users SET username = ?, role = ?, full_name = ? WHERE id = ?",
                                      (username, role, full_name, user_id))
            self.db.commit()
            return True, "Данные пользователя успешно обновлены"
        except sqlite3.IntegrityError:
            return False, "Пользователь с таким именем уже существует"
        finally:
            self.db.close()
    
    def delete_user(self, user_id):
        """Удаление пользователя"""
        self.db.connect()
        self.db.cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        self.db.commit()
        self.db.close()
        return True, "Пользователь успешно удален"
    
    def change_password(self, user_id, old_password, new_password):
        """Изменение пароля пользователя"""
        self.db.connect()
        self.db.cursor.execute("SELECT password FROM users WHERE id = ?", (user_id,))
        user = self.db.fetchone()
        
        if not user or user['password'] != old_password:
            self.db.close()
            return False, "Неверный текущий пароль"
        
        self.db.cursor.execute("UPDATE users SET password = ? WHERE id = ?", (new_password, user_id))
        self.db.commit()
        self.db.close()
        return True, "Пароль успешно изменен"