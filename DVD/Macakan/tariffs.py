import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
from database import DatabaseManager

class TariffManager:
    """Класс для управления тарифами DVD-проката"""
    def __init__(self, db):
        self.db = db
    
    def get_all_tariffs(self):
        """Получение всех тарифов"""
        self.db.connect()
        self.db.cursor.execute("SELECT * FROM tariffs ORDER BY name")
        tariffs = self.db.fetchall()
        self.db.close()
        return tariffs
    
    def get_tariff_by_id(self, tariff_id):
        """Получение тарифа по ID"""
        self.db.connect()
        self.db.cursor.execute("SELECT * FROM tariffs WHERE id = ?", (tariff_id,))
        tariff = self.db.fetchone()
        self.db.close()
        return tariff
    
    def add_tariff(self, name, daily_rate, late_fee_per_day, damage_fee):
        """Добавление нового тарифа"""
        self.db.connect()
        try:
            self.db.cursor.execute("""
                INSERT INTO tariffs (name, daily_rate, late_fee_per_day, damage_fee) 
                VALUES (?, ?, ?, ?)
            """, (name, daily_rate, late_fee_per_day, damage_fee))
            self.db.commit()
            tariff_id = self.db.cursor.lastrowid
            self.db.close()
            return True, "Тариф успешно добавлен", tariff_id
        except sqlite3.Error as e:
            self.db.close()
            return False, f"Ошибка при добавлении тарифа: {e}", None
    
    def update_tariff(self, tariff_id, name, daily_rate, late_fee_per_day, damage_fee):
        """Обновление информации о тарифе"""
        self.db.connect()
        try:
            self.db.cursor.execute("""
                UPDATE tariffs 
                SET name = ?, daily_rate = ?, late_fee_per_day = ?, damage_fee = ? 
                WHERE id = ?
            """, (name, daily_rate, late_fee_per_day, damage_fee, tariff_id))
            self.db.commit()
            self.db.close()
            return True, "Информация о тарифе успешно обновлена"
        except sqlite3.Error as e:
            self.db.close()
            return False, f"Ошибка при обновлении информации о тарифе: {e}"
    
    def delete_tariff(self, tariff_id):
        """Удаление тарифа"""
        self.db.connect()
        try:
            # Проверка, используется ли тариф в арендах
            self.db.cursor.execute("""
                SELECT COUNT(*) FROM rentals 
                WHERE tariff_id = ?
            """, (tariff_id,))
            count = self.db.cursor.fetchone()[0]
            if count > 0:
                self.db.close()
                return False, "Невозможно удалить тариф, так как он используется в арендах"
            
            self.db.cursor.execute("DELETE FROM tariffs WHERE id = ?", (tariff_id,))
            self.db.commit()
            self.db.close()
            return True, "Тариф успешно удален"
        except sqlite3.Error as e:
            self.db.close()
            return False, f"Ошибка при удалении тарифа: {e}"
    
    def calculate_rental_cost(self, disc_price_per_day, days, tariff_id=None):
        """Расчет стоимости аренды с учетом тарифа"""
        if not tariff_id:
            # Без тарифа - стандартная стоимость
            return disc_price_per_day * days
        
        self.db.connect()
        self.db.cursor.execute("SELECT * FROM tariffs WHERE id = ?", (tariff_id,))
        tariff = self.db.fetchone()
        self.db.close()
        
        if not tariff:
            # Тариф не найден - стандартная стоимость
            return disc_price_per_day * days
        
        # Расчет стоимости по дневной ставке тарифа
        return tariff['daily_rate'] * days


class TariffDialog:
    """Диалоговое окно для добавления/редактирования тарифа"""
    def __init__(self, parent, user, tariff_manager, tariff=None):
        self.parent = parent
        self.user = user
        self.tariff_manager = tariff_manager
        self.tariff = tariff
        self.db = DatabaseManager()
        
        # Создание окна
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Редактирование тарифа" if tariff else "Добавление тарифа")
        self.dialog.geometry("500x350")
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
        
        # Название тарифа
        ttk.Label(main_frame, text="Название тарифа:").grid(row=0, column=0, sticky="w", pady=(0, 10))
        self.name_var = tk.StringVar(value=self.tariff['name'] if self.tariff else "")
        ttk.Entry(main_frame, textvariable=self.name_var, width=30).grid(row=0, column=1, sticky="ew", pady=(0, 10))
        
        # Дневная ставка
        ttk.Label(main_frame, text="Дневная ставка:").grid(row=1, column=0, sticky="w", pady=(0, 10))
        self.daily_rate_var = tk.StringVar(value=str(self.tariff['daily_rate']) if self.tariff else "")
        ttk.Entry(main_frame, textvariable=self.daily_rate_var, width=10).grid(row=1, column=1, sticky="w", pady=(0, 10))
        
        # Штраф за просрочку в день
        ttk.Label(main_frame, text="Штраф за просрочку в день:").grid(row=2, column=0, sticky="w", pady=(0, 10))
        self.late_fee_var = tk.StringVar(value=str(self.tariff['late_fee_per_day']) if self.tariff else "")
        ttk.Entry(main_frame, textvariable=self.late_fee_var, width=10).grid(row=2, column=1, sticky="w", pady=(0, 10))
        
        # Штраф за повреждение
        ttk.Label(main_frame, text="Штраф за повреждение:").grid(row=3, column=0, sticky="w", pady=(0, 10))
        self.damage_fee_var = tk.StringVar(value=str(self.tariff['damage_fee']) if self.tariff else "")
        ttk.Entry(main_frame, textvariable=self.damage_fee_var, width=10).grid(row=3, column=1, sticky="w", pady=(0, 10))
        
        # Кнопки
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=(20, 0))
        
        ttk.Button(button_frame, text="Сохранить", command=self.save_tariff).pack(side="left", padx=5)
        ttk.Button(button_frame, text="Отмена", command=self.dialog.destroy).pack(side="left", padx=5)
    
    def save_tariff(self):
        """Сохранение данных тарифа"""
        # Проверка заполнения обязательных полей
        name = self.name_var.get().strip()
        daily_rate_text = self.daily_rate_var.get().strip()
        late_fee_text = self.late_fee_var.get().strip()
        damage_fee_text = self.damage_fee_var.get().strip()
        
        if not name or not daily_rate_text or not late_fee_text or not damage_fee_text:
            messagebox.showwarning("Предупреждение", "Необходимо заполнить все обязательные поля")
            return
        
        # Проверка корректности числовых значений
        try:
            daily_rate = float(daily_rate_text)
            if daily_rate < 0:
                messagebox.showwarning("Предупреждение", "Дневная ставка должна быть положительным числом")
                return
        except ValueError:
            messagebox.showwarning("Предупреждение", "Дневная ставка должна быть числом")
            return
        
        try:
            late_fee = float(late_fee_text)
            if late_fee < 0:
                messagebox.showwarning("Предупреждение", "Штраф за просрочку должен быть положительным числом")
                return
        except ValueError:
            messagebox.showwarning("Предупреждение", "Штраф за просрочку должен быть числом")
            return
            
        try:
            damage_fee = float(damage_fee_text)
            if damage_fee < 0:
                messagebox.showwarning("Предупреждение", "Штраф за повреждение должен быть положительным числом")
                return
        except ValueError:
            messagebox.showwarning("Предупреждение", "Штраф за повреждение должен быть числом")
            return
        
        # Сохранение данных
        if self.tariff:  # Редактирование существующего тарифа
            success, message = self.tariff_manager.update_tariff(
                self.tariff['id'], name, daily_rate, late_fee, damage_fee
            )
        else:  # Добавление нового тарифа
            success, message, _ = self.tariff_manager.add_tariff(
                name, daily_rate, late_fee, damage_fee
            )
        
        if success:
            messagebox.showinfo("Информация", message)
            
            # Запись в лог
            action = "update_tariff" if self.tariff else "add_tariff"
            self.db.add_log(self.user['id'], action, f"Тариф: {name}")
            
            # Обновление списка тарифов в родительском окне
            if hasattr(self.parent, 'load_tariffs'):
                self.parent.load_tariffs()
            
            # Закрытие окна
            self.dialog.destroy()
        else:
            messagebox.showerror("Ошибка", message)


