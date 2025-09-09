import pandas as pd
from datetime import datetime, timedelta
import logging

class ActivityTracker:
    def __init__(self, database):
        self.db = database
    
    def add_activity(self, activity_data):
        """Add a new activity"""
        try:
            query = '''
                INSERT INTO activities (customer_id, activity_type, subject, description, activity_date)
                VALUES (?, ?, ?, ?, ?)
            '''
            params = (
                activity_data['customer_id'],
                activity_data['activity_type'],
                activity_data['subject'],
                activity_data.get('description'),
                activity_data['activity_date']
            )
            
            activity_id = self.db.execute_insert(query, params)
            return activity_id is not None
        except Exception as e:
            logging.error(f"Error adding activity: {e}")
            return False
    
    def update_activity(self, activity_id, activity_data):
        """Update existing activity"""
        try:
            query = '''
                UPDATE activities 
                SET customer_id = ?, activity_type = ?, subject = ?, 
                    description = ?, activity_date = ?
                WHERE id = ?
            '''
            params = (
                activity_data['customer_id'],
                activity_data['activity_type'],
                activity_data['subject'],
                activity_data.get('description'),
                activity_data['activity_date'],
                activity_id
            )
            
            rows_affected = self.db.execute_update(query, params)
            return rows_affected and rows_affected > 0
        except Exception as e:
            logging.error(f"Error updating activity: {e}")
            return False
    
    def delete_activity(self, activity_id):
        """Delete activity"""
        try:
            query = "DELETE FROM activities WHERE id = ?"
            rows_affected = self.db.execute_update(query, (activity_id,))
            return rows_affected and rows_affected > 0
        except Exception as e:
            logging.error(f"Error deleting activity: {e}")
            return False
    
    def get_activity_by_id(self, activity_id):
        """Get activity by ID"""
        try:
            query = '''
                SELECT a.*, c.first_name, c.last_name, c.email
                FROM activities a
                JOIN customers c ON a.customer_id = c.id
                WHERE a.id = ?
            '''
            results = self.db.execute_query(query, (activity_id,))
            if results:
                return dict(results[0])
            return None
        except Exception as e:
            logging.error(f"Error getting activity by ID: {e}")
            return None
    
    def get_activities_by_customer(self, customer_id, limit=None):
        """Get activities for a specific customer"""
        try:
            query = '''
                SELECT a.*, c.first_name, c.last_name
                FROM activities a
                JOIN customers c ON a.customer_id = c.id
                WHERE a.customer_id = ?
                ORDER BY a.activity_date DESC
            '''
            params = [customer_id]
            
            if limit:
                query += " LIMIT ?"
                params.append(limit)
            
            results = self.db.execute_query(query, params)
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error getting activities by customer: {e}")
            return pd.DataFrame()
    
    def get_all_activities(self, limit=None):
        """Get all activities"""
        try:
            query = '''
                SELECT a.*, 
                       c.first_name, c.last_name, c.email,
                       (c.first_name || ' ' || c.last_name) as customer_name
                FROM activities a
                JOIN customers c ON a.customer_id = c.id
                ORDER BY a.activity_date DESC
            '''
            params = []
            
            if limit:
                query += " LIMIT ?"
                params.append(limit)
            
            results = self.db.execute_query(query, params)
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error getting all activities: {e}")
            return pd.DataFrame()
    
    def get_filtered_activities(self, customer_filter="All", activity_type="All", days_back=30):
        """Get filtered activities"""
        try:
            base_query = '''
                SELECT a.*, 
                       c.first_name, c.last_name, c.email,
                       (c.first_name || ' ' || c.last_name) as customer_name
                FROM activities a
                JOIN customers c ON a.customer_id = c.id
                WHERE a.activity_date >= ?
            '''
            
            # Calculate date filter
            date_filter = datetime.now() - timedelta(days=days_back)
            params = [date_filter]
            
            # Add customer filter
            if customer_filter != "All":
                base_query += " AND (c.first_name || ' ' || c.last_name) = ?"
                params.append(customer_filter)
            
            # Add activity type filter
            if activity_type != "All":
                base_query += " AND a.activity_type = ?"
                params.append(activity_type)
            
            base_query += " ORDER BY a.activity_date DESC"
            
            results = self.db.execute_query(base_query, params)
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error getting filtered activities: {e}")
            return pd.DataFrame()
    
    def get_recent_activities_count(self, days=7):
        """Get count of recent activities"""
        try:
            date_filter = datetime.now() - timedelta(days=days)
            query = "SELECT COUNT(*) as count FROM activities WHERE activity_date >= ?"
            results = self.db.execute_query(query, (date_filter,))
            if results:
                return results[0]['count']
            return 0
        except Exception as e:
            logging.error(f"Error getting recent activities count: {e}")
            return 0
    
    def get_total_activities(self):
        """Get total number of activities"""
        try:
            query = "SELECT COUNT(*) as count FROM activities"
            results = self.db.execute_query(query)
            if results:
                return results[0]['count']
            return 0
        except Exception as e:
            logging.error(f"Error getting total activities: {e}")
            return 0
    
    def get_activities_by_date(self, days_back=30):
        """Get activities grouped by date"""
        try:
            date_filter = datetime.now() - timedelta(days=days_back)
            query = '''
                SELECT DATE(activity_date) as date, COUNT(*) as count
                FROM activities
                WHERE activity_date >= ?
                GROUP BY DATE(activity_date)
                ORDER BY date
            '''
            results = self.db.execute_query(query, (date_filter,))
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error getting activities by date: {e}")
            return pd.DataFrame()
    
    def get_activities_by_type(self):
        """Get activities grouped by type"""
        try:
            query = '''
                SELECT activity_type, COUNT(*) as count
                FROM activities
                GROUP BY activity_type
                ORDER BY count DESC
            '''
            results = self.db.execute_query(query)
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error getting activities by type: {e}")
            return pd.DataFrame()
    
    def get_customer_activity_summary(self):
        """Get activity summary by customer"""
        try:
            query = '''
                SELECT c.id, c.first_name, c.last_name, c.email,
                       COUNT(a.id) as total_activities,
                       MAX(a.activity_date) as last_activity,
                       MIN(a.activity_date) as first_activity
                FROM customers c
                LEFT JOIN activities a ON c.id = a.customer_id
                GROUP BY c.id, c.first_name, c.last_name, c.email
                ORDER BY total_activities DESC
            '''
            results = self.db.execute_query(query)
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error getting customer activity summary: {e}")
            return pd.DataFrame()
