import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime, timedelta
from database import DatabaseManager
from rental_dialogs import RentalDialog, RentalViewDialog, RentalReturnDialog

class RentalManager:
    """Класс для управления арендой DVD-дисков"""
    def __init__(self, db):
        self.db = db
    
    def get_all_rentals(self):
        """Получение всех аренд"""
        self.db.connect()
        self.db.cursor.execute("""
            SELECT r.*, c.full_name as client_name, d.title as disc_title 
            FROM rentals r 
            JOIN clients c ON r.client_id = c.id 
            JOIN discs d ON r.disc_id = d.id 
            ORDER BY r.rental_date DESC
        """)
        rentals = self.db.fetchall()
        self.db.close()
        return rentals
    
    def get_active_rentals(self):
        """Получение активных аренд"""
        self.db.connect()
        self.db.cursor.execute("""
            SELECT r.*, c.full_name as client_name, d.title as disc_title 
            FROM rentals r 
            JOIN clients c ON r.client_id = c.id 
            JOIN discs d ON r.disc_id = d.id 
            WHERE r.status = 'active' 
            ORDER BY r.rental_date DESC
        """)
        rentals = self.db.fetchall()
        self.db.close()
        return rentals
    
    def get_rental_by_id(self, rental_id):
        """Получение аренды по ID"""
        self.db.connect()
        self.db.cursor.execute("""
            SELECT r.*, c.full_name as client_name, d.title as disc_title,
                   d.price_per_day as price_per_day
            FROM rentals r 
            JOIN clients c ON r.client_id = c.id 
            JOIN discs d ON r.disc_id = d.id 
            WHERE r.id = ?
        """, (rental_id,))
        rental = self.db.fetchone()
        self.db.close()
        return rental
    
    def search_rentals(self, search_term):
        """Поиск аренд по имени клиента или названию диска"""
        self.db.connect()
        search_term = f"%{search_term}%"
        self.db.cursor.execute("""
            SELECT r.*, c.full_name as client_name, d.title as disc_title 
            FROM rentals r 
            JOIN clients c ON r.client_id = c.id 
            JOIN discs d ON r.disc_id = d.id 
            WHERE c.full_name LIKE ? OR d.title LIKE ? 
            ORDER BY r.rental_date DESC
        """, (search_term, search_term))
        rentals = self.db.fetchall()
        self.db.close()
        return rentals
    
    def add_rental(self, client_id, disc_id, rental_days, notes=None):
        """Добавление новой аренды"""
        self.db.connect()
        try:
            # Проверка доступности диска
            self.db.cursor.execute("""
                SELECT d.quantity, 
                       (SELECT COUNT(*) FROM rentals WHERE disc_id = ? AND status = 'active') as rented,
                       d.price_per_day
                FROM discs d WHERE d.id = ?
            """, (disc_id, disc_id))
            disc_info = self.db.fetchone()
            
            if not disc_info:
                self.db.close()
                return False, "Диск не найден", None
            
            if disc_info['quantity'] <= disc_info['rented']:
                self.db.close()
                return False, "Нет доступных копий этого диска", None
            
            # Расчет даты возврата и стоимости
            rental_date = datetime.now()
            return_date = rental_date + timedelta(days=rental_days)
            total_cost = disc_info['price_per_day'] * rental_days
            
            # Добавление записи об аренде
            self.db.cursor.execute("""
                INSERT INTO rentals 
                (client_id, disc_id, rental_date, return_date, expected_return_date, rental_days, price, status, total_cost, notes) 
                VALUES (?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
            """, (client_id, disc_id, rental_date, return_date, return_date, rental_days, disc_info['price_per_day'], total_cost, notes))
            
            self.db.commit()
            rental_id = self.db.cursor.lastrowid
            self.db.close()
            return True, "Аренда успешно оформлена", rental_id
        except sqlite3.Error as e:
            self.db.close()
            return False, f"Ошибка при оформлении аренды: {e}", None
    
    def return_rental(self, rental_id, actual_return_date=None, additional_cost=0, notes=None):
        """Возврат диска из аренды"""
        self.db.connect()
        try:
            # Получение информации об аренде
            self.db.cursor.execute("SELECT * FROM rentals WHERE id = ?", (rental_id,))
            rental = self.db.fetchone()
            
            if not rental:
                self.db.close()
                return False, "Аренда не найдена"
            
            if rental['status'] != 'active':
                self.db.close()
                return False, "Эта аренда уже завершена"
            
            # Установка даты фактического возврата
            if not actual_return_date:
                actual_return_date = datetime.now()
            
            # Обновление записи об аренде
            updated_notes = rental['notes'] if rental['notes'] else ""
            if notes:
                updated_notes += "\n" + notes if updated_notes else notes
            
            final_cost = rental['total_cost'] + additional_cost
            
            self.db.cursor.execute("""
                UPDATE rentals 
                SET status = 'returned', 
                    actual_return_date = ?, 
                    total_cost = ?,
                    notes = ? 
                WHERE id = ?
            """, (actual_return_date, final_cost, updated_notes, rental_id))
            
            self.db.commit()
            self.db.close()
            return True, "Диск успешно возвращен"
        except sqlite3.Error as e:
            self.db.close()
            return False, f"Ошибка при возврате диска: {e}"
    
    def calculate_late_fee(self, rental_id):
        """Расчет штрафа за просрочку возврата"""
        self.db.connect()
        try:
            # Получение информации об аренде и стоимости диска
            self.db.cursor.execute("""
                SELECT r.*, d.price_per_day 
                FROM rentals r 
                JOIN discs d ON r.disc_id = d.id 
                WHERE r.id = ?
            """, (rental_id,))
            rental = self.db.fetchone()
            
            if not rental:
                self.db.close()
                return 0, "Аренда не найдена"
            
            if rental['status'] != 'active':
                self.db.close()
                return 0, "Эта аренда уже завершена"
            
            # Расчет количества дней просрочки
            return_date = datetime.strptime(rental['return_date'], '%Y-%m-%d %H:%M:%S.%f')
            current_date = datetime.now()
            
            if current_date <= return_date:
                self.db.close()
                return 0, "Нет просрочки"
            
            days_late = (current_date - return_date).days
            if days_late < 1:
                days_late = 1  # Минимум 1 день штрафа
            
            # Расчет штрафа (двойная стоимость за каждый день просрочки)
            late_fee = days_late * rental['price_per_day'] * 2
            
            self.db.close()
            return late_fee, f"Штраф за {days_late} дней просрочки"
        except Exception as e:
            self.db.close()
            return 0, f"Ошибка при расчете штрафа: {e}"


class RentalFrame(ttk.Frame):
    """Фрейм для управления арендой дисков"""
    def __init__(self, parent, user):
        super().__init__(parent)
        self.parent = parent
        self.user = user
        self.db = DatabaseManager()
        self.rental_manager = RentalManager(self.db)
        
        self.create_widgets()
        self.load_rentals()
    
    def create_widgets(self):
        """Создание элементов интерфейса"""
        # Верхняя панель с поиском и кнопками
        top_frame = ttk.Frame(self)
        top_frame.pack(fill="x", padx=10, pady=10)
        
        # Поле поиска
        ttk.Label(top_frame, text="Поиск:").pack(side="left", padx=(0, 5))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(top_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side="left", padx=(0, 10))
        
        # Кнопка поиска
        ttk.Button(top_frame, text="Найти", command=self.search_rentals).pack(side="left", padx=5)
        
        # Кнопка сброса поиска
        ttk.Button(top_frame, text="Сбросить", command=self.load_rentals).pack(side="left", padx=5)
        
        # Фильтр по статусу
        ttk.Label(top_frame, text="Статус:").pack(side="left", padx=(20, 5))
        self.status_var = tk.StringVar(value="all")
        status_combobox = ttk.Combobox(top_frame, textvariable=self.status_var, width=15)
        status_combobox['values'] = ['Все', 'Активные', 'Возвращенные']
        status_combobox.current(0)
        status_combobox.pack(side="left", padx=5)
        status_combobox.bind("<<ComboboxSelected>>", self.filter_by_status)
        
        # Кнопки управления (справа)
        ttk.Button(top_frame, text="Оформить аренду", command=self.add_rental).pack(side="right", padx=5)
        
        # Таблица аренд
        columns = ('id', 'client', 'disc', 'rental_date', 'return_date', 'status', 'cost')
        self.tree = ttk.Treeview(self, columns=columns, show='headings')
        
        # Определение заголовков
        self.tree.heading('id', text='ID')
        self.tree.heading('client', text='Клиент')
        self.tree.heading('disc', text='Диск')
        self.tree.heading('rental_date', text='Дата аренды')
        self.tree.heading('return_date', text='Дата возврата')
        self.tree.heading('status', text='Статус')
        self.tree.heading('cost', text='Стоимость')
        
        # Определение ширины столбцов
        self.tree.column('id', width=50, anchor='center')
        self.tree.column('client', width=150)
        self.tree.column('disc', width=150)
        self.tree.column('rental_date', width=120, anchor='center')
        self.tree.column('return_date', width=120, anchor='center')
        self.tree.column('status', width=100, anchor='center')
        self.tree.column('cost', width=100, anchor='center')
        
        # Добавление полосы прокрутки
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Размещение таблицы и полосы прокрутки
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        scrollbar.pack(side="right", fill="y", padx=(0, 10), pady=(0, 10))
        
        # Привязка двойного клика к просмотру/редактированию
        self.tree.bind("<Double-1>", self.view_rental)
        
        # Привязка контекстного меню
        self.create_context_menu()
    
    def create_context_menu(self):
        """Создание контекстного меню для таблицы"""
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Просмотр", command=self.view_selected_rental)
        self.context_menu.add_command(label="Возврат диска", command=self.return_selected_rental)
        
        self.tree.bind("<Button-3>", self.show_context_menu)
    
    def show_context_menu(self, event):
        """Отображение контекстного меню"""
        # Выбор элемента под курсором
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
    
    def load_rentals(self):
        """Загрузка списка аренд"""
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Получение и отображение аренд
        rentals = self.rental_manager.get_all_rentals()
        self._display_rentals(rentals)
    
    def _display_rentals(self, rentals):
        """Отображение списка аренд в таблице"""
        for rental in rentals:
            # Форматирование дат - обрезаем миллисекунды, если они есть
            rental_date_str = rental['rental_date'].split('.')[0]  # Отбрасываем миллисекунды
            return_date_str = rental['return_date'].split('.')[0]  # Отбрасываем миллисекунды
            
            rental_date = datetime.strptime(rental_date_str, '%Y-%m-%d %H:%M:%S').strftime('%d.%m.%Y')
            return_date = datetime.strptime(return_date_str, '%Y-%m-%d %H:%M:%S').strftime('%d.%m.%Y')
            
            # Форматирование статуса
            status = "Активна" if rental['status'] == 'active' else "Возвращена"
            
            # Добавление строки в таблицу
            self.tree.insert('', 'end', values=(
                rental['id'],
                rental['client_name'],
                rental['disc_title'],
                rental_date,
                return_date,
                status,
                f"{rental['total_cost']:.2f} ₽"
            ))
            
            # Выделение просроченных аренд красным цветом
            if rental['status'] == 'active':
                return_date_str = rental['return_date'].split('.')[0]  # Отбрасываем миллисекунды
                return_date_obj = datetime.strptime(return_date_str, '%Y-%m-%d %H:%M:%S')
                if datetime.now() > return_date_obj:
                    self.tree.item(self.tree.get_children()[-1], tags=('overdue',))
        
        # Настройка тегов для выделения цветом
        self.tree.tag_configure('overdue', background='#ffcccc')
    
    def search_rentals(self):
        """Поиск аренд"""
        search_term = self.search_var.get().strip()
        if not search_term:
            self.load_rentals()
            return
        
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Поиск и отображение аренд
        rentals = self.rental_manager.search_rentals(search_term)
        self._display_rentals(rentals)
    
    def filter_by_status(self, event=None):
        """Фильтрация аренд по статусу"""
        status = self.status_var.get()
        
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Получение аренд в зависимости от выбранного статуса
        if status == "Активные":
            rentals = self.rental_manager.get_active_rentals()
        else:
            rentals = self.rental_manager.get_all_rentals()
            
            # Фильтрация по статусу, если выбраны возвращенные
            if status == "Возвращенные":
                rentals = [r for r in rentals if r['status'] == 'returned']
        
        self._display_rentals(rentals)
    
    def add_rental(self):
        """Открытие окна оформления аренды"""
        RentalDialog(self, self.user, self.rental_manager)
    
    def view_rental(self, event):
        """Обработка двойного клика по аренде"""
        self.view_selected_rental()
    
    def view_selected_rental(self):
        """Просмотр выбранной аренды"""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("Предупреждение", "Выберите аренду для просмотра")
            return
        
        item = selected_items[0]
        rental_id = self.tree.item(item, 'values')[0]
        
        # Получение данных об аренде
        rental = self.rental_manager.get_rental_by_id(rental_id)
        if rental:
            RentalViewDialog(self, rental, self.rental_manager)
    
    def return_selected_rental(self):
        """Возврат диска для выбранной аренды"""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("Предупреждение", "Выберите аренду для возврата диска")
            return
        
        item = selected_items[0]
        rental_id = self.tree.item(item, 'values')[0]
        
        # Получение данных об аренде
        rental = self.rental_manager.get_rental_by_id(rental_id)
        if not rental:
            messagebox.showerror("Ошибка", "Аренда не найдена")
            return
        
        if rental['status'] != 'active':
            messagebox.showinfo("Информация", "Этот диск уже возвращен")
            return
        
        # Открытие диалога возврата
        RentalReturnDialog(self, self.user, rental, self.rental_manager)