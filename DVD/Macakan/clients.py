import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DatabaseManager

class ClientManager:
    """Класс для управления клиентами DVD-проката"""
    def __init__(self, db):
        self.db = db
    
    def get_all_clients(self):
        """Получение всех клиентов"""
        self.db.connect()
        self.db.cursor.execute("SELECT * FROM clients ORDER BY full_name")
        clients = self.db.fetchall()
        self.db.close()
        return clients
    
    def get_client_by_id(self, client_id):
        """Получение клиента по ID"""
        self.db.connect()
        self.db.cursor.execute("SELECT * FROM clients WHERE id = ?", (client_id,))
        client = self.db.fetchone()
        self.db.close()
        return client
    
    def search_clients(self, search_term):
        """Поиск клиентов по имени, телефону или адресу"""
        self.db.connect()
        search_term = f"%{search_term}%"
        self.db.cursor.execute("""
            SELECT * FROM clients 
            WHERE full_name LIKE ? OR phone LIKE ? OR address LIKE ? 
            ORDER BY full_name
        """, (search_term, search_term, search_term))
        clients = self.db.fetchall()
        self.db.close()
        return clients
    
    def add_client(self, full_name, phone, address, passport):
        """Добавление нового клиента"""
        self.db.connect()
        try:
            self.db.cursor.execute("""
                INSERT INTO clients (full_name, phone, address, passport) 
                VALUES (?, ?, ?, ?)
            """, (full_name, phone, address, passport))
            self.db.commit()
            client_id = self.db.cursor.lastrowid
            self.db.close()
            return True, "Клиент успешно добавлен", client_id
        except sqlite3.Error as e:
            self.db.close()
            return False, f"Ошибка при добавлении клиента: {e}", None
    
    def update_client(self, client_id, full_name, phone, address, passport):
        """Обновление информации о клиенте"""
        self.db.connect()
        try:
            self.db.cursor.execute("""
                UPDATE clients 
                SET full_name = ?, phone = ?, address = ?, passport = ? 
                WHERE id = ?
            """, (full_name, phone, address, passport, client_id))
            self.db.commit()
            self.db.close()
            return True, "Информация о клиенте успешно обновлена"
        except sqlite3.Error as e:
            self.db.close()
            return False, f"Ошибка при обновлении информации о клиенте: {e}"
    
    def delete_client(self, client_id):
        """Удаление клиента"""
        self.db.connect()
        try:
            # Проверка, нет ли у клиента активных аренд
            self.db.cursor.execute("""
                SELECT COUNT(*) FROM rentals 
                WHERE client_id = ? AND status = 'active'
            """, (client_id,))
            count = self.db.cursor.fetchone()[0]
            if count > 0:
                self.db.close()
                return False, "Невозможно удалить клиента, так как у него есть активные аренды"
            
            self.db.cursor.execute("DELETE FROM clients WHERE id = ?", (client_id,))
            self.db.commit()
            self.db.close()
            return True, "Клиент успешно удален"
        except sqlite3.Error as e:
            self.db.close()
            return False, f"Ошибка при удалении клиента: {e}"
    
    def get_client_rentals(self, client_id):
        """Получение истории аренд клиента"""
        self.db.connect()
        self.db.cursor.execute("""
            SELECT r.*, d.title as disc_title 
            FROM rentals r 
            JOIN discs d ON r.disc_id = d.id 
            WHERE r.client_id = ? 
            ORDER BY r.rental_date DESC
        """, (client_id,))
        rentals = self.db.fetchall()
        self.db.close()
        return rentals


class ClientFrame(ttk.Frame):
    """Фрейм для управления клиентами"""
    def __init__(self, parent, user):
        super().__init__(parent)
        self.parent = parent
        self.user = user
        self.db = DatabaseManager()
        self.client_manager = ClientManager(self.db)
        
        self.create_widgets()
        self.load_clients()
    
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
        ttk.Button(top_frame, text="Найти", command=self.search_clients).pack(side="left", padx=5)
        
        # Кнопка сброса поиска
        ttk.Button(top_frame, text="Сбросить", command=self.load_clients).pack(side="left", padx=5)
        
        # Кнопки управления (справа)
        ttk.Button(top_frame, text="Добавить клиента", command=self.add_client).pack(side="right", padx=5)
        
        # Таблица клиентов
        columns = ('id', 'full_name', 'phone', 'address', 'passport', 'registration_date')
        self.tree = ttk.Treeview(self, columns=columns, show='headings')
        
        # Определение заголовков
        self.tree.heading('id', text='ID')
        self.tree.heading('full_name', text='ФИО')
        self.tree.heading('phone', text='Телефон')
        self.tree.heading('address', text='Адрес')
        self.tree.heading('passport', text='Паспорт')
        self.tree.heading('registration_date', text='Дата регистрации')
        
        # Определение ширины столбцов
        self.tree.column('id', width=50, anchor='center')
        self.tree.column('full_name', width=200)
        self.tree.column('phone', width=120)
        self.tree.column('address', width=200)
        self.tree.column('passport', width=120)
        self.tree.column('registration_date', width=150, anchor='center')
        
        # Добавление полосы прокрутки
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Размещение таблицы и полосы прокрутки
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        scrollbar.pack(side="right", fill="y", padx=(0, 10), pady=(0, 10))
        
        # Привязка двойного клика к просмотру/редактированию
        self.tree.bind("<Double-1>", self.edit_client)
        
        # Привязка контекстного меню
        self.create_context_menu()
    
    def create_context_menu(self):
        """Создание контекстного меню для таблицы"""
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Просмотр/Редактирование", command=self.edit_selected_client)
        self.context_menu.add_command(label="История аренд", command=self.view_client_rentals)
        self.context_menu.add_command(label="Удалить", command=self.delete_selected_client)
        
        self.tree.bind("<Button-3>", self.show_context_menu)
    
    def show_context_menu(self, event):
        """Отображение контекстного меню"""
        # Выбор элемента под курсором
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
    
    def load_clients(self):
        """Загрузка списка клиентов"""
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Получение и отображение клиентов
        clients = self.client_manager.get_all_clients()
        for client in clients:
            self.tree.insert('', 'end', values=(
                client['id'],
                client['full_name'],
                client['phone'] if client['phone'] else '',
                client['address'] if client['address'] else '',
                client['passport'] if client['passport'] else '',
                client['registration_date']
            ))
    
    def search_clients(self):
        """Поиск клиентов"""
        search_term = self.search_var.get().strip()
        if not search_term:
            self.load_clients()
            return
        
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Поиск и отображение клиентов
        clients = self.client_manager.search_clients(search_term)
        for client in clients:
            self.tree.insert('', 'end', values=(
                client['id'],
                client['full_name'],
                client['phone'] if client['phone'] else '',
                client['address'] if client['address'] else '',
                client['passport'] if client['passport'] else '',
                client['registration_date']
            ))
    
    def add_client(self):
        """Открытие окна добавления клиента"""
        ClientDialog(self, self.user, self.client_manager)
    
    def edit_client(self, event):
        """Обработка двойного клика по клиенту"""
        self.edit_selected_client()
    
    def edit_selected_client(self):
        """Редактирование выбранного клиента"""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("Предупреждение", "Выберите клиента для редактирования")
            return
        
        item = selected_items[0]
        client_id = self.tree.item(item, 'values')[0]
        
        # Получение данных о клиенте
        client = self.client_manager.get_client_by_id(client_id)
        if client:
            ClientDialog(self, self.user, self.client_manager, client)
    
    def view_client_rentals(self):
        """Просмотр истории аренд клиента"""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("Предупреждение", "Выберите клиента для просмотра истории аренд")
            return
        
        item = selected_items[0]
        client_id = self.tree.item(item, 'values')[0]
        client_name = self.tree.item(item, 'values')[1]
        
        # Получение истории аренд
        rentals = self.client_manager.get_client_rentals(client_id)
        
        # Создание окна с историей аренд
        ClientRentalsDialog(self, client_name, rentals)
    
    def delete_selected_client(self):
        """Удаление выбранного клиента"""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("Предупреждение", "Выберите клиента для удаления")
            return
        
        item = selected_items[0]
        client_id = self.tree.item(item, 'values')[0]
        client_name = self.tree.item(item, 'values')[1]
        
        # Подтверждение удаления
        if messagebox.askyesno("Подтверждение", f"Вы действительно хотите удалить клиента '{client_name}'?"):
            success, message = self.client_manager.delete_client(client_id)
            if success:
                messagebox.showinfo("Информация", message)
                self.load_clients()
                
                # Запись в лог
                self.db.add_log(self.user['id'], "delete_client", f"Удален клиент: {client_name}")
            else:
                messagebox.showerror("Ошибка", message)


class ClientDialog:
    """Диалоговое окно для добавления/редактирования клиента"""
    def __init__(self, parent, user, client_manager, client=None):
        self.parent = parent
        self.user = user
        self.client_manager = client_manager
        self.client = client
        
        # Создание окна
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Редактирование клиента" if client else "Добавление клиента")
        self.dialog.geometry("500x350")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Центрирование окна
        self.center_window()
        
        # Создание элементов интерфейса
        self.create_widgets()
        
        # Заполнение полей, если редактируем существующего клиента
        if client:
            self.fill_fields()
    
    def center_window(self):
        """Центрирование окна на экране"""
        self.dialog.update_idletasks()
        width = self.dialog.winfo_width()
        height = self.dialog.winfo_height()
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """Создание элементов интерфейса"""
        # Основной фрейм с отступами
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # ФИО
        ttk.Label(main_frame, text="ФИО:").grid(row=0, column=0, sticky="w", pady=(0, 10))
        self.full_name_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.full_name_var, width=40).grid(row=0, column=1, sticky="ew", pady=(0, 10))
        
        # Телефон
        ttk.Label(main_frame, text="Телефон:").grid(row=1, column=0, sticky="w", pady=(0, 10))
        self.phone_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.phone_var, width=20).grid(row=1, column=1, sticky="w", pady=(0, 10))
        
        # Адрес
        ttk.Label(main_frame, text="Адрес:").grid(row=2, column=0, sticky="w", pady=(0, 10))
        self.address_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.address_var, width=40).grid(row=2, column=1, sticky="ew", pady=(0, 10))
        
        # Паспорт
        ttk.Label(main_frame, text="Паспорт:").grid(row=3, column=0, sticky="w", pady=(0, 10))
        self.passport_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.passport_var, width=20).grid(row=3, column=1, sticky="w", pady=(0, 10))
        
        # Кнопки
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=(20, 0))
        
        ttk.Button(button_frame, text="Сохранить", command=self.save_client).pack(side="left", padx=5)
        ttk.Button(button_frame, text="Отмена", command=self.dialog.destroy).pack(side="left", padx=5)
    
    def fill_fields(self):
        """Заполнение полей данными клиента"""
        self.full_name_var.set(self.client['full_name'])
        self.phone_var.set(self.client['phone'] if self.client['phone'] else "")
        self.address_var.set(self.client['address'] if self.client['address'] else "")
        self.passport_var.set(self.client['passport'] if self.client['passport'] else "")
    
    def save_client(self):
        """Сохранение данных клиента"""
        # Проверка обязательных полей
        full_name = self.full_name_var.get().strip()
        if not full_name:
            messagebox.showerror("Ошибка", "ФИО клиента обязательно для заполнения")
            return
        
        # Получение значений полей
        phone = self.phone_var.get().strip()
        address = self.address_var.get().strip()
        passport = self.passport_var.get().strip()
        
        # Сохранение данных
        if self.client:  # Редактирование
            success, message = self.client_manager.update_client(
                self.client['id'], full_name, phone, address, passport
            )
            log_action = "update_client"
            log_details = f"Обновлен клиент: {full_name}"
        else:  # Добавление
            success, message, _ = self.client_manager.add_client(
                full_name, phone, address, passport
            )
            log_action = "add_client"
            log_details = f"Добавлен клиент: {full_name}"
        
        if success:
            # Запись в лог
            self.client_manager.db.add_log(self.user['id'], log_action, log_details)
            
            messagebox.showinfo("Информация", message)
            self.dialog.destroy()
            
            # Обновление списка клиентов
            self.parent.load_clients()
        else:
            messagebox.showerror("Ошибка", message)


class ClientRentalsDialog:
    """Диалоговое окно для просмотра истории аренд клиента"""
    def __init__(self, parent, client_name, rentals):
        self.parent = parent
        self.rentals = rentals
        
        # Создание окна
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"История аренд клиента: {client_name}")
        self.dialog.geometry("800x400")
        self.dialog.resizable(True, True)
        self.dialog.transient(parent)
        
        # Центрирование окна
        self.center_window()
        
        # Создание элементов интерфейса
        self.create_widgets()
    
    def center_window(self):
        """Центрирование окна на экране"""
        self.dialog.update_idletasks()
        width = self.dialog.winfo_width()
        height = self.dialog.winfo_height()
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """Создание элементов интерфейса"""
        # Таблица аренд
        columns = ('id', 'disc_title', 'rental_date', 'expected_return_date', 'return_date', 'price', 'status')
        self.tree = ttk.Treeview(self.dialog, columns=columns, show='headings')
        
        # Определение заголовков
        self.tree.heading('id', text='ID')
        self.tree.heading('disc_title', text='Название диска')
        self.tree.heading('rental_date', text='Дата аренды')
        self.tree.heading('expected_return_date', text='Ожидаемая дата возврата')
        self.tree.heading('return_date', text='Дата возврата')
        self.tree.heading('price', text='Стоимость')
        self.tree.heading('status', text='Статус')
        
        # Определение ширины столбцов
        self.tree.column('id', width=50, anchor='center')
        self.tree.column('disc_title', width=200)
        self.tree.column('rental_date', width=120, anchor='center')
        self.tree.column('expected_return_date', width=120, anchor='center')
        self.tree.column('return_date', width=120, anchor='center')
        self.tree.column('price', width=80, anchor='center')
        self.tree.column('status', width=80, anchor='center')
        
        # Добавление полосы прокрутки
        scrollbar = ttk.Scrollbar(self.dialog, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Размещение таблицы и полосы прокрутки
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)
        scrollbar.pack(side="right", fill="y", padx=(0, 10), pady=10)
        
        # Заполнение таблицы данными
        self.load_rentals()
        
        # Кнопка закрытия
        ttk.Button(self.dialog, text="Закрыть", command=self.dialog.destroy).pack(pady=(0, 10))
    
    def load_rentals(self):
        """Загрузка истории аренд"""
        for rental in self.rentals:
            status_text = "Активна" if rental['status'] == 'active' else "Завершена"
            return_date = rental['return_date'] if rental['return_date'] else "-"
            
            self.tree.insert('', 'end', values=(
                rental['id'],
                rental['disc_title'],
                rental['rental_date'],
                rental['expected_return_date'],
                return_date,
                f"{rental['price']:.2f} ₽",
                status_text
            ))