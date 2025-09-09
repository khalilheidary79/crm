import pandas as pd
from datetime import datetime, timedelta
import sqlite3
import logging

class CustomerManager:
    def __init__(self, database):
        self.db = database
    
    def add_customer(self, customer_data):
        """Add a new customer"""
        try:
            query = '''
                INSERT INTO customers (first_name, last_name, email, phone, company, address, status, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            '''
            params = (
                customer_data['first_name'],
                customer_data['last_name'],
                customer_data['email'],
                customer_data.get('phone'),
                customer_data.get('company'),
                customer_data.get('address'),
                customer_data.get('status', 'Prospect'),
                customer_data.get('notes')
            )
            
            customer_id = self.db.execute_insert(query, params)
            return customer_id is not None
        except Exception as e:
            logging.error(f"Error adding customer: {e}")
            return False
    
    def update_customer(self, customer_id, customer_data):
        """Update existing customer"""
        try:
            query = '''
                UPDATE customers 
                SET first_name = ?, last_name = ?, email = ?, phone = ?, 
                    company = ?, address = ?, status = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            '''
            params = (
                customer_data['first_name'],
                customer_data['last_name'],
                customer_data['email'],
                customer_data.get('phone'),
                customer_data.get('company'),
                customer_data.get('address'),
                customer_data.get('status', 'Prospect'),
                customer_data.get('notes'),
                customer_id
            )
            
            rows_affected = self.db.execute_update(query, params)
            return rows_affected and rows_affected > 0
        except Exception as e:
            logging.error(f"Error updating customer: {e}")
            return False
    
    def delete_customer(self, customer_id):
        """Delete customer and associated activities"""
        try:
            query = "DELETE FROM customers WHERE id = ?"
            rows_affected = self.db.execute_update(query, (customer_id,))
            return rows_affected and rows_affected > 0
        except Exception as e:
            logging.error(f"Error deleting customer: {e}")
            return False
    
    def get_customer_by_id(self, customer_id):
        """Get customer by ID"""
        try:
            query = "SELECT * FROM customers WHERE id = ?"
            results = self.db.execute_query(query, (customer_id,))
            if results:
                return dict(results[0])
            return None
        except Exception as e:
            logging.error(f"Error getting customer by ID: {e}")
            return None
    
    def get_customer_by_email(self, email):
        """Get customer by email"""
        try:
            query = "SELECT * FROM customers WHERE email = ?"
            results = self.db.execute_query(query, (email,))
            if results:
                return dict(results[0])
            return None
        except Exception as e:
            logging.error(f"Error getting customer by email: {e}")
            return None
    
    def get_all_customers(self):
        """Get all customers"""
        try:
            query = '''
                SELECT c.*, 
                       (SELECT MAX(a.activity_date) FROM activities a WHERE a.customer_id = c.id) as last_activity
                FROM customers c
                ORDER BY c.created_at DESC
            '''
            results = self.db.execute_query(query)
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error getting all customers: {e}")
            return pd.DataFrame()
    
    def search_customers(self, search_term="", status_filter="All", sort_by="Name"):
        """Search and filter customers"""
        try:
            base_query = '''
                SELECT c.*, 
                       (SELECT MAX(a.activity_date) FROM activities a WHERE a.customer_id = c.id) as last_activity
                FROM customers c
                WHERE 1=1
            '''
            params = []
            
            # Add search filter
            if search_term:
                base_query += " AND (c.first_name LIKE ? OR c.last_name LIKE ? OR c.email LIKE ? OR c.phone LIKE ?)"
                search_param = f"%{search_term}%"
                params.extend([search_param, search_param, search_param, search_param])
            
            # Add status filter
            if status_filter != "All":
                base_query += " AND c.status = ?"
                params.append(status_filter)
            
            # Add sorting
            if sort_by == "Name":
                base_query += " ORDER BY c.first_name, c.last_name"
            elif sort_by == "Created Date":
                base_query += " ORDER BY c.created_at DESC"
            elif sort_by == "Last Activity":
                base_query += " ORDER BY last_activity DESC"
            
            results = self.db.execute_query(base_query, params)
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error searching customers: {e}")
            return pd.DataFrame()
    
    def get_total_customers(self):
        """Get total number of customers"""
        try:
            query = "SELECT COUNT(*) as count FROM customers"
            results = self.db.execute_query(query)
            if results:
                return results[0]['count']
            return 0
        except Exception as e:
            logging.error(f"Error getting total customers: {e}")
            return 0
    
    def get_active_customers(self):
        """Get number of active customers"""
        try:
            query = "SELECT COUNT(*) as count FROM customers WHERE status = 'Active'"
            results = self.db.execute_query(query)
            if results:
                return results[0]['count']
            return 0
        except Exception as e:
            logging.error(f"Error getting active customers: {e}")
            return 0
    
    def get_customer_status_distribution(self):
        """Get customer status distribution"""
        try:
            query = "SELECT status, COUNT(*) as count FROM customers GROUP BY status"
            results = self.db.execute_query(query)
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error getting customer status distribution: {e}")
            return pd.DataFrame()
    
    def get_recent_customers(self, limit=10):
        """Get recently added customers"""
        try:
            query = '''
                SELECT id, first_name, last_name, email, company, status, created_at
                FROM customers 
                ORDER BY created_at DESC 
                LIMIT ?
            '''
            results = self.db.execute_query(query, (limit,))
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error getting recent customers: {e}")
            return pd.DataFrame()
    
    def get_database_size(self):
        """Get database size in MB"""
        return self.db.get_database_size()
    
    def create_backup(self):
        """Create database backup"""
        return self.db.backup_database()
    
    def restore_backup(self, backup_sql):
        """Restore database from backup"""
        return self.db.restore_database(backup_sql)
    
    def clear_all_data(self):
        """Clear all customer and activity data"""
        return self.db.clear_all_data()
    
    def import_customer_batch(self, customers_data):
        """Import multiple customers at once"""
        try:
            imported = 0
            updated = 0
            errors = []
            
            for idx, customer_data in enumerate(customers_data):
                try:
                    existing = self.get_customer_by_email(customer_data['email'])
                    if existing:
                        if customer_data.get('update_existing', False):
                            if self.update_customer(existing['id'], customer_data):
                                updated += 1
                        else:
                            continue  # Skip duplicate
                    else:
                        if self.add_customer(customer_data):
                            imported += 1
                except Exception as e:
                    errors.append({'row': idx + 1, 'message': str(e)})
            
            return {
                'success': True,
                'imported': imported,
                'updated': updated,
                'errors': errors
            }
        except Exception as e:
            logging.error(f"Error in batch import: {e}")
            return {
                'success': False,
                'message': str(e)
            }
