#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import logging
import schedule
import time
from datetime import datetime, timedelta
import glob
import shutil

# اضافه کردن پوشه پروژه به path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import Database
from sales_manager import SalesManager

# تنظیم لاگ
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('daily_update.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class DailyUpdater:
    def __init__(self, excel_folder_path="./data/daily_files"):
        """
        مدیریت آپدیت روزانه داده‌های فروش
        
        Args:
            excel_folder_path (str): مسیر پوشه‌ای که فایل‌های اکسل روزانه در آن قرار می‌گیرند
        """
        self.excel_folder = excel_folder_path
        self.db = Database()
        self.sales_manager = SalesManager(self.db)
        
        # ایجاد پوشه در صورت عدم وجود
        if not os.path.exists(self.excel_folder):
            os.makedirs(self.excel_folder)
            logging.info(f"پوشه {self.excel_folder} ایجاد شد")
    
    def find_latest_excel_file(self):
        """پیدا کردن جدیدترین فایل اکسل"""
        try:
            # جستجو برای فایل‌های اکسل
            excel_files = glob.glob(os.path.join(self.excel_folder, "*.xlsx"))
            excel_files.extend(glob.glob(os.path.join(self.excel_folder, "*.xls")))
            
            if not excel_files:
                logging.warning("هیچ فایل اکسلی در پوشه موردنظر یافت نشد")
                return None
            
            # مرتب‌سازی بر اساس تاریخ آخرین تغییر
            excel_files.sort(key=os.path.getmtime, reverse=True)
            latest_file = excel_files[0]
            
            # بررسی اینکه آیا فایل امروز است
            file_mtime = os.path.getmtime(latest_file)
            file_date = datetime.fromtimestamp(file_mtime).date()
            today = datetime.now().date()
            
            if file_date == today:
                logging.info(f"فایل جدید امروز پیدا شد: {latest_file}")
                return latest_file
            else:
                logging.info(f"جدیدترین فایل مربوط به {file_date} است، نه امروز")
                return None
                
        except Exception as e:
            logging.error(f"خطا در پیدا کردن فایل اکسل: {e}")
            return None
    
    def backup_current_data(self):
        """بک‌آپ گیری از داده‌های فعلی"""
        try:
            backup_data = self.db.backup_database()
            if backup_data:
                backup_filename = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"
                backup_path = os.path.join("./backups", backup_filename)
                
                # ایجاد پوشه بک‌آپ در صورت عدم وجود
                if not os.path.exists("./backups"):
                    os.makedirs("./backups")
                
                with open(backup_path, 'w', encoding='utf-8') as f:
                    f.write(backup_data)
                
                logging.info(f"بک‌آپ با موفقیت ذخیره شد: {backup_path}")
                return backup_path
            else:
                logging.error("خطا در ایجاد بک‌آپ")
                return None
                
        except Exception as e:
            logging.error(f"خطا در بک‌آپ گیری: {e}")
            return None
    
    def update_sales_data(self, excel_file_path):
        """آپدیت داده‌های فروش از فایل اکسل"""
        try:
            logging.info(f"شروع آپدیت داده‌ها از فایل: {excel_file_path}")
            
            # بک‌آپ گیری قبل از آپدیت
            backup_path = self.backup_current_data()
            if not backup_path:
                logging.warning("بک‌آپ گیری ناموفق بود، ولی ادامه می‌دهیم")\n            
            # وارد کردن داده‌های جدید
            result = self.sales_manager.import_excel_data(excel_file_path)
            
            if result['success']:
                logging.info(f"آپدیت موفقیت‌آمیز - مشتریان: {result['customers_imported']}, "
                           f"محصولات: {result['products_imported']}, "
                           f"فاکتورها: {result['invoices_imported']}")
                
                # انتقال فایل به پوشه پردازش‌شده
                processed_folder = os.path.join(self.excel_folder, "processed")
                if not os.path.exists(processed_folder):
                    os.makedirs(processed_folder)
                
                processed_filename = f"processed_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{os.path.basename(excel_file_path)}"
                processed_path = os.path.join(processed_folder, processed_filename)
                shutil.move(excel_file_path, processed_path)
                logging.info(f"فایل پردازش‌شده به {processed_path} منتقل شد")
                
                return True
            else:
                logging.error(f"خطا در آپدیت داده‌ها: {result['message']}")
                return False
                
        except Exception as e:
            logging.error(f"خطا در آپدیت داده‌های فروش: {e}")
            return False
    
    def daily_update_job(self):
        """کار روزانه آپدیت"""
        logging.info("شروع کار آپدیت روزانه")
        
        # پیدا کردن جدیدترین فایل
        latest_file = self.find_latest_excel_file()
        
        if latest_file:
            # آپدیت داده‌ها
            success = self.update_sales_data(latest_file)
            if success:
                logging.info("آپدیت روزانه با موفقیت انجام شد")
            else:
                logging.error("آپدیت روزانه ناموفق بود")
        else:
            logging.info("فایل جدیدی برای آپدیت یافت نشد")
        
        logging.info("پایان کار آپدیت روزانه")
    
    def cleanup_old_backups(self, days_to_keep=7):
        """پاک کردن بک‌آپ‌های قدیمی"""
        try:
            backup_folder = "./backups"
            if not os.path.exists(backup_folder):
                return
            
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            for filename in os.listdir(backup_folder):
                if filename.startswith("backup_") and filename.endswith(".sql"):
                    file_path = os.path.join(backup_folder, filename)
                    file_date = datetime.fromtimestamp(os.path.getmtime(file_path))
                    
                    if file_date < cutoff_date:
                        os.remove(file_path)
                        logging.info(f"بک‌آپ قدیمی حذف شد: {filename}")
        
        except Exception as e:
            logging.error(f"خطا در پاکسازی بک‌آپ‌های قدیمی: {e}")
    
    def start_scheduler(self):
        """شروع scheduler برای آپدیت خودکار"""
        # برنامه‌ریزی آپدیت روزانه در ساعت ۸ صبح
        schedule.every().day.at("08:00").do(self.daily_update_job)
        
        # برنامه‌ریزی پاکسازی بک‌آپ‌های قدیمی هفتگی
        schedule.every().sunday.at("02:00").do(self.cleanup_old_backups)
        
        logging.info("سیستم آپدیت خودکار شروع شد")
        logging.info("آپدیت روزانه: هر روز ساعت ۸ صبح")
        logging.info("پاکسازی بک‌آپ‌ها: هر یکشنبه ساعت ۲ صبح")
        
        while True:
            schedule.run_pending()
            time.sleep(60)  # بررسی هر دقیقه
    
    def manual_update(self, file_path):
        """آپدیت دستی با فایل مشخص"""
        if not os.path.exists(file_path):
            logging.error(f"فایل موردنظر یافت نشد: {file_path}")
            return False
        
        success = self.update_sales_data(file_path)
        if success:
            logging.info("آپدیت دستی با موفقیت انجام شد")
        else:
            logging.error("آپدیت دستی ناموفق بود")
        
        return success

def main():
    """تابع اصلی"""
    import argparse
    
    parser = argparse.ArgumentParser(description='سیستم آپدیت روزانه داده‌های فروش')
    parser.add_argument('--folder', '-f', default='./data/daily_files', 
                       help='مسیر پوشه فایل‌های اکسل روزانه')
    parser.add_argument('--manual', '-m', help='آپدیت دستی با فایل مشخص')
    parser.add_argument('--once', action='store_true', 
                       help='اجرای یکبار آپدیت بدون شروع scheduler')
    
    args = parser.parse_args()
    
    updater = DailyUpdater(args.folder)
    
    if args.manual:
        # آپدیت دستی
        updater.manual_update(args.manual)
    elif args.once:
        # اجرای یکباره
        updater.daily_update_job()
    else:
        # شروع scheduler
        updater.start_scheduler()

if __name__ == "__main__":
    main()