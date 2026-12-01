import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime, timedelta
from database import DatabaseManager
from rental_manager import RentalManager

class RentalDialog:
    """Диалоговое окно для оформления аренды диска"""
    def __init__(self, parent, user, rental_manager):
        self.parent = parent
        self.user = user
        self.rental_manager = rental_manager
        self.db = DatabaseManager()
        
        # Создание окна
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Оформление аренды")
        self.dialog.geometry("600x500")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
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
        # Основной фрейм с отступами
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Выбор клиента
        ttk.Label(main_frame, text="Клиент:").grid(row=0, column=0, sticky="w", pady=(0, 10))
        self.client_var = tk.StringVar()
        self.client_combobox = ttk.Combobox(main_frame, textvariable=self.client_var, width=40)
        self.client_combobox.grid(row=0, column=1, sticky="ew", pady=(0, 10))
        
        # Заполнение списка клиентов
        self.load_clients()
        
        # Выбор диска
        ttk.Label(main_frame, text="Диск:").grid(row=1, column=0, sticky="w", pady=(0, 10))
        self.disc_var = tk.StringVar()
        self.disc_combobox = ttk.Combobox(main_frame, textvariable=self.disc_var, width=40)
        self.disc_combobox.grid(row=1, column=1, sticky="ew", pady=(0, 10))
        
        # Заполнение списка дисков
        self.load_discs()
        
        # Срок аренды
        ttk.Label(main_frame, text="Срок аренды (дней):").grid(row=2, column=0, sticky="w", pady=(0, 10))
        self.days_var = tk.StringVar(value="7")
        ttk.Entry(main_frame, textvariable=self.days_var, width=10).grid(row=2, column=1, sticky="w", pady=(0, 10))
        
        # Примечания
        ttk.Label(main_frame, text="Примечания:").grid(row=3, column=0, sticky="nw", pady=(0, 10))
        self.notes_text = tk.Text(main_frame, width=40, height=5)
        self.notes_text.grid(row=3, column=1, sticky="ew", pady=(0, 10))
        
        # Информация о стоимости
        ttk.Label(main_frame, text="Стоимость:").grid(row=4, column=0, sticky="w", pady=(0, 10))
        self.cost_label = ttk.Label(main_frame, text="0.00 ₽")
        self.cost_label.grid(row=4, column=1, sticky="w", pady=(0, 10))
        
        # Кнопка расчета стоимости
        ttk.Button(main_frame, text="Рассчитать стоимость", command=self.calculate_cost).grid(row=5, column=0, columnspan=2, pady=(0, 20))
        
        # Кнопки
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=6, column=0, columnspan=2, pady=(20, 0))
        
        ttk.Button(button_frame, text="Оформить", command=self.save_rental).pack(side="left", padx=5)
        ttk.Button(button_frame, text="Отмена", command=self.dialog.destroy).pack(side="left", padx=5)
        
        # Привязка событий
        self.disc_combobox.bind("<<ComboboxSelected>>", self.on_disc_selected)
    
    def load_clients(self):
        """Загрузка списка клиентов"""
        self.db.connect()
        self.db.cursor.execute("SELECT id, full_name FROM clients ORDER BY full_name")
        clients = self.db.fetchall()
        self.db.close()
        
        self.clients = {f"{client['full_name']} (ID: {client['id']})": client['id'] for client in clients}
        self.client_combobox['values'] = list(self.clients.keys())
    
    def load_discs(self):
        """Загрузка списка доступных дисков"""
        self.db.connect()
        self.db.cursor.execute("""
            SELECT d.id, d.title, d.price_per_day, g.name as genre_name,
                   d.quantity - (SELECT COUNT(*) FROM rentals WHERE disc_id = d.id AND status = 'active') as available
            FROM discs d
            LEFT JOIN genres g ON d.genre_id = g.id
            WHERE d.quantity - (SELECT COUNT(*) FROM rentals WHERE disc_id = d.id AND status = 'active') > 0
            ORDER BY d.title
        """)
        discs = self.db.fetchall()
        self.db.close()
        
        self.discs = {}
        disc_values = []
        
        for disc in discs:
            disc_text = f"{disc['title']} ({disc['genre_name'] if disc['genre_name'] else 'Без жанра'}) - {disc['price_per_day']} ₽/день"
            self.discs[disc_text] = {'id': disc['id'], 'price': disc['price_per_day']}
            disc_values.append(disc_text)
        
        self.disc_combobox['values'] = disc_values
    
    def on_disc_selected(self, event=None):
        """Обработка выбора диска"""
        self.calculate_cost()
    
    def calculate_cost(self):
        """Расчет стоимости аренды"""
        disc_text = self.disc_var.get()
        days_text = self.days_var.get()
        
        if not disc_text or not days_text:
            return
        
        try:
            days = int(days_text)
            if days < 1:
                messagebox.showwarning("Предупреждение", "Срок аренды должен быть не менее 1 дня")
                return
        except ValueError:
            messagebox.showwarning("Предупреждение", "Срок аренды должен быть числом")
            return
        
        disc_info = self.discs.get(disc_text)
        if not disc_info:
            return
        
        cost = disc_info['price'] * days
        self.cost_label.config(text=f"{cost:.2f} ₽")
    
    def save_rental(self):
        """Сохранение данных аренды"""
        # Проверка выбора клиента и диска
        client_text = self.client_var.get()
        disc_text = self.disc_var.get()
        days_text = self.days_var.get()
        
        if not client_text or not disc_text or not days_text:
            messagebox.showwarning("Предупреждение", "Необходимо выбрать клиента, диск и указать срок аренды")
            return
        
        # Получение ID клиента и диска
        client_id = self.clients.get(client_text)
        disc_info = self.discs.get(disc_text)
        
        if not client_id or not disc_info:
            messagebox.showwarning("Предупреждение", "Выбраны некорректные данные")
            return
        
        # Получение срока аренды
        try:
            days = int(days_text)
            if days < 1:
                messagebox.showwarning("Предупреждение", "Срок аренды должен быть не менее 1 дня")
                return
        except ValueError:
            messagebox.showwarning("Предупреждение", "Срок аренды должен быть числом")
            return
        
        # Получение примечаний
        notes = self.notes_text.get(1.0, tk.END).strip()
        
        # Оформление аренды
        success, message, rental_id = self.rental_manager.add_rental(
            client_id, disc_info['id'], days, notes
        )
        
        if success:
            messagebox.showinfo("Информация", message)
            
            # Запись в лог
            self.db.add_log(self.user['id'], "add_rental", f"Оформлена аренда диска ID: {disc_info['id']} клиенту ID: {client_id}")
            
            # Обновление списка аренд в родительском окне
            self.parent.load_rentals()
            
            # Закрытие окна
            self.dialog.destroy()
        else:
            messagebox.showerror("Ошибка", message)


class RentalViewDialog:
    """Диалоговое окно для просмотра информации об аренде"""
    def __init__(self, parent, rental, rental_manager):
        self.parent = parent
        self.rental = rental
        self.rental_manager = rental_manager
        
        # Создание окна
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"Аренда #{rental['id']}")
        self.dialog.geometry("500x400")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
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
        # Основной фрейм с отступами
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Информация об аренде
        row = 0
        
        # ID аренды
        ttk.Label(main_frame, text="ID аренды:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        ttk.Label(main_frame, text=str(self.rental['id'])).grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Клиент
        ttk.Label(main_frame, text="Клиент:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        ttk.Label(main_frame, text=self.rental['client_name']).grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Диск
        ttk.Label(main_frame, text="Диск:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        ttk.Label(main_frame, text=self.rental['disc_title']).grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Дата аренды
        ttk.Label(main_frame, text="Дата аренды:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        rental_date = datetime.strptime(self.rental['rental_date'], '%Y-%m-%d %H:%M:%S.%f').strftime('%d.%m.%Y %H:%M')
        ttk.Label(main_frame, text=rental_date).grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Дата возврата
        ttk.Label(main_frame, text="Дата возврата:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        return_date = datetime.strptime(self.rental['return_date'], '%Y-%m-%d %H:%M:%S.%f').strftime('%d.%m.%Y %H:%M')
        ttk.Label(main_frame, text=return_date).grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Статус
        ttk.Label(main_frame, text="Статус:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        status = "Активна" if self.rental['status'] == 'active' else "Возвращена"
        ttk.Label(main_frame, text=status).grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Фактическая дата возврата (если есть)
        if self.rental['status'] == 'returned' and self.rental['actual_return_date']:
            ttk.Label(main_frame, text="Фактическая дата возврата:").grid(row=row, column=0, sticky="w", pady=(0, 10))
            actual_date = datetime.strptime(self.rental['actual_return_date'], '%Y-%m-%d %H:%M:%S.%f').strftime('%d.%m.%Y %H:%M')
            ttk.Label(main_frame, text=actual_date).grid(row=row, column=1, sticky="w", pady=(0, 10))
            row += 1
        
        # Стоимость
        ttk.Label(main_frame, text="Стоимость:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        ttk.Label(main_frame, text=f"{self.rental['total_cost']:.2f} ₽").grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Примечания
        if self.rental['notes']:
            ttk.Label(main_frame, text="Примечания:").grid(row=row, column=0, sticky="nw", pady=(0, 10))
            notes_text = tk.Text(main_frame, width=30, height=5, wrap=tk.WORD)
            notes_text.grid(row=row, column=1, sticky="ew", pady=(0, 10))
            notes_text.insert(tk.END, self.rental['notes'])
            notes_text.config(state=tk.DISABLED)  # Только для чтения
            row += 1
        
        # Кнопки
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=row, column=0, columnspan=2, pady=(20, 0))
        
        # Кнопка возврата диска (только для активных аренд)
        if self.rental['status'] == 'active':
            ttk.Button(button_frame, text="Возврат диска", 
                      command=lambda: self.open_return_dialog()).pack(side="left", padx=5)
        
        ttk.Button(button_frame, text="Закрыть", command=self.dialog.destroy).pack(side="left", padx=5)
    
    def open_return_dialog(self):
        """Открытие диалога возврата диска"""
        self.dialog.destroy()  # Закрываем текущее окно
        RentalReturnDialog(self.parent, self.parent.user, self.rental, self.rental_manager)


class RentalReturnDialog:
    """Диалоговое окно для возврата диска из аренды"""
    def __init__(self, parent, user, rental, rental_manager):
        self.parent = parent
        self.user = user
        self.rental = rental
        self.rental_manager = rental_manager
        
        # Создание окна
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"Возврат диска #{rental['id']}")
        self.dialog.geometry("500x400")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Центрирование окна
        self.center_window()
        
        # Расчет штрафа за просрочку
        self.late_fee, self.late_fee_message = self.rental_manager.calculate_late_fee(rental['id'])
        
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
        # Основной фрейм с отступами
        main_frame = ttk.Frame(self.dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Информация об аренде
        row = 0
        
        # Клиент
        ttk.Label(main_frame, text="Клиент:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        ttk.Label(main_frame, text=self.rental['client_name']).grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Диск
        ttk.Label(main_frame, text="Диск:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        ttk.Label(main_frame, text=self.rental['disc_title']).grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Дата аренды
        ttk.Label(main_frame, text="Дата аренды:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        rental_date = datetime.strptime(self.rental['rental_date'], '%Y-%m-%d %H:%M:%S.%f').strftime('%d.%m.%Y')
        ttk.Label(main_frame, text=rental_date).grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Дата возврата
        ttk.Label(main_frame, text="Дата возврата:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        return_date = datetime.strptime(self.rental['return_date'], '%Y-%m-%d %H:%M:%S.%f').strftime('%d.%m.%Y')
        ttk.Label(main_frame, text=return_date).grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Стоимость аренды
        ttk.Label(main_frame, text="Стоимость аренды:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        ttk.Label(main_frame, text=f"{self.rental['total_cost']:.2f} ₽").grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Штраф за просрочку
        if self.late_fee > 0:
            ttk.Label(main_frame, text="Штраф за просрочку:").grid(row=row, column=0, sticky="w", pady=(0, 10))
            ttk.Label(main_frame, text=f"{self.late_fee:.2f} ₽ ({self.late_fee_message})").grid(row=row, column=1, sticky="w", pady=(0, 10))
            row += 1
        
        # Дополнительная плата
        ttk.Label(main_frame, text="Дополнительная плата:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        self.additional_cost_var = tk.StringVar(value="0.00")
        ttk.Entry(main_frame, textvariable=self.additional_cost_var, width=10).grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Итоговая сумма
        ttk.Label(main_frame, text="Итоговая сумма:").grid(row=row, column=0, sticky="w", pady=(0, 10))
        self.total_cost_label = ttk.Label(main_frame, text=f"{self.rental['total_cost'] + self.late_fee:.2f} ₽")
        self.total_cost_label.grid(row=row, column=1, sticky="w", pady=(0, 10))
        row += 1
        
        # Примечания
        ttk.Label(main_frame, text="Примечания:").grid(row=row, column=0, sticky="nw", pady=(0, 10))
        self.notes_text = tk.Text(main_frame, width=30, height=5, wrap=tk.WORD)
        self.notes_text.grid(row=row, column=1, sticky="ew", pady=(0, 10))
        row += 1
        
        # Кнопка расчета итоговой суммы
        ttk.Button(main_frame, text="Пересчитать", command=self.recalculate_cost).grid(row=row, column=0, columnspan=2, pady=(0, 20))
        row += 1
        
        # Кнопки
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=row, column=0, columnspan=2, pady=(20, 0))
        
        ttk.Button(button_frame, text="Оформить возврат", command=self.process_return).pack(side="left", padx=5)
        ttk.Button(button_frame, text="Отмена", command=self.dialog.destroy).pack(side="left", padx=5)
        
        # Привязка событий
        self.additional_cost_var.trace("w", lambda name, index, mode: self.recalculate_cost())
    
    def recalculate_cost(self):
        """Пересчет итоговой суммы"""
        try:
            additional_cost = float(self.additional_cost_var.get())
        except ValueError:
            additional_cost = 0
        
        total_cost = self.rental['total_cost'] + self.late_fee + additional_cost
        self.total_cost_label.config(text=f"{total_cost:.2f} ₽")
    
    def process_return(self):
        """Обработка возврата диска"""
        try:
            additional_cost = float(self.additional_cost_var.get())
        except ValueError:
            messagebox.showwarning("Предупреждение", "Дополнительная плата должна быть числом")
            return
        
        # Получение примечаний
        notes = self.notes_text.get(1.0, tk.END).strip()
        
        # Добавление информации о штрафе
        if self.late_fee > 0:
            notes += f"\nШтраф за просрочку: {self.late_fee} ₽ ({self.late_fee_message})"
        
        # Добавление информации о дополнительной плате
        if additional_cost > 0:
            notes += f"\nДополнительная плата: {additional_cost} ₽"
        
        # Общая дополнительная плата
        total_additional = self.late_fee + additional_cost
        
        # Оформление возврата
        success, message = self.rental_manager.return_rental(
            self.rental['id'], None, total_additional, notes
        )
        
        if success:
            messagebox.showinfo("Информация", message)
            
            # Запись в лог
            db = DatabaseManager()
            db.add_log(self.user['id'], "return_rental", f"Возврат диска по аренде ID: {self.rental['id']}")
            
            # Обновление списка аренд в родительском окне
            self.parent.load_rentals()
            
            # Закрытие окна
            self.dialog.destroy()
        else:
            messagebox.showerror("Ошибка", message)