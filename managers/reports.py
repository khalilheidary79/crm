import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import io
import logging

class ReportsManager:
    def __init__(self, database):
        self.db = database
    
    def get_customer_status_chart(self):
        """Generate customer status distribution chart"""
        try:
            query = "SELECT status, COUNT(*) as count FROM customers GROUP BY status"
            results = self.db.execute_query(query)
            
            if results:
                df = pd.DataFrame([dict(row) for row in results])
                fig = px.pie(df, values='count', names='status', 
                           title='Customer Status Distribution')
                fig.update_traces(textposition='inside', textinfo='percent+label')
                return fig
            return None
        except Exception as e:
            logging.error(f"Error generating customer status chart: {e}")
            return None
    
    def get_customer_growth_chart(self):
        """Generate customer growth over time chart"""
        try:
            query = '''
                SELECT DATE(created_at) as date, COUNT(*) as count
                FROM customers
                WHERE created_at >= date('now', '-90 days')
                GROUP BY DATE(created_at)
                ORDER BY date
            '''
            results = self.db.execute_query(query)
            
            if results:
                df = pd.DataFrame([dict(row) for row in results])
                df['cumulative'] = df['count'].cumsum()
                
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=df['date'], y=df['cumulative'],
                                       mode='lines+markers',
                                       name='Cumulative Customers',
                                       line=dict(color='blue')))
                fig.add_trace(go.Bar(x=df['date'], y=df['count'],
                                   name='Daily New Customers',
                                   opacity=0.7,
                                   marker_color='lightblue'))
                
                fig.update_layout(title='Customer Growth (Last 90 Days)',
                                xaxis_title='Date',
                                yaxis_title='Count')
                return fig
            return None
        except Exception as e:
            logging.error(f"Error generating customer growth chart: {e}")
            return None
    
    def get_activity_type_chart(self):
        """Generate activity type distribution chart"""
        try:
            query = '''
                SELECT activity_type, COUNT(*) as count
                FROM activities
                GROUP BY activity_type
                ORDER BY count DESC
            '''
            results = self.db.execute_query(query)
            
            if results:
                df = pd.DataFrame([dict(row) for row in results])
                fig = px.bar(df, x='activity_type', y='count',
                           title='Activity Types Distribution')
                fig.update_layout(xaxis_title='Activity Type', yaxis_title='Count')
                return fig
            return None
        except Exception as e:
            logging.error(f"Error generating activity type chart: {e}")
            return None
    
    def get_activity_timeline_chart(self):
        """Generate activity timeline chart"""
        try:
            query = '''
                SELECT DATE(activity_date) as date, COUNT(*) as count
                FROM activities
                WHERE activity_date >= date('now', '-30 days')
                GROUP BY DATE(activity_date)
                ORDER BY date
            '''
            results = self.db.execute_query(query)
            
            if results:
                df = pd.DataFrame([dict(row) for row in results])
                fig = px.line(df, x='date', y='count',
                            title='Daily Activities (Last 30 Days)',
                            markers=True)
                fig.update_layout(xaxis_title='Date', yaxis_title='Activity Count')
                return fig
            return None
        except Exception as e:
            logging.error(f"Error generating activity timeline chart: {e}")
            return None
    
    def get_customer_summary(self):
        """Get customer summary report"""
        try:
            query = '''
                SELECT c.first_name, c.last_name, c.email, c.company, c.status,
                       COUNT(a.id) as total_activities,
                       MAX(a.activity_date) as last_activity,
                       c.created_at
                FROM customers c
                LEFT JOIN activities a ON c.id = a.customer_id
                GROUP BY c.id, c.first_name, c.last_name, c.email, c.company, c.status, c.created_at
                ORDER BY c.last_name, c.first_name
            '''
            results = self.db.execute_query(query)
            
            if results:
                df = pd.DataFrame([dict(row) for row in results])
                # Format dates
                if 'last_activity' in df.columns:
                    df['last_activity'] = pd.to_datetime(df['last_activity']).dt.strftime('%Y-%m-%d %H:%M')
                if 'created_at' in df.columns:
                    df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M')
                return df
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error generating customer summary: {e}")
            return pd.DataFrame()
    
    def get_activity_summary(self):
        """Get activity summary report"""
        try:
            query = '''
                SELECT a.id, a.activity_type, a.subject, a.description,
                       a.activity_date, a.created_at,
                       c.first_name, c.last_name, c.email, c.company
                FROM activities a
                JOIN customers c ON a.customer_id = c.id
                ORDER BY a.activity_date DESC
            '''
            results = self.db.execute_query(query)
            
            if results:
                df = pd.DataFrame([dict(row) for row in results])
                # Format dates
                if 'activity_date' in df.columns:
                    df['activity_date'] = pd.to_datetime(df['activity_date']).dt.strftime('%Y-%m-%d %H:%M')
                if 'created_at' in df.columns:
                    df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M')
                return df
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"Error generating activity summary: {e}")
            return pd.DataFrame()
    
    def export_customers_to_excel(self):
        """Export customers to Excel format"""
        try:
            query = '''
                SELECT c.first_name, c.last_name, c.email, c.phone, c.company,
                       c.address, c.status, c.notes, c.created_at, c.updated_at,
                       COUNT(a.id) as total_activities,
                       MAX(a.activity_date) as last_activity
                FROM customers c
                LEFT JOIN activities a ON c.id = a.customer_id
                GROUP BY c.id
                ORDER BY c.last_name, c.first_name
            '''
            results = self.db.execute_query(query)
            
            if results:
                df = pd.DataFrame([dict(row) for row in results])
                
                # Create Excel file in memory
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    df.to_excel(writer, sheet_name='Customers', index=False)
                    
                    # Auto-adjust column widths
                    worksheet = writer.sheets['Customers']
                    for column in worksheet.columns:
                        max_length = 0
                        column_letter = column[0].column_letter
                        for cell in column:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except:
                                pass
                        adjusted_width = min(max_length + 2, 50)
                        worksheet.column_dimensions[column_letter].width = adjusted_width
                
                return output.getvalue()
            return None
        except Exception as e:
            logging.error(f"Error exporting customers to Excel: {e}")
            return None
    
    def export_activities_to_excel(self):
        """Export activities to Excel format"""
        try:
            query = '''
                SELECT a.activity_type, a.subject, a.description,
                       a.activity_date, a.created_at,
                       c.first_name, c.last_name, c.email, c.company
                FROM activities a
                JOIN customers c ON a.customer_id = c.id
                ORDER BY a.activity_date DESC
            '''
            results = self.db.execute_query(query)
            
            if results:
                df = pd.DataFrame([dict(row) for row in results])
                
                # Create Excel file in memory
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    df.to_excel(writer, sheet_name='Activities', index=False)
                    
                    # Auto-adjust column widths
                    worksheet = writer.sheets['Activities']
                    for column in worksheet.columns:
                        max_length = 0
                        column_letter = column[0].column_letter
                        for cell in column:
                            try:
                                if len(str(cell.value)) > max_length:
                                    max_length = len(str(cell.value))
                            except:
                                pass
                        adjusted_width = min(max_length + 2, 50)
                        worksheet.column_dimensions[column_letter].width = adjusted_width
                
                return output.getvalue()
            return None
        except Exception as e:
            logging.error(f"Error exporting activities to Excel: {e}")
            return None
    
    def generate_monthly_report(self):
        """Generate comprehensive monthly report"""
        try:
            # Get date range for current month
            today = datetime.now()
            first_day = today.replace(day=1)
            
            # Customer metrics
            customers_query = '''
                SELECT 
                    COUNT(*) as total_customers,
                    SUM(CASE WHEN created_at >= ? THEN 1 ELSE 0 END) as new_customers,
                    SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END) as active_customers
                FROM customers
            '''
            customer_results = self.db.execute_query(customers_query, (first_day,))
            
            # Activity metrics
            activities_query = '''
                SELECT 
                    COUNT(*) as total_activities,
                    SUM(CASE WHEN activity_date >= ? THEN 1 ELSE 0 END) as monthly_activities,
                    activity_type,
                    COUNT(*) as type_count
                FROM activities
                WHERE activity_date >= ?
                GROUP BY activity_type
                ORDER BY type_count DESC
            '''
            activity_results = self.db.execute_query(activities_query, (first_day, first_day))
            
            report = {
                'report_date': today.strftime('%Y-%m-%d'),
                'month': today.strftime('%B %Y'),
                'customer_metrics': dict(customer_results[0]) if customer_results else {},
                'activity_breakdown': [dict(row) for row in activity_results] if activity_results else []
            }
            
            return report
        except Exception as e:
            logging.error(f"Error generating monthly report: {e}")
            return None
