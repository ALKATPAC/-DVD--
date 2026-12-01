import sqlite3
from datetime import datetime, timedelta
from database import DatabaseManager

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
            return_date = datetime.strptime(rental['return_date'], '%Y-%m-%d %H:%M:%S')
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