import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from datetime import datetime, timedelta
import os
from database import DatabaseManager

class ReportManager:
    """Класс для управления отчетами DVD-проката"""
    def __init__(self, db):
        self.db = db
    
    def get_rental_report(self, start_date=None, end_date=None, status=None):
        """Получение отчета по арендам за период"""
        self.db.connect()
        
        query = """
            SELECT r.*, c.full_name as client_name, d.title as disc_title,
                   d.price_per_day
            FROM rentals r
            JOIN clients c ON r.client_id = c.id
            JOIN discs d ON r.disc_id = d.id
            WHERE 1=1
        """
        params = []
        
        if start_date:
            query += " AND r.rental_date >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND r.rental_date <= ?"
            params.append(end_date)
        
        if status:
            query += " AND r.status = ?"
            params.append(status)
        
        query += " ORDER BY r.rental_date DESC"
        
        self.db.cursor.execute(query, params)
        rentals = self.db.fetchall()
        self.db.close()
        return rentals
    
    def get_revenue_report(self, start_date=None, end_date=None):
        """Получение отчета по доходам за период"""
        self.db.connect()
        
        query = """
            SELECT 
                strftime('%Y-%m', r.rental_date) as month,
                SUM(r.total_cost) as total_revenue,
                COUNT(*) as rental_count
            FROM rentals r
            WHERE r.status = 'returned'
        """
        params = []
        
        if start_date:
            query += " AND r.rental_date >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND r.rental_date <= ?"
            params.append(end_date)
        
        query += " GROUP BY month ORDER BY month"
        
        self.db.cursor.execute(query, params)
        revenue = self.db.fetchall()
        self.db.close()
        return revenue
    
    def get_popular_discs_report(self, start_date=None, end_date=None, limit=10):
        """Получение отчета по популярным дискам"""
        self.db.connect()
        
        query = """
            SELECT 
                d.id, d.title, g.name as genre_name,
                COUNT(*) as rental_count,
                SUM(r.total_cost) as total_revenue
            FROM rentals r
            JOIN discs d ON r.disc_id = d.id
            LEFT JOIN genres g ON d.genre_id = g.id
            WHERE 1=1
        """
        params = []
        
        if start_date:
            query += " AND r.rental_date >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND r.rental_date <= ?"
            params.append(end_date)
        
        query += """
            GROUP BY d.id
            ORDER BY rental_count DESC
            LIMIT ?
        """
        params.append(limit)
        
        self.db.cursor.execute(query, params)
        discs = self.db.fetchall()
        self.db.close()
        return discs
    
    def get_client_activity_report(self, start_date=None, end_date=None, limit=10):
        """Получение отчета по активности клиентов"""
        self.db.connect()
        
        query = """
            SELECT 
                c.id, c.full_name, c.phone,
                COUNT(*) as rental_count,
                SUM(r.total_cost) as total_spent
            FROM rentals r
            JOIN clients c ON r.client_id = c.id
            WHERE 1=1
        """
        params = []
        
        if start_date:
            query += " AND r.rental_date >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND r.rental_date <= ?"
            params.append(end_date)
        
        query += """
            GROUP BY c.id
            ORDER BY rental_count DESC
            LIMIT ?
        """
        params.append(limit)
        
        self.db.cursor.execute(query, params)
        clients = self.db.fetchall()
        self.db.close()
        return clients



class ReportFrame(ttk.Frame):
    """Фрейм для отображения и генерации отчетов"""
    def __init__(self, parent, user):
        super().__init__(parent)
        self.parent = parent
        self.user = user
        self.db = DatabaseManager()
        self.report_manager = ReportManager(self.db)
        
        # Текущий отчет
        self.current_report_data = None
        self.current_report_type = None
        
        self.create_widgets()
    
    def create_widgets(self):
        """Создание элементов интерфейса"""
        # Верхняя панель с выбором отчета и периода
        top_frame = ttk.Frame(self)
        top_frame.pack(fill="x", padx=10, pady=10)
        
        # Выбор типа отчета
        ttk.Label(top_frame, text="Тип отчета:").pack(side="left", padx=(0, 5))
        self.report_type_var = tk.StringVar(value="Аренды")
        report_type_combobox = ttk.Combobox(top_frame, textvariable=self.report_type_var, width=20)
        report_type_combobox['values'] = ['Аренды', 'Доходы', 'Популярные диски', 'Активность клиентов']
        report_type_combobox.pack(side="left", padx=5)
        report_type_combobox.bind("<<ComboboxSelected>>", self.on_report_type_changed)
        
        # Выбор периода
        ttk.Label(top_frame, text="Период:").pack(side="left", padx=(20, 5))
        self.period_var = tk.StringVar(value="За все время")
        period_combobox = ttk.Combobox(top_frame, textvariable=self.period_var, width=15)
        period_combobox['values'] = ['За все время', 'Сегодня', 'Неделя', 'Месяц', 'Год', 'Произвольный']
        period_combobox.pack(side="left", padx=5)
        period_combobox.bind("<<ComboboxSelected>>", self.on_period_changed)
        
        # Произвольный период (скрыт по умолчанию)
        self.custom_period_frame = ttk.Frame(top_frame)
        
        ttk.Label(self.custom_period_frame, text="С:").pack(side="left", padx=(10, 5))
        self.start_date_entry = ttk.Entry(self.custom_period_frame, width=12)
        self.start_date_entry.pack(side="left", padx=(0, 10))
        self.start_date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        
        ttk.Label(self.custom_period_frame, text="По:").pack(side="left", padx=(0, 5))
        self.end_date_entry = ttk.Entry(self.custom_period_frame, width=12)
        self.end_date_entry.pack(side="left")
        self.end_date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        
        # Кнопки управления (справа)
        ttk.Button(top_frame, text="Сформировать отчет", command=self.generate_report).pack(side="right", padx=5)
        
        # Фрейм для отображения отчета
        report_frame = ttk.Frame(self)
        report_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Таблица для отчета
        self.create_report_table(report_frame)
    
    def create_report_table(self, parent):
        """Создание таблицы для отображения отчета"""
        # Создание таблицы с прокруткой
        table_frame = ttk.Frame(parent)
        table_frame.pack(fill="both", expand=True)
        
        # Таблица будет создаваться динамически в зависимости от типа отчета
        self.tree_frame = table_frame
        
        # Создание таблицы для отчета по арендам (по умолчанию)
        self.create_rental_report_table()
    
    def create_rental_report_table(self):
        """Создание таблицы для отчета по арендам"""
        # Очистка фрейма
        for widget in self.tree_frame.winfo_children():
            widget.destroy()
        
        # Создание таблицы
        columns = ('id', 'client', 'disc', 'rental_date', 'return_date', 'status', 'cost')
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show='headings')
        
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
        scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Размещение таблицы и полосы прокрутки
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def create_revenue_report_table(self):
        """Создание таблицы для отчета по доходам"""
        # Очистка фрейма
        for widget in self.tree_frame.winfo_children():
            widget.destroy()
        
        # Создание таблицы
        columns = ('month', 'revenue', 'count')
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show='headings')
        
        # Определение заголовков
        self.tree.heading('month', text='Месяц')
        self.tree.heading('revenue', text='Доход')
        self.tree.heading('count', text='Количество аренд')
        
        # Определение ширины столбцов
        self.tree.column('month', width=150, anchor='center')
        self.tree.column('revenue', width=150, anchor='center')
        self.tree.column('count', width=150, anchor='center')
        
        # Добавление полосы прокрутки
        scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Размещение таблицы и полосы прокрутки
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def create_popular_discs_report_table(self):
        """Создание таблицы для отчета по популярным дискам"""
        # Очистка фрейма
        for widget in self.tree_frame.winfo_children():
            widget.destroy()
        
        # Создание таблицы
        columns = ('id', 'title', 'genre', 'count', 'revenue')
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show='headings')
        
        # Определение заголовков
        self.tree.heading('id', text='ID')
        self.tree.heading('title', text='Название')
        self.tree.heading('genre', text='Жанр')
        self.tree.heading('count', text='Количество аренд')
        self.tree.heading('revenue', text='Доход')
        
        # Определение ширины столбцов
        self.tree.column('id', width=50, anchor='center')
        self.tree.column('title', width=200)
        self.tree.column('genre', width=150)
        self.tree.column('count', width=150, anchor='center')
        self.tree.column('revenue', width=150, anchor='center')
        
        # Добавление полосы прокрутки
        scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Размещение таблицы и полосы прокрутки
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def create_client_activity_report_table(self):
        """Создание таблицы для отчета по активности клиентов"""
        # Очистка фрейма
        for widget in self.tree_frame.winfo_children():
            widget.destroy()
        
        # Создание таблицы
        columns = ('id', 'name', 'phone', 'count', 'spent')
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show='headings')
        
        # Определение заголовков
        self.tree.heading('id', text='ID')
        self.tree.heading('name', text='ФИО')
        self.tree.heading('phone', text='Телефон')
        self.tree.heading('count', text='Количество аренд')
        self.tree.heading('spent', text='Потрачено')
        
        # Определение ширины столбцов
        self.tree.column('id', width=50, anchor='center')
        self.tree.column('name', width=200)
        self.tree.column('phone', width=150)
        self.tree.column('count', width=150, anchor='center')
        self.tree.column('spent', width=150, anchor='center')
        
        # Добавление полосы прокрутки
        scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Размещение таблицы и полосы прокрутки
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def on_report_type_changed(self, event=None):
        """Обработка изменения типа отчета"""
        report_type = self.report_type_var.get()
        
        # Создание соответствующей таблицы
        if report_type == "Аренды":
            self.create_rental_report_table()
        elif report_type == "Доходы":
            self.create_revenue_report_table()
        elif report_type == "Популярные диски":
            self.create_popular_discs_report_table()
        elif report_type == "Активность клиентов":
            self.create_client_activity_report_table()
    
    def on_period_changed(self, event=None):
        """Обработка изменения периода"""
        period = self.period_var.get()
        
        # Показать/скрыть поля для произвольного периода
        if period == "Произвольный":
            self.custom_period_frame.pack(side="left")
        else:
            self.custom_period_frame.pack_forget()
    
    def get_date_range(self):
        """Получение диапазона дат на основе выбранного периода"""
        period = self.period_var.get()
        today = datetime.now()
        
        if period == "За все время":
            return None, None
        elif period == "Сегодня":
            start_date = today.replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = today.replace(hour=23, minute=59, second=59, microsecond=999999)
        elif period == "Неделя":
            start_date = (today - timedelta(days=7)).replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = today.replace(hour=23, minute=59, second=59, microsecond=999999)
        elif period == "Месяц":
            start_date = (today - timedelta(days=30)).replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = today.replace(hour=23, minute=59, second=59, microsecond=999999)
        elif period == "Год":
            start_date = (today - timedelta(days=365)).replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = today.replace(hour=23, minute=59, second=59, microsecond=999999)
        elif period == "Произвольный":
            try:
                start_date_str = self.start_date_entry.get().split('.')[0] if '.' in self.start_date_entry.get() else self.start_date_entry.get()
                end_date_str = self.end_date_entry.get().split('.')[0] if '.' in self.end_date_entry.get() else self.end_date_entry.get()
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d").replace(hour=0, minute=0, second=0, microsecond=0)
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d").replace(hour=23, minute=59, second=59, microsecond=999999)
            except ValueError:
                messagebox.showerror("Ошибка", "Неверный формат даты. Используйте формат ГГГГ-ММ-ДД")
                return None, None
        
        return start_date, end_date
    
    def generate_report(self):
        """Формирование отчета"""
        report_type = self.report_type_var.get()
        start_date, end_date = self.get_date_range()
        
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Формирование отчета в зависимости от типа
        if report_type == "Аренды":
            self.generate_rental_report(start_date, end_date)
        elif report_type == "Доходы":
            self.generate_revenue_report(start_date, end_date)
        elif report_type == "Популярные диски":
            self.generate_popular_discs_report(start_date, end_date)
        elif report_type == "Активность клиентов":
            self.generate_client_activity_report(start_date, end_date)
    
    def generate_rental_report(self, start_date, end_date):
        """Формирование отчета по арендам"""
        rentals = self.report_manager.get_rental_report(start_date, end_date)
        self.current_report_data = rentals
        self.current_report_type = "Аренды"
        
        for rental in rentals:
            # Форматирование дат
            rental_date_str = rental['rental_date'].split('.')[0] if '.' in rental['rental_date'] else rental['rental_date']  # Отбрасываем миллисекунды
            return_date_str = rental['return_date'].split('.')[0] if '.' in rental['return_date'] else rental['return_date']  # Отбрасываем миллисекунды
            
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
                return_date_obj = datetime.strptime(return_date_str, '%Y-%m-%d %H:%M:%S')
                if datetime.now() > return_date_obj:
                    self.tree.item(self.tree.get_children()[-1], tags=('overdue',))
        
        # Настройка тегов для выделения цветом
        self.tree.tag_configure('overdue', background='#ffcccc')
    
    def generate_revenue_report(self, start_date, end_date):
        """Формирование отчета по доходам"""
        revenue_data = self.report_manager.get_revenue_report(start_date, end_date)
        self.current_report_data = revenue_data
        self.current_report_type = "Доходы"
        
        total_revenue = 0
        total_rentals = 0
        
        for data in revenue_data:
            # Форматирование месяца
            month_str = data['month'].split('.')[0] if '.' in data['month'] else data['month']  # Отбрасываем миллисекунды если есть
            month_year = datetime.strptime(month_str, '%Y-%m').strftime('%B %Y')
            
            # Добавление строки в таблицу
            self.tree.insert('', 'end', values=(
                month_year,
                f"{data['total_revenue']:.2f} ₽",
                data['rental_count']
            ))
            
            total_revenue += data['total_revenue']
            total_rentals += data['rental_count']
        
        # Добавление итоговой строки
        if revenue_data:
            self.tree.insert('', 'end', values=(
                "ИТОГО",
                f"{total_revenue:.2f} ₽",
                total_rentals
            ), tags=('total',))
            
            # Настройка тегов для выделения цветом
            self.tree.tag_configure('total', background='#e6f2ff', font=('Arial', 10, 'bold'))
    
    def generate_popular_discs_report(self, start_date, end_date):
        """Формирование отчета по популярным дискам"""
        discs_data = self.report_manager.get_popular_discs_report(start_date, end_date)
        self.current_report_data = discs_data
        self.current_report_type = "Популярные диски"
        
        for data in discs_data:
            # Добавление строки в таблицу
            self.tree.insert('', 'end', values=(
                data['id'],
                data['title'],
                data['genre_name'] if data['genre_name'] else "Без жанра",
                data['rental_count'],
                f"{data['total_revenue']:.2f} ₽"
            ))
    
    def generate_client_activity_report(self, start_date, end_date):
        """Формирование отчета по активности клиентов"""
        clients_data = self.report_manager.get_client_activity_report(start_date, end_date)
        self.current_report_data = clients_data
        self.current_report_type = "Активность клиентов"
        
        for data in clients_data:
            # Добавление строки в таблицу
            self.tree.insert('', 'end', values=(
                data['id'],
                data['full_name'],
                data['phone'],
                data['rental_count'],
                f"{data['total_spent']:.2f} ₽"
            ))
    
