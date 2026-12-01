import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DatabaseManager

class DiscManager:
    """Класс для управления DVD-дисками"""
    def __init__(self, db):
        self.db = db
    
    def get_all_discs(self):
        """Получение всех дисков"""
        self.db.connect()
        self.db.cursor.execute("""
            SELECT d.*, g.name as genre_name 
            FROM discs d 
            LEFT JOIN genres g ON d.genre_id = g.id 
            ORDER BY d.title
        """)
        discs = self.db.fetchall()
        self.db.close()
        return discs
    
    def get_disc_by_id(self, disc_id):
        """Получение диска по ID"""
        self.db.connect()
        self.db.cursor.execute("""
            SELECT d.*, g.name as genre_name 
            FROM discs d 
            LEFT JOIN genres g ON d.genre_id = g.id 
            WHERE d.id = ?
        """, (disc_id,))
        disc = self.db.fetchone()
        self.db.close()
        return disc
    
    def search_discs(self, search_term):
        """Поиск дисков по названию, режиссеру или актерам"""
        self.db.connect()
        search_term = f"%{search_term}%"
        self.db.cursor.execute("""
            SELECT d.*, g.name as genre_name 
            FROM discs d 
            LEFT JOIN genres g ON d.genre_id = g.id 
            WHERE d.title LIKE ? OR d.director LIKE ? OR d.actors LIKE ?
            ORDER BY d.title
        """, (search_term, search_term, search_term))
        discs = self.db.fetchall()
        self.db.close()
        return discs
    
    def add_disc(self, title, genre_id, release_year, director, actors, description, quantity, price_per_day):
        """Добавление нового диска"""
        self.db.connect()
        try:
            self.db.cursor.execute("""
                INSERT INTO discs (title, genre_id, release_year, director, actors, description, quantity, price_per_day) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (title, genre_id, release_year, director, actors, description, quantity, price_per_day))
            self.db.commit()
            disc_id = self.db.cursor.lastrowid
            self.db.close()
            return True, "Диск успешно добавлен", disc_id
        except sqlite3.Error as e:
            self.db.close()
            return False, f"Ошибка при добавлении диска: {e}", None
    
    def update_disc(self, disc_id, title, genre_id, release_year, director, actors, description, quantity, price_per_day):
        """Обновление информации о диске"""
        self.db.connect()
        try:
            self.db.cursor.execute("""
                UPDATE discs 
                SET title = ?, genre_id = ?, release_year = ?, director = ?, 
                    actors = ?, description = ?, quantity = ?, price_per_day = ? 
                WHERE id = ?
            """, (title, genre_id, release_year, director, actors, description, quantity, price_per_day, disc_id))
            self.db.commit()
            self.db.close()
            return True, "Информация о диске успешно обновлена"
        except sqlite3.Error as e:
            self.db.close()
            return False, f"Ошибка при обновлении информации о диске: {e}"
    
    def delete_disc(self, disc_id):
        """Удаление диска"""
        self.db.connect()
        try:
            # Проверка, не находится ли диск в аренде
            self.db.cursor.execute("""
                SELECT COUNT(*) FROM rentals 
                WHERE disc_id = ? AND status = 'active'
            """, (disc_id,))
            count = self.db.cursor.fetchone()[0]
            if count > 0:
                self.db.close()
                return False, "Невозможно удалить диск, так как он находится в аренде"
            
            self.db.cursor.execute("DELETE FROM discs WHERE id = ?", (disc_id,))
            self.db.commit()
            self.db.close()
            return True, "Диск успешно удален"
        except sqlite3.Error as e:
            self.db.close()
            return False, f"Ошибка при удалении диска: {e}"
    
    def get_available_discs(self):
        """Получение доступных для аренды дисков"""
        self.db.connect()
        self.db.cursor.execute("""
            SELECT d.*, g.name as genre_name 
            FROM discs d 
            LEFT JOIN genres g ON d.genre_id = g.id 
            WHERE d.quantity > (
                SELECT COUNT(*) FROM rentals 
                WHERE disc_id = d.id AND status = 'active'
            )
            ORDER BY d.title
        """)
        discs = self.db.fetchall()
        self.db.close()
        return discs
    
    def get_all_genres(self):
        """Получение всех жанров"""
        self.db.connect()
        self.db.cursor.execute("SELECT * FROM genres ORDER BY name")
        genres = self.db.fetchall()
        self.db.close()
        return genres


class DiscFrame(ttk.Frame):
    """Фрейм для управления дисками"""
    def __init__(self, parent, user):
        super().__init__(parent)
        self.parent = parent
        self.user = user
        self.db = DatabaseManager()
        self.disc_manager = DiscManager(self.db)
        
        self.create_widgets()
        self.load_discs()
    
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
        ttk.Button(top_frame, text="Найти", command=self.search_discs).pack(side="left", padx=5)
        
        # Кнопка сброса поиска
        ttk.Button(top_frame, text="Сбросить", command=self.load_discs).pack(side="left", padx=5)
        
        # Кнопки управления (справа)
        ttk.Button(top_frame, text="Добавить диск", command=self.add_disc).pack(side="right", padx=5)
        
        # Таблица дисков
        columns = ('id', 'title', 'genre', 'year', 'director', 'quantity', 'price')
        self.tree = ttk.Treeview(self, columns=columns, show='headings')
        
        # Определение заголовков
        self.tree.heading('id', text='ID')
        self.tree.heading('title', text='Название')
        self.tree.heading('genre', text='Жанр')
        self.tree.heading('year', text='Год')
        self.tree.heading('director', text='Режиссер')
        self.tree.heading('quantity', text='Количество')
        self.tree.heading('price', text='Цена/день')
        
        # Определение ширины столбцов
        self.tree.column('id', width=50, anchor='center')
        self.tree.column('title', width=200)
        self.tree.column('genre', width=100)
        self.tree.column('year', width=70, anchor='center')
        self.tree.column('director', width=150)
        self.tree.column('quantity', width=100, anchor='center')
        self.tree.column('price', width=100, anchor='center')
        
        # Добавление полосы прокрутки
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Размещение таблицы и полосы прокрутки
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        scrollbar.pack(side="right", fill="y", padx=(0, 10), pady=(0, 10))
        
        # Привязка двойного клика к просмотру/редактированию
        self.tree.bind("<Double-1>", self.edit_disc)
        
        # Привязка контекстного меню
        self.create_context_menu()
    
    def create_context_menu(self):
        """Создание контекстного меню для таблицы"""
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Просмотр/Редактирование", command=self.edit_selected_disc)
        self.context_menu.add_command(label="Удалить", command=self.delete_selected_disc)
        
        self.tree.bind("<Button-3>", self.show_context_menu)
    
    def show_context_menu(self, event):
        """Отображение контекстного меню"""
        # Выбор элемента под курсором
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
    
    def load_discs(self):
        """Загрузка списка дисков"""
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Получение и отображение дисков
        discs = self.disc_manager.get_all_discs()
        for disc in discs:
            self.tree.insert('', 'end', values=(
                disc['id'],
                disc['title'],
                disc['genre_name'] if disc['genre_name'] else 'Не указан',
                disc['release_year'],
                disc['director'],
                disc['quantity'],
                f"{disc['price_per_day']:.2f} ₽"
            ))
    
    def search_discs(self):
        """Поиск дисков"""
        search_term = self.search_var.get().strip()
        if not search_term:
            self.load_discs()
            return
        
        # Очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Поиск и отображение дисков
        discs = self.disc_manager.search_discs(search_term)
        for disc in discs:
            self.tree.insert('', 'end', values=(
                disc['id'],
                disc['title'],
                disc['genre_name'] if disc['genre_name'] else 'Не указан',
                disc['release_year'],
                disc['director'],
                disc['quantity'],
                f"{disc['price_per_day']:.2f} ₽"
            ))
    
    def add_disc(self):
        """Открытие окна добавления диска"""
        DiscDialog(self, self.user, self.disc_manager)
    
    def edit_disc(self, event):
        """Обработка двойного клика по диску"""
        self.edit_selected_disc()
    
    def edit_selected_disc(self):
        """Редактирование выбранного диска"""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("Предупреждение", "Выберите диск для редактирования")
            return
        
        item = selected_items[0]
        disc_id = self.tree.item(item, 'values')[0]
        
        # Получение данных о диске
        disc = self.disc_manager.get_disc_by_id(disc_id)
        if disc:
            DiscDialog(self, self.user, self.disc_manager, disc)
    
    def delete_selected_disc(self):
        """Удаление выбранного диска"""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("Предупреждение", "Выберите диск для удаления")
            return
        
        item = selected_items[0]
        disc_id = self.tree.item(item, 'values')[0]
        disc_title = self.tree.item(item, 'values')[1]
        
        # Подтверждение удаления
        if messagebox.askyesno("Подтверждение", f"Вы действительно хотите удалить диск '{disc_title}'?"):
            success, message = self.disc_manager.delete_disc(disc_id)
            if success:
                messagebox.showinfo("Информация", message)
                self.load_discs()
                
                # Запись в лог
                self.db.add_log(self.user['id'], "delete_disc", f"Удален диск: {disc_title}")
            else:
                messagebox.showerror("Ошибка", message)


class DiscDialog:
    """Диалоговое окно для добавления/редактирования диска"""
    def __init__(self, parent, user, disc_manager, disc=None):
        self.parent = parent
        self.user = user
        self.disc_manager = disc_manager
        self.disc = disc
        
        # Создание окна
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Редактирование диска" if disc else "Добавление диска")
        self.dialog.geometry("600x500")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Центрирование окна
        self.center_window()
        
        # Создание элементов интерфейса
        self.create_widgets()
        
        # Заполнение полей, если редактируем существующий диск
        if disc:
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
        
        # Название
        ttk.Label(main_frame, text="Название:").grid(row=0, column=0, sticky="w", pady=(0, 10))
        self.title_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.title_var, width=50).grid(row=0, column=1, sticky="ew", pady=(0, 10))
        
        # Жанр
        ttk.Label(main_frame, text="Жанр:").grid(row=1, column=0, sticky="w", pady=(0, 10))
        self.genre_var = tk.StringVar()
        self.genre_combobox = ttk.Combobox(main_frame, textvariable=self.genre_var, width=30)
        self.genre_combobox.grid(row=1, column=1, sticky="w", pady=(0, 10))
        
        # Заполнение списка жанров
        genres = self.disc_manager.get_all_genres()
        self.genres = {genre['name']: genre['id'] for genre in genres}
        self.genre_combobox['values'] = list(self.genres.keys())
        
        # Год выпуска
        ttk.Label(main_frame, text="Год выпуска:").grid(row=2, column=0, sticky="w", pady=(0, 10))
        self.year_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.year_var, width=10).grid(row=2, column=1, sticky="w", pady=(0, 10))
        
        # Режиссер
        ttk.Label(main_frame, text="Режиссер:").grid(row=3, column=0, sticky="w", pady=(0, 10))
        self.director_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.director_var, width=50).grid(row=3, column=1, sticky="ew", pady=(0, 10))
        
        # Актеры
        ttk.Label(main_frame, text="Актеры:").grid(row=4, column=0, sticky="w", pady=(0, 10))
        self.actors_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.actors_var, width=50).grid(row=4, column=1, sticky="ew", pady=(0, 10))
        
        # Описание
        ttk.Label(main_frame, text="Описание:").grid(row=5, column=0, sticky="nw", pady=(0, 10))
        self.description_text = tk.Text(main_frame, width=40, height=5)
        self.description_text.grid(row=5, column=1, sticky="ew", pady=(0, 10))
        
        # Количество
        ttk.Label(main_frame, text="Количество:").grid(row=6, column=0, sticky="w", pady=(0, 10))
        self.quantity_var = tk.StringVar(value="1")
        ttk.Entry(main_frame, textvariable=self.quantity_var, width=10).grid(row=6, column=1, sticky="w", pady=(0, 10))
        
        # Цена за день
        ttk.Label(main_frame, text="Цена за день (₽):").grid(row=7, column=0, sticky="w", pady=(0, 10))
        self.price_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.price_var, width=10).grid(row=7, column=1, sticky="w", pady=(0, 10))
        
        # Кнопки
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=8, column=0, columnspan=2, pady=(20, 0))
        
        ttk.Button(button_frame, text="Сохранить", command=self.save_disc).pack(side="left", padx=5)
        ttk.Button(button_frame, text="Отмена", command=self.dialog.destroy).pack(side="left", padx=5)
    
    def fill_fields(self):
        """Заполнение полей данными диска"""
        self.title_var.set(self.disc['title'])
        
        # Установка жанра
        for genre_name, genre_id in self.genres.items():
            if genre_id == self.disc['genre_id']:
                self.genre_var.set(genre_name)
                break
        
        self.year_var.set(self.disc['release_year'] if self.disc['release_year'] else "")
        self.director_var.set(self.disc['director'] if self.disc['director'] else "")
        self.actors_var.set(self.disc['actors'] if self.disc['actors'] else "")
        
        if self.disc['description']:
            self.description_text.delete(1.0, tk.END)
            self.description_text.insert(tk.END, self.disc['description'])
        
        self.quantity_var.set(self.disc['quantity'])
        self.price_var.set(self.disc['price_per_day'])
    
    def save_disc(self):
        """Сохранение данных диска"""
        # Проверка обязательных полей
        title = self.title_var.get().strip()
        if not title:
            messagebox.showerror("Ошибка", "Название диска обязательно для заполнения")
            return
        
        # Получение значений полей
        genre_name = self.genre_var.get()
        genre_id = self.genres.get(genre_name) if genre_name else None
        
        try:
            year = int(self.year_var.get()) if self.year_var.get().strip() else None
            quantity = int(self.quantity_var.get()) if self.quantity_var.get().strip() else 1
            price = float(self.price_var.get()) if self.price_var.get().strip() else 0
        except ValueError:
            messagebox.showerror("Ошибка", "Год, количество и цена должны быть числами")
            return
        
        director = self.director_var.get().strip()
        actors = self.actors_var.get().strip()
        description = self.description_text.get(1.0, tk.END).strip()
        
        # Сохранение данных
        if self.disc:  # Редактирование
            success, message = self.disc_manager.update_disc(
                self.disc['id'], title, genre_id, year, director, actors, description, quantity, price
            )
            log_action = "update_disc"
            log_details = f"Обновлен диск: {title}"
        else:  # Добавление
            success, message, _ = self.disc_manager.add_disc(
                title, genre_id, year, director, actors, description, quantity, price
            )
            log_action = "add_disc"
            log_details = f"Добавлен диск: {title}"
        
        if success:
            # Запись в лог
            self.disc_manager.db.add_log(self.user['id'], log_action, log_details)
            
            messagebox.showinfo("Информация", message)
            self.dialog.destroy()
            
            # Обновление списка дисков
            self.parent.load_discs()
        else:
            messagebox.showerror("Ошибка", message)