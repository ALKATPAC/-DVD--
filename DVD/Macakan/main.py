import tkinter as tk
from tkinter import messagebox
import sqlite3
import os
from datetime import datetime

# Импорт модулей приложения
from database import create_database
from auth import LoginWindow
from gui import MainApplication

def main():
    # Создание базы данных, если она не существует
    if not os.path.exists('dvd_rental.db'):
        create_database()
    
    # Создание главного окна приложения
    root = tk.Tk()
    root.title("DVD Прокат - Система управления")
    root.geometry("1200x700")
    root.minsize(1000, 600)
    
    # Запуск окна авторизации
    login_window = LoginWindow(root)
    
    # Запуск главного цикла приложения
    root.mainloop()

if __name__ == "__main__":
    main()