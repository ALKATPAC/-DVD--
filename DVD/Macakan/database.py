import sqlite3
import os
from datetime import datetime

def create_database():
    """Создание базы данных и необходимых таблиц"""
    conn = sqlite3.connect('dvd_rental.db')
    cursor = conn.cursor()
    
    # Создание таблицы пользователей (сотрудников)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL,
        full_name TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Создание таблицы клиентов
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        phone TEXT,
        address TEXT,
        passport TEXT,
        registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Создание таблицы жанров
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS genres (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL
    )
    ''')
    
    # Создание таблицы дисков
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS discs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        genre_id INTEGER,
        release_year INTEGER,
        director TEXT,
        actors TEXT,
        description TEXT,
        quantity INTEGER DEFAULT 1,
        price_per_day REAL NOT NULL,
        FOREIGN KEY (genre_id) REFERENCES genres (id)
    )
    ''')
    
    # Создание таблицы аренды
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS rentals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER NOT NULL,
        disc_id INTEGER NOT NULL,
        rental_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        return_date TIMESTAMP,
        expected_return_date TIMESTAMP NOT NULL,
        rental_days INTEGER NOT NULL,
        price REAL NOT NULL,
        status TEXT DEFAULT 'active',
        fine REAL DEFAULT 0,
        condition_on_return TEXT,
        user_id INTEGER,
        total_cost REAL DEFAULT 0,
        actual_return_date TIMESTAMP,
        notes TEXT,
        FOREIGN KEY (client_id) REFERENCES clients (id),
        FOREIGN KEY (disc_id) REFERENCES discs (id),
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    ''')
    
    # Создание таблицы тарифов и штрафов
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tariffs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        daily_rate REAL NOT NULL,
        late_fee_per_day REAL NOT NULL,
        damage_fee REAL NOT NULL
    )
    ''')
    
    # Создание таблицы логов
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        action TEXT NOT NULL,
        details TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    ''')
    
    # Добавление администратора по умолчанию
    cursor.execute("SELECT * FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)",
                      ('admin', 'admin123', 'admin', 'Администратор системы'))
    
    # Добавление базовых жанров
    genres = ['Боевик', 'Комедия', 'Драма', 'Ужасы', 'Фантастика', 'Мультфильм', 'Документальный', 'Триллер']
    for genre in genres:
        cursor.execute("SELECT * FROM genres WHERE name = ?", (genre,))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO genres (name) VALUES (?)", (genre,))
    
    # Добавление базовых тарифов
    cursor.execute("SELECT * FROM tariffs WHERE name = 'Стандартный'")
    if not cursor.fetchone():
        cursor.execute("INSERT INTO tariffs (name, daily_rate, late_fee_per_day, damage_fee) VALUES (?, ?, ?, ?)",
                      ('Стандартный', 100.0, 50.0, 1000.0))
    
    conn.commit()
    conn.close()
    
    print("База данных успешно создана!")


class DatabaseManager:
    """Класс для работы с базой данных"""
    def __init__(self, db_name='dvd_rental.db'):
        self.db_name = db_name
        self.conn = None
        self.cursor = None
    
    def connect(self):
        """Подключение к базе данных"""
        self.conn = sqlite3.connect(self.db_name)
        self.conn.row_factory = sqlite3.Row  # Для доступа к столбцам по имени
        self.cursor = self.conn.cursor()
        return self.cursor
    
    def close(self):
        """Закрытие соединения с базой данных"""
        if self.conn:
            self.conn.commit()
            self.conn.close()
    
    def execute(self, query, params=()):
        """Выполнение запроса"""
        if not self.conn:
            self.connect()
        self.cursor.execute(query, params)
        return self.cursor
    
    def fetchall(self):
        """Получение всех результатов запроса"""
        return self.cursor.fetchall()
    
    def fetchone(self):
        """Получение одного результата запроса"""
        return self.cursor.fetchone()
    
    def commit(self):
        """Сохранение изменений"""
        self.conn.commit()

    # Методы для работы с пользователями
    def authenticate_user(self, username, password):
        """Аутентификация пользователя"""
        self.connect()
        self.cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))
        user = self.cursor.fetchone()
        self.close()
        return user
    
    def add_log(self, user_id, action, details):
        """Добавление записи в лог"""
        self.connect()
        self.cursor.execute("INSERT INTO logs (user_id, action, details) VALUES (?, ?, ?)",
                          (user_id, action, details))
        self.conn.commit()
        self.close()
    
    # Методы для работы с клиентами
    def get_all_clients(self):
        """Получение всех клиентов"""
        self.connect()
        self.cursor.execute("SELECT * FROM clients ORDER BY full_name")
        clients = self.cursor.fetchall()
        self.close()
        return clients
    
    def search_clients(self, search_term):
        """Поиск клиентов по имени или телефону"""
        self.connect()
        search_term = f"%{search_term}%"
        self.cursor.execute("SELECT * FROM clients WHERE full_name LIKE ? OR phone LIKE ?", 
                          (search_term, search_term))
        clients = self.cursor.fetchall()
        self.close()
        return clients
    
    def add_client(self, full_name, phone, address, passport):
        """Добавление нового клиента"""
        self.connect()
        self.cursor.execute("INSERT INTO clients (full_name, phone, address, passport) VALUES (?, ?, ?, ?)",
                          (full_name, phone, address, passport))
        client_id = self.cursor.lastrowid
        self.conn.commit()
        self.close()
        return client_id
    
    def update_client(self, client_id, full_name, phone, address, passport):
        """Обновление данных клиента"""
        self.connect()
        self.cursor.execute("UPDATE clients SET full_name = ?, phone = ?, address = ?, passport = ? WHERE id = ?",
                          (full_name, phone, address, passport, client_id))
        self.conn.commit()
        self.close()
    
    def delete_client(self, client_id):
        """Удаление клиента"""
        self.connect()
        # Проверка наличия активных аренд
        self.cursor.execute("SELECT COUNT(*) FROM rentals WHERE client_id = ? AND status = 'active'", (client_id,))
        active_rentals = self.cursor.fetchone()[0]
        if active_rentals > 0:
            self.close()
            return False, "Невозможно удалить клиента с активными арендами"
        
        self.cursor.execute("DELETE FROM clients WHERE id = ?", (client_id,))
        self.conn.commit()
        self.close()
        return True, "Клиент успешно удален"
    
    # Методы для работы с дисками
    def get_all_discs(self):
        """Получение всех дисков"""
        self.connect()
        self.cursor.execute("""SELECT d.*, g.name as genre_name 
                           FROM discs d 
                           LEFT JOIN genres g ON d.genre_id = g.id 
                           ORDER BY d.title""")
        discs = self.cursor.fetchall()
        self.close()
        return discs
    
    def search_discs(self, search_term, genre_id=None):
        """Поиск дисков по названию, режиссеру или актерам"""
        self.connect()
        search_term = f"%{search_term}%"
        if genre_id:
            self.cursor.execute("""SELECT d.*, g.name as genre_name 
                               FROM discs d 
                               LEFT JOIN genres g ON d.genre_id = g.id 
                               WHERE (d.title LIKE ? OR d.director LIKE ? OR d.actors LIKE ?) AND d.genre_id = ?
                               ORDER BY d.title""", 
                              (search_term, search_term, search_term, genre_id))
        else:
            self.cursor.execute("""SELECT d.*, g.name as genre_name 
                               FROM discs d 
                               LEFT JOIN genres g ON d.genre_id = g.id 
                               WHERE d.title LIKE ? OR d.director LIKE ? OR d.actors LIKE ?
                               ORDER BY d.title""", 
                              (search_term, search_term, search_term))
        discs = self.cursor.fetchall()
        self.close()
        return discs
    
    def get_available_discs(self):
        """Получение доступных для аренды дисков"""
        self.connect()
        self.cursor.execute("""SELECT d.*, g.name as genre_name 
                           FROM discs d 
                           LEFT JOIN genres g ON d.genre_id = g.id 
                           WHERE d.quantity > 0 
                           ORDER BY d.title""")
        discs = self.cursor.fetchall()
        self.close()
        return discs
    
    def get_all_genres(self):
        """Получение всех жанров"""
        self.connect()
        self.cursor.execute("SELECT * FROM genres ORDER BY name")
        genres = self.cursor.fetchall()
        self.close()
        return genres
    
    def add_disc(self, title, genre_id, release_year, director, actors, description, quantity, price_per_day):
        """Добавление нового диска"""
        self.connect()
        self.cursor.execute("""INSERT INTO discs 
                           (title, genre_id, release_year, director, actors, description, quantity, price_per_day) 
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                          (title, genre_id, release_year, director, actors, description, quantity, price_per_day))
        disc_id = self.cursor.lastrowid
        self.conn.commit()
        self.close()
        return disc_id
    
    def update_disc(self, disc_id, title, genre_id, release_year, director, actors, description, quantity, price_per_day):
        """Обновление данных диска"""
        self.connect()
        self.cursor.execute("""UPDATE discs 
                           SET title = ?, genre_id = ?, release_year = ?, director = ?, 
                           actors = ?, description = ?, quantity = ?, price_per_day = ? 
                           WHERE id = ?""",
                          (title, genre_id, release_year, director, actors, description, quantity, price_per_day, disc_id))
        self.conn.commit()
        self.close()
    
    def delete_disc(self, disc_id):
        """Удаление диска"""
        self.connect()
        # Проверка наличия активных аренд
        self.cursor.execute("SELECT COUNT(*) FROM rentals WHERE disc_id = ? AND status = 'active'", (disc_id,))
        active_rentals = self.cursor.fetchone()[0]
        if active_rentals > 0:
            self.close()
            return False, "Невозможно удалить диск с активными арендами"
        
        self.cursor.execute("DELETE FROM discs WHERE id = ?", (disc_id,))
        self.conn.commit()
        self.close()
        return True, "Диск успешно удален"
    
    # Методы для работы с арендой
    def create_rental(self, client_id, disc_id, rental_days, expected_return_date, price, user_id):
        """Создание новой аренды"""
        self.connect()
        # Проверка доступности диска
        self.cursor.execute("SELECT quantity FROM discs WHERE id = ?", (disc_id,))
        disc = self.cursor.fetchone()
        if not disc or disc['quantity'] <= 0:
            self.close()
            return False, "Диск недоступен для аренды"
        
        # Создание записи аренды
        self.cursor.execute("""INSERT INTO rentals 
                           (client_id, disc_id, rental_days, expected_return_date, price, user_id) 
                           VALUES (?, ?, ?, ?, ?, ?)""",
                          (client_id, disc_id, rental_days, expected_return_date, price, user_id))
        rental_id = self.cursor.lastrowid
        
        # Уменьшение количества доступных дисков
        self.cursor.execute("UPDATE discs SET quantity = quantity - 1 WHERE id = ?", (disc_id,))
        
        self.conn.commit()
        self.close()
        return True, rental_id
    
    def get_active_rentals(self):
        """Получение активных аренд"""
        self.connect()
        self.cursor.execute("""SELECT r.*, c.full_name as client_name, d.title as disc_title 
                           FROM rentals r 
                           JOIN clients c ON r.client_id = c.id 
                           JOIN discs d ON r.disc_id = d.id 
                           WHERE r.status = 'active' 
                           ORDER BY r.expected_return_date""")
        rentals = self.cursor.fetchall()
        self.close()
        return rentals
    
    def get_client_rentals(self, client_id):
        """Получение аренд клиента"""
        self.connect()
        self.cursor.execute("""SELECT r.*, d.title as disc_title 
                           FROM rentals r 
                           JOIN discs d ON r.disc_id = d.id 
                           WHERE r.client_id = ? 
                           ORDER BY r.rental_date DESC""", (client_id,))
        rentals = self.cursor.fetchall()
        self.close()
        return rentals
    
    def return_disc(self, rental_id, condition, fine=0):
        """Регистрация возврата диска"""
        self.connect()
        # Получение информации об аренде
        self.cursor.execute("SELECT disc_id FROM rentals WHERE id = ?", (rental_id,))
        rental = self.cursor.fetchone()
        if not rental:
            self.close()
            return False, "Аренда не найдена"
        
        # Обновление статуса аренды
        return_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute("""UPDATE rentals 
                           SET status = 'returned', return_date = ?, condition_on_return = ?, fine = ? 
                           WHERE id = ?""",
                          (return_date, condition, fine, rental_id))
        
        # Увеличение количества доступных дисков
        self.cursor.execute("UPDATE discs SET quantity = quantity + 1 WHERE id = ?", (rental['disc_id'],))
        
        self.conn.commit()
        self.close()
        return True, "Диск успешно возвращен"
    
    # Методы для отчетов
    def get_popular_discs(self, limit=10):
        """Получение самых популярных дисков"""
        self.connect()
        self.cursor.execute("""SELECT d.id, d.title, g.name as genre_name, COUNT(r.id) as rental_count 
                           FROM discs d 
                           LEFT JOIN genres g ON d.genre_id = g.id 
                           LEFT JOIN rentals r ON d.id = r.disc_id 
                           GROUP BY d.id 
                           ORDER BY rental_count DESC 
                           LIMIT ?""", (limit,))
        discs = self.cursor.fetchall()
        self.close()
        return discs
    
    def get_financial_report(self, start_date, end_date):
        """Получение финансового отчета за период"""
        self.connect()
        self.cursor.execute("""SELECT 
                               SUM(price) as total_income, 
                               SUM(fine) as total_fines, 
                               COUNT(*) as total_rentals 
                           FROM rentals 
                           WHERE rental_date BETWEEN ? AND ?""", (start_date, end_date))
        report = self.cursor.fetchone()
        self.close()
        return report
    
    # Методы для тарифов
    def get_all_tariffs(self):
        """Получение всех тарифов"""
        self.connect()
        self.cursor.execute("SELECT * FROM tariffs")
        tariffs = self.cursor.fetchall()
        self.close()
        return tariffs
    
    def update_tariff(self, tariff_id, name, daily_rate, late_fee_per_day, damage_fee):
        """Обновление тарифа"""
        self.connect()
        self.cursor.execute("""UPDATE tariffs 
                           SET name = ?, daily_rate = ?, late_fee_per_day = ?, damage_fee = ? 
                           WHERE id = ?""",
                          (name, daily_rate, late_fee_per_day, damage_fee, tariff_id))
        self.conn.commit()
        self.close()