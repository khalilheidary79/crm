import sqlite3
import os
import logging

class Database:
    def __init__(self, db_path="crm_database.db"):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS customers (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        customer_code TEXT UNIQUE,
                        name TEXT NOT NULL,
                        company TEXT,
                        phone TEXT,
                        address TEXT,
                        email TEXT,
                        status TEXT DEFAULT 'فعال',
                        notes TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS products (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        product_code TEXT UNIQUE,
                        name TEXT NOT NULL,
                        category TEXT,
                        price REAL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS invoices (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        invoice_number TEXT UNIQUE,
                        system_code TEXT,
                        customer_id INTEGER,
                        customer_name TEXT,
                        invoice_date TEXT,
                        total_amount REAL,
                        net_amount REAL,
                        discount_amount REAL,
                        discount_percent REAL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (customer_id) REFERENCES customers (id)
                    )
                ''')
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS invoice_items (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        invoice_id INTEGER,
                        product_code TEXT,
                        product_name TEXT,
                        quantity REAL,
                        unit_price REAL,
                        total_price REAL,
                        net_price REAL,
                        row_number INTEGER,
                        FOREIGN KEY (invoice_id) REFERENCES invoices (id) ON DELETE CASCADE
                    )
                ''')
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS activities (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        customer_id INTEGER NOT NULL,
                        activity_type TEXT NOT NULL,
                        subject TEXT NOT NULL,
                        description TEXT,
                        activity_date TIMESTAMP NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (customer_id) REFERENCES customers (id) ON DELETE CASCADE
                    )
                ''')
                conn.commit()
        except sqlite3.Error as e:
            logging.error(f"Database initialization error: {e}")
            raise

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

# این تابع را اضافه کن تا app.py بتواند دیتابیس را مقداردهی کند

def init_database():
    return Database()
