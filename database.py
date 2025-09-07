import sqlite3
import os
from datetime import datetime
import logging

class Database:
    def __init__(self, db_path="crm_database.db"):
        self.db_path = db_path
        self.init_database()
        
    def init_database(self):
        """Initialize database tables"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create customers table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS customers (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        first_name TEXT NOT NULL,
                        last_name TEXT NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        phone TEXT,
                        company TEXT,
                        address TEXT,
                        status TEXT DEFAULT 'Prospect',
                        notes TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create activities table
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
                
                # Create indexes for better performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_email ON customers(email)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_status ON customers(status)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_activities_customer_id ON activities(customer_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_activities_date ON activities(activity_date)')
                
                # Create trigger to update updated_at timestamp
                cursor.execute('''
                    CREATE TRIGGER IF NOT EXISTS update_customers_timestamp 
                    AFTER UPDATE ON customers
                    FOR EACH ROW
                    BEGIN
                        UPDATE customers SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
                    END
                ''')
                
                conn.commit()
                
        except sqlite3.Error as e:
            logging.error(f"Database initialization error: {e}")
            raise
    
    def get_connection(self):
        """Get database connection"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error as e:
            logging.error(f"Database connection error: {e}")
            raise
    
    def execute_query(self, query, params=None):
        """Execute a query and return results"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                return cursor.fetchall()
        except sqlite3.Error as e:
            logging.error(f"Query execution error: {e}")
            return None
    
    def execute_insert(self, query, params=None):
        """Execute an insert query and return the last row id"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                conn.commit()
                return cursor.lastrowid
        except sqlite3.Error as e:
            logging.error(f"Insert execution error: {e}")
            return None
    
    def execute_update(self, query, params=None):
        """Execute an update/delete query and return affected rows"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                conn.commit()
                return cursor.rowcount
        except sqlite3.Error as e:
            logging.error(f"Update execution error: {e}")
            return None
    
    def get_database_size(self):
        """Get database file size in MB"""
        try:
            if os.path.exists(self.db_path):
                size_bytes = os.path.getsize(self.db_path)
                return size_bytes / (1024 * 1024)  # Convert to MB
            return 0
        except Exception as e:
            logging.error(f"Error getting database size: {e}")
            return 0
    
    def backup_database(self):
        """Create a backup of the database"""
        try:
            with self.get_connection() as conn:
                backup_sql = ""
                for line in conn.iterdump():
                    backup_sql += line + "\n"
                return backup_sql
        except sqlite3.Error as e:
            logging.error(f"Backup error: {e}")
            return None
    
    def restore_database(self, backup_sql):
        """Restore database from backup SQL"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                # Clear existing tables
                cursor.execute("DROP TABLE IF EXISTS activities")
                cursor.execute("DROP TABLE IF EXISTS customers")
                
                # Execute backup SQL
                cursor.executescript(backup_sql)
                conn.commit()
                return True
        except sqlite3.Error as e:
            logging.error(f"Restore error: {e}")
            return False
    
    def clear_all_data(self):
        """Clear all data from tables"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM activities")
                cursor.execute("DELETE FROM customers")
                conn.commit()
                return True
        except sqlite3.Error as e:
            logging.error(f"Clear data error: {e}")
            return False
