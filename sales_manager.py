import pandas as pd
from datetime import datetime, timedelta
import sqlite3
import logging

class SalesManager:
    def __init__(self, database):
        self.db = database
    
    def import_excel_data(self, file_path):
        """واردات داده‌های فروش از فایل اکسل"""
        try:
            # خواندن فایل اکسل
            df = pd.read_excel(file_path)
            
            # پاک کردن داده‌های قبلی
            self.clear_sales_data()
            
            # پردازش و وارد کردن داده‌ها
            customers_imported = self.process_customers(df)
            products_imported = self.process_products(df)
            invoices_imported = self.process_invoices(df)
            
            return {
                'success': True,
                'customers_imported': customers_imported,
                'products_imported': products_imported,
                'invoices_imported': invoices_imported,
                'total_rows': len(df)
            }
            
        except Exception as e:
            logging.error(f"خطا در واردات فایل اکسل: {e}")
            return {'success': False, 'message': str(e)}
    
    def process_customers(self, df):
        """پردازش و وارد کردن مشتریان"""
        try:
            customers_data = df[['کدمشتری', 'نام‌مشتری']].drop_duplicates()
            imported = 0
            
            for _, row in customers_data.iterrows():
                if pd.notna(row['کدمشتری']) and pd.notna(row['نام‌مشتری']):
                    query = '''
                        INSERT OR REPLACE INTO customers 
                        (customer_code, name, status, created_at) 
                        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                    '''
                    params = (
                        str(int(row['کدمشتری'])),
                        str(row['نام‌مشتری']).strip(),
                        'فعال'
                    )
                    
                    if self.db.execute_insert(query, params):
                        imported += 1
            
            return imported
            
        except Exception as e:
            logging.error(f"خطا در پردازش مشتریان: {e}")
            return 0
    
    def process_products(self, df):
        """پردازش و وارد کردن محصولات"""
        try:
            products_data = df[['کدسورت‌کالا', 'نام‌کالا', 'في‌ناخالص']].drop_duplicates()
            imported = 0
            
            for _, row in products_data.iterrows():
                if pd.notna(row['کدسورت‌کالا']) and pd.notna(row['نام‌کالا']):
                    query = '''
                        INSERT OR REPLACE INTO products 
                        (product_code, name, price, created_at) 
                        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                    '''
                    params = (
                        str(int(row['کدسورت‌کالا'])),
                        str(row['نام‌کالا']).strip(),
                        float(row['في‌ناخالص']) if pd.notna(row['في‌ناخالص']) else 0.0
                    )
                    
                    if self.db.execute_insert(query, params):
                        imported += 1
            
            return imported
            
        except Exception as e:
            logging.error(f"خطا در پردازش محصولات: {e}")
            return 0
    
    def process_invoices(self, df):
        """پردازش و وارد کردن فاکتورها"""
        try:
            imported = 0
            
            for _, row in df.iterrows():
                try:
                    # وارد کردن فاکتور
                    invoice_query = '''
                        INSERT OR REPLACE INTO invoices 
                        (invoice_number, system_code, customer_name, invoice_date, 
                         total_amount, net_amount, discount_amount, discount_percent, created_at) 
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    '''
                    invoice_params = (
                        str(int(row['شماره‌فاكتور'])) if pd.notna(row['شماره‌فاكتور']) else None,
                        str(int(row['كدسيستمي‌فاكتورفروش'])) if pd.notna(row['كدسيستمي‌فاكتورفروش']) else None,
                        str(row['نام‌مشتری']).strip() if pd.notna(row['نام‌مشتری']) else None,
                        str(row['تاريخ‌فاكتورفروش']) if pd.notna(row['تاريخ‌فاكتورفروش']) else None,
                        float(row['مبلغ‌ناخالص‌فروش']) if pd.notna(row['مبلغ‌ناخالص‌فروش']) else 0.0,
                        float(row['مبلغ‌خالص‌فروش']) if pd.notna(row['مبلغ‌خالص‌فروش']) else 0.0,
                        float(row['مبلغ‌تخفيف‌فروش']) if pd.notna(row['مبلغ‌تخفيف‌فروش']) else 0.0,
                        float(row['درصدتخفيف‌فروش']) if pd.notna(row['درصدتخفيف‌فروش']) else 0.0
                    )
                    
                    invoice_id = self.db.execute_insert(invoice_query, invoice_params)
                    
                    if invoice_id:
                        # وارد کردن آیتم فاکتور
                        item_query = '''
                            INSERT INTO invoice_items 
                            (invoice_id, product_code, product_name, quantity, 
                             unit_price, total_price, net_price, row_number) 
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        '''
                        item_params = (
                            invoice_id,
                            str(int(row['کدسورت‌کالا'])) if pd.notna(row['کدسورت‌کالا']) else None,
                            str(row['نام‌کالا']).strip() if pd.notna(row['نام‌کالا']) else None,
                            float(row['تعدادفروش']) if pd.notna(row['تعدادفروش']) else 1.0,
                            float(row['في‌ناخالص']) if pd.notna(row['في‌ناخالص']) else 0.0,
                            float(row['مبلغ‌ناخالص‌فروش']) if pd.notna(row['مبلغ‌ناخالص‌فروش']) else 0.0,
                            float(row['مبلغ‌خالص‌فروش']) if pd.notna(row['مبلغ‌خالص‌فروش']) else 0.0,
                            int(row['رديف']) if pd.notna(row['رديف']) else 1
                        )
                        
                        self.db.execute_insert(item_query, item_params)
                        imported += 1
                        
                except Exception as e:
                    logging.error(f"خطا در پردازش ردیف فاکتور: {e}")
                    continue
            
            return imported
            
        except Exception as e:
            logging.error(f"خطا در پردازش فاکتورها: {e}")
            return 0
    
    def clear_sales_data(self):
        """پاک کردن داده‌های فروش قبلی"""
        try:
            self.db.execute_update("DELETE FROM invoice_items")
            self.db.execute_update("DELETE FROM invoices") 
            self.db.execute_update("DELETE FROM products")
            self.db.execute_update("DELETE FROM customers WHERE customer_code IS NOT NULL")
            return True
        except Exception as e:
            logging.error(f"خطا در پاک کردن داده‌ها: {e}")
            return False
    
    def get_sales_summary(self):
        """خلاصه فروش"""
        try:
            query = '''
                SELECT 
                    COUNT(DISTINCT invoice_number) as total_invoices,
                    COUNT(DISTINCT customer_name) as total_customers,
                    COUNT(DISTINCT product_name) as total_products,
                    SUM(net_amount) as total_net_sales,
                    SUM(total_amount) as total_gross_sales,
                    SUM(discount_amount) as total_discount
                FROM invoices
            '''
            results = self.db.execute_query(query)
            if results:
                return dict(results[0])
            return {}
        except Exception as e:
            logging.error(f"خطا در دریافت خلاصه فروش: {e}")
            return {}
    
    def get_top_customers(self, limit=10):
        """برترین مشتریان بر اساس فروش"""
        try:
            query = '''
                SELECT 
                    customer_name,
                    COUNT(*) as total_invoices,
                    SUM(net_amount) as total_sales,
                    AVG(net_amount) as avg_invoice_amount
                FROM invoices
                GROUP BY customer_name
                ORDER BY total_sales DESC
                LIMIT ?
            '''
            results = self.db.execute_query(query, (limit,))
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"خطا در دریافت برترین مشتریان: {e}")
            return pd.DataFrame()
    
    def get_sales_by_date(self, days_back=30):
        """فروش بر اساس تاریخ"""
        try:
            query = '''
                SELECT 
                    invoice_date,
                    COUNT(*) as invoice_count,
                    SUM(net_amount) as daily_sales
                FROM invoices
                GROUP BY invoice_date
                ORDER BY invoice_date
            '''
            results = self.db.execute_query(query)
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"خطا در دریافت فروش بر اساس تاریخ: {e}")
            return pd.DataFrame()
    
    def get_top_products(self, limit=10):
        """محصولات پرفروش"""
        try:
            query = '''
                SELECT 
                    ii.product_name,
                    COUNT(*) as sales_count,
                    SUM(ii.quantity) as total_quantity,
                    SUM(ii.net_price) as total_sales
                FROM invoice_items ii
                GROUP BY ii.product_name
                ORDER BY total_sales DESC
                LIMIT ?
            '''
            results = self.db.execute_query(query, (limit,))
            if results:
                return pd.DataFrame([dict(row) for row in results])
            return pd.DataFrame()
        except Exception as e:
            logging.error(f"خطا در دریافت محصولات پرفروش: {e}")
            return pd.DataFrame()