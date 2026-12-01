import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime

# Импорт модулей приложения
from database import DatabaseManager
from clients import ClientFrame
from discs import DiscFrame
from rentals import RentalFrame
from reports import ReportFrame


class MainApplication(tk.Frame):
    """Главное окно приложения DVD-проката"""
    def __init__(self, parent, user):
        super().__init__(parent)
        self.parent = parent
        self.user = user
        self.db = DatabaseManager()
        
        # Настройка главного окна
        self.parent.title(f"DVD Прокат - {user['username']} ({user['role']})")
        
        # Создание элементов интерфейса
        self.create_widgets()
        
        # Запись в лог о входе в систему
        self.db.add_log(user['id'], "login", "Вход в систему")
        
        # Отображение фрейма
        self.pack(fill="both", expand=True)
    
    def create_widgets(self):
        """Создание элементов интерфейса"""
        # Создание меню
        self.create_menu()
        
        # Создание вкладок
        self.create_tabs()
    
    def create_menu(self):
        """Создание главного меню"""
        menubar = tk.Menu(self.parent)
        
        # Меню "Файл"
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Выход", command=self.exit_application)
        menubar.add_cascade(label="Файл", menu=file_menu)
        
        # Меню "Справка"
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="О программе", command=self.show_about)
        menubar.add_cascade(label="Справка", menu=help_menu)
        
        # Установка меню для главного окна
        self.parent.config(menu=menubar)
    
    def create_tabs(self):
        """Создание вкладок"""
        # Создание виджета вкладок
        self.notebook = ttk.Notebook(self)
        
        # Создание фреймов для каждой вкладки
        self.clients_frame = ClientFrame(self.notebook, self.user)
        self.discs_frame = DiscFrame(self.notebook, self.user)
        self.rentals_frame = RentalFrame(self.notebook, self.user)
        self.reports_frame = ReportFrame(self.notebook, self.user)
        
        # Добавление фреймов на вкладки
        self.notebook.add(self.clients_frame, text="Клиенты")
        self.notebook.add(self.discs_frame, text="Диски")
        self.notebook.add(self.rentals_frame, text="Аренда")
        self.notebook.add(self.reports_frame, text="Отчеты")
        
        # Размещение виджета вкладок
        self.notebook.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Привязка события смены вкладки
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
    
    def on_tab_changed(self, event):
        """Обработка события смены вкладки"""
        # Получение индекса текущей вкладки
        current_tab = self.notebook.index("current")
        
        # Обновление данных на текущей вкладке
        if current_tab == 0:  # Клиенты
            self.clients_frame.load_clients()
        elif current_tab == 1:  # Диски
            self.discs_frame.load_discs()
        elif current_tab == 2:  # Аренда
            self.rentals_frame.load_rentals()
    
    def exit_application(self):
        """Выход из приложения"""
        # Запись в лог о выходе из системы
        self.db.add_log(self.user['id'], "logout", "Выход из системы")
        
        # Закрытие главного окна
        self.parent.destroy()
    
    def show_about(self):
        """Отображение информации о программе"""
        about_text = """
        DVD Прокат - Система управления
        Версия 1.0
        
        Система для управления DVD-прокатом,
        включающая функции учета клиентов, дисков,
        аренды и формирования отчетов.
        
        © 2023 Все права защищены
        """
        
        messagebox.showinfo("О программе", about_text)


class AdminPanel(tk.Toplevel):
    """Панель администратора"""
    def __init__(self, parent, user):
        super().__init__(parent)
        self.parent = parent
        self.user = user
        self.db = DatabaseManager()
        
        # Настройка окна
        self.title("Панель администратора")
        self.geometry("800x600")
        self.minsize(800, 600)
        self.transient(parent)
        
        # Создание элементов интерфейса
        self.create_widgets()
        
        # Центрирование окна
        self.center_window()
    
    def center_window(self):
        """Центрирование окна на экране"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """Создание элементов интерфейса"""
        # Создание вкладок
        notebook = ttk.Notebook(self)
        
        # Вкладка "Пользователи"
        users_frame = ttk.Frame(notebook)
        self.create_users_tab(users_frame)
        
        # Вкладка "Журнал"
        logs_frame = ttk.Frame(notebook)
        self.create_logs_tab(logs_frame)
        
        # Вкладка "Настройки"
        settings_frame = ttk.Frame(notebook)
        self.create_settings_tab(settings_frame)
        
        # Добавление вкладок
        notebook.add(users_frame, text="Пользователи")
        notebook.add(logs_frame, text="Журнал")
        notebook.add(settings_frame, text="Настройки")
        
        # Размещение виджета вкладок
        notebook.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Кнопка закрытия
        ttk.Button(self, text="Закрыть", command=self.destroy).pack(pady=10)
    
    def create_users_tab(self, parent):
        """Создание вкладки управления пользователями"""
        # Верхняя панель с кнопками
        top_frame = ttk.Frame(parent)
        top_frame.pack(fill="x", padx=10, pady=10)
        
        # Кнопки управления
        ttk.Button(top_frame, text="Добавить пользователя", command=self.add_user).pack(side="left", padx=5)
        ttk.Button(top_frame, text="Редактировать", command=self.edit_user).pack(side="left", padx=5)
        ttk.Button(top_frame, text="Удалить", command=self.delete_user).pack(side="left", padx=5)
        
        # Таблица пользователей
        columns = ('id', 'username', 'full_name', 'role', 'last_login')
        self.users_tree = ttk.Treeview(parent, columns=columns, show='headings')
        
        # Определение заголовков
        self.users_tree.heading('id', text='ID')
        self.users_tree.heading('username', text='Логин')
        self.users_tree.heading('full_name', text='ФИО')
        self.users_tree.heading('role', text='Роль')
        self.users_tree.heading('last_login', text='Последний вход')
        
        # Определение ширины столбцов
        self.users_tree.column('id', width=50, anchor='center')
        self.users_tree.column('username', width=150)
        self.users_tree.column('full_name', width=200)
        self.users_tree.column('role', width=100, anchor='center')
        self.users_tree.column('last_login', width=150, anchor='center')
        
        # Добавление полосы прокрутки
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.users_tree.yview)
        self.users_tree.configure(yscrollcommand=scrollbar.set)
        
        # Размещение таблицы и полосы прокрутки
        self.users_tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        scrollbar.pack(side="right", fill="y", padx=(0, 10), pady=(0, 10))
        
        # Загрузка списка пользователей
        self.load_users()
    
    def create_logs_tab(self, parent):
        """Создание вкладки просмотра журнала"""
        # Верхняя панель с фильтрами
        top_frame = ttk.Frame(parent)
        top_frame.pack(fill="x", padx=10, pady=10)
        
        # Фильтр по пользователю
        ttk.Label(top_frame, text="Пользователь:").pack(side="left", padx=(0, 5))
        self.user_filter_var = tk.StringVar(value="Все")
        user_combobox = ttk.Combobox(top_frame, textvariable=self.user_filter_var, width=15)
        user_combobox.pack(side="left", padx=5)
        
        # Фильтр по действию
        ttk.Label(top_frame, text="Действие:").pack(side="left", padx=(20, 5))
        self.action_filter_var = tk.StringVar(value="Все")
        action_combobox = ttk.Combobox(top_frame, textvariable=self.action_filter_var, width=15)
        action_combobox.pack(side="left", padx=5)
        
        # Кнопка применения фильтров
        ttk.Button(top_frame, text="Применить", command=self.load_logs).pack(side="left", padx=20)
        
        # Кнопка экспорта журнала
        ttk.Button(top_frame, text="Экспорт", command=self.export_logs).pack(side="right", padx=5)
        
        # Таблица журнала
        columns = ('id', 'timestamp', 'username', 'action', 'details')
        self.logs_tree = ttk.Treeview(parent, columns=columns, show='headings')
        
        # Определение заголовков
        self.logs_tree.heading('id', text='ID')
        self.logs_tree.heading('timestamp', text='Дата и время')
        self.logs_tree.heading('username', text='Пользователь')
        self.logs_tree.heading('action', text='Действие')
        self.logs_tree.heading('details', text='Детали')
        
        # Определение ширины столбцов
        self.logs_tree.column('id', width=50, anchor='center')
        self.logs_tree.column('timestamp', width=150, anchor='center')
        self.logs_tree.column('username', width=150)
        self.logs_tree.column('action', width=150)
        self.logs_tree.column('details', width=250)
        
        # Добавление полосы прокрутки
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.logs_tree.yview)
        self.logs_tree.configure(yscrollcommand=scrollbar.set)
        
        # Размещение таблицы и полосы прокрутки
        self.logs_tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        scrollbar.pack(side="right", fill="y", padx=(0, 10), pady=(0, 10))
        
        # Загрузка журнала
        self.load_logs()
        
        # Заполнение списков для фильтров
        self.load_filter_values()
    
    def create_settings_tab(self, parent):
        """Создание вкладки настроек"""
        # Фрейм с настройками
        settings_frame = ttk.LabelFrame(parent, text="Настройки системы", padding=20)
        settings_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Настройки базы данных
        ttk.Label(settings_frame, text="Путь к базе данных:").grid(row=0, column=0, sticky="w", pady=(0, 10))
        self.db_path_var = tk.StringVar(value="dvd_rental.db")
        ttk.Entry(settings_frame, textvariable=self.db_path_var, width=40).grid(row=0, column=1, sticky="ew", pady=(0, 10))
        ttk.Button(settings_frame, text="Обзор", command=self.browse_db_path).grid(row=0, column=2, padx=5, pady=(0, 10))
        
        # Настройки резервного копирования
        ttk.Label(settings_frame, text="Автоматическое резервное копирование:").grid(row=1, column=0, sticky="w", pady=(0, 10))
        self.backup_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(settings_frame, variable=self.backup_var).grid(row=1, column=1, sticky="w", pady=(0, 10))
        
        # Интервал резервного копирования
        ttk.Label(settings_frame, text="Интервал (дней):").grid(row=2, column=0, sticky="w", pady=(0, 10))
        self.backup_interval_var = tk.StringVar(value="7")
        ttk.Entry(settings_frame, textvariable=self.backup_interval_var, width=10).grid(row=2, column=1, sticky="w", pady=(0, 10))
        
        # Кнопка сохранения настроек
        ttk.Button(settings_frame, text="Сохранить настройки", command=self.save_settings).grid(row=3, column=0, columnspan=3, pady=20)
        
        # Кнопка создания резервной копии
        ttk.Button(settings_frame, text="Создать резервную копию сейчас", command=self.create_backup).grid(row=4, column=0, columnspan=3)
    
    def load_users(self):
        """Загрузка списка пользователей"""
        # Очистка таблицы
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)
        
        # Получение списка пользователей
        self.db.connect()
        self.db.cursor.execute("""
            SELECT u.*, 
                   (SELECT MAX(timestamp) FROM logs WHERE user_id = u.id) as last_login
            FROM users u
            ORDER BY u.username
        """)
        users = self.db.fetchall()
        self.db.close()
        
        # Отображение пользователей в таблице
        for user in users:
            # Форматирование даты последнего входа
            last_login = "Нет данных"
            if user['last_login']:
                last_login = datetime.strptime(user['last_login'], '%Y-%m-%d %H:%M:%S').strftime('%d.%m.%Y %H:%M')
            
            # Добавление строки в таблицу
            self.users_tree.insert('', 'end', values=(
                user['id'],
                user['username'],
                user['full_name'],
                user['role'],
                last_login
            ))
    
    def load_logs(self):
        """Загрузка журнала действий"""
        # Очистка таблицы
        for item in self.logs_tree.get_children():
            self.logs_tree.delete(item)
        
        # Получение журнала с учетом фильтров
        self.db.connect()
        
        query = """
            SELECT l.*, u.username 
            FROM logs l
            JOIN users u ON l.user_id = u.id
            WHERE 1=1
        """
        params = []
        
        # Применение фильтра по пользователю
        if hasattr(self, 'user_filter_var') and self.user_filter_var.get() != "Все":
            query += " AND u.username = ?"
            params.append(self.user_filter_var.get())
        
        # Применение фильтра по действию
        if hasattr(self, 'action_filter_var') and self.action_filter_var.get() != "Все":
            query += " AND l.action = ?"
            params.append(self.action_filter_var.get())
        
        query += " ORDER BY l.timestamp DESC LIMIT 1000"
        
        self.db.cursor.execute(query, params)
        logs = self.db.fetchall()
        self.db.close()
        
        # Отображение журнала в таблице
        for log in logs:
            # Форматирование даты и времени
            timestamp = datetime.strptime(log['timestamp'], '%Y-%m-%d %H:%M:%S').strftime('%d.%m.%Y %H:%M:%S')
            
            # Добавление строки в таблицу
            self.logs_tree.insert('', 'end', values=(
                log['id'],
                timestamp,
                log['username'],
                log['action'],
                log['details']
            ))
    
    def load_filter_values(self):
        """Загрузка значений для фильтров"""
        self.db.connect()
        
        # Получение списка пользователей для фильтра
        self.db.cursor.execute("SELECT DISTINCT username FROM users ORDER BY username")
        users = ["Все"] + [row['username'] for row in self.db.fetchall()]
        
        # Получение списка действий для фильтра
        self.db.cursor.execute("SELECT DISTINCT action FROM logs ORDER BY action")
        actions = ["Все"] + [row['action'] for row in self.db.fetchall()]
        
        self.db.close()
        
        # Обновление списков в комбобоксах
        if hasattr(self, 'user_filter_var'):
            user_combobox = self.nametowidget(self.user_filter_var._name)
            user_combobox['values'] = users
        
        if hasattr(self, 'action_filter_var'):
            action_combobox = self.nametowidget(self.action_filter_var._name)
            action_combobox['values'] = actions
    
    def add_user(self):
        """Добавление нового пользователя"""
        # Здесь будет реализация добавления пользователя
        messagebox.showinfo("Информация", "Функция добавления пользователя будет реализована позже")
    
    def edit_user(self):
        """Редактирование пользователя"""
        # Здесь будет реализация редактирования пользователя
        messagebox.showinfo("Информация", "Функция редактирования пользователя будет реализована позже")
    
    def delete_user(self):
        """Удаление пользователя"""
        # Здесь будет реализация удаления пользователя
        messagebox.showinfo("Информация", "Функция удаления пользователя будет реализована позже")
    
    def export_logs(self):
        """Экспорт журнала в файл"""
        # Здесь будет реализация экспорта журнала
        messagebox.showinfo("Информация", "Функция экспорта журнала будет реализована позже")
    
    def browse_db_path(self):
        """Выбор пути к базе данных"""
        # Здесь будет реализация выбора пути к базе данных
        messagebox.showinfo("Информация", "Функция выбора пути к базе данных будет реализована позже")
    
    def save_settings(self):
        """Сохранение настроек"""
        # Здесь будет реализация сохранения настроек
        messagebox.showinfo("Информация", "Функция сохранения настроек будет реализована позже")
    
    def create_backup(self):
        """Создание резервной копии базы данных"""
        # Здесь будет реализация создания резервной копии
        messagebox.showinfo("Информация", "Функция создания резервной копии будет реализована позже")