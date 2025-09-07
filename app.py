import streamlit as st
import pandas as pd
from datetime import datetime
import os

# Import custom modules
from database import Database
from customer_manager import CustomerManager
from activity_tracker import ActivityTracker
from reports import ReportsManager
from excel_importer import ExcelImporter
from sales_manager import SalesManager
from utils import format_phone_number, validate_email

# Initialize database
@st.cache_resource
def init_database():
    return Database()

# Initialize managers
@st.cache_resource
def init_managers():
    db = init_database()
    customer_manager = CustomerManager(db)
    activity_tracker = ActivityTracker(db)
    reports_manager = ReportsManager(db)
    excel_importer = ExcelImporter(db)
    sales_manager = SalesManager(db)
    return customer_manager, activity_tracker, reports_manager, excel_importer, sales_manager

def main():
    st.set_page_config(
        page_title="سیستم مدیریت فروش",
        page_icon="🏪",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("🏪 سیستم مدیریت فروش و مشتریان")
    
    # Initialize managers
    customer_manager, activity_tracker, reports_manager, excel_importer, sales_manager = init_managers()
    
    # Sidebar navigation
    st.sidebar.title("منوی اصلی")
    page = st.sidebar.selectbox(
        "انتخاب صفحه",
        ["داشبورد", "مدیریت مشتریان", "گزارش فروش", "تحلیل‌ها", "بارگذاری داده", "تنظیمات"]
    )
    
    if page == "داشبورد":
        show_dashboard(customer_manager, activity_tracker, reports_manager)
    elif page == "مدیریت مشتریان":
        show_customer_management(customer_manager)
    elif page == "گزارش فروش":
        show_sales_reports(sales_manager)
    elif page == "تحلیل‌ها":
        show_reports(reports_manager)
    elif page == "بارگذاری داده":
        show_data_import(excel_importer, sales_manager)
    elif page == "تنظیمات":
        show_settings(customer_manager)

def show_dashboard(customer_manager, activity_tracker, reports_manager):
    st.header("📊 داشبورد")
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    total_customers = customer_manager.get_total_customers()
    active_customers = customer_manager.get_active_customers()
    recent_activities = activity_tracker.get_recent_activities_count(7)
    total_activities = activity_tracker.get_total_activities()
    
    with col1:
        st.metric("کل مشتریان", total_customers)
    with col2:
        st.metric("مشتریان فعال", active_customers)
    with col3:
        st.metric("فعالیت‌های اخیر (۷ روز)", recent_activities)
    with col4:
        st.metric("کل فعالیت‌ها", total_activities)
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("توزیع وضعیت مشتریان")
        status_data = customer_manager.get_customer_status_distribution()
        if not status_data.empty:
            st.bar_chart(status_data.set_index('status')['count'])
        else:
            st.info("داده مشتری موجود نیست")
    
    with col2:
        st.subheader("فعالیت‌های ۳۰ روز اخیر")
        activity_data = activity_tracker.get_activities_by_date(30)
        if not activity_data.empty:
            st.line_chart(activity_data.set_index('date')['count'])
        else:
            st.info("داده فعالیت موجود نیست")
    
    # Recent customers
    st.subheader("مشتریان جدید")
    recent_customers = customer_manager.get_recent_customers(5)
    if not recent_customers.empty:
        st.dataframe(recent_customers, use_container_width=True)
    else:
        st.info("مشتری جدیدی یافت نشد")

def show_customer_management(customer_manager):
    st.header("👥 مدیریت مشتریان")
    
    tab1, tab2, tab3 = st.tabs(["مشاهده مشتریان", "افزودن مشتری", "ویرایش مشتری"])
    
    with tab1:
        st.subheader("لیست مشتریان")
        
        # Search and filter
        col1, col2, col3 = st.columns(3)
        with col1:
            search_term = st.text_input("جستجو مشتریان", placeholder="نام، ایمیل یا تلفن")
        with col2:
            status_filter = st.selectbox("فیلتر بر اساس وضعیت", ["همه", "فعال", "غیرفعال", "احتمالی"])
        with col3:
            sort_by = st.selectbox("مرتب سازی بر اساس", ["نام", "تاریخ ایجاد", "آخرین فعالیت"])
        
        # Get customers
        customers = customer_manager.search_customers(search_term, status_filter, sort_by)
        
        if not customers.empty:
            # Display customers
            for idx, customer in customers.iterrows():
                with st.expander(f"{customer['first_name']} {customer['last_name']} - {customer['email']}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**تلفن:** {customer['phone']}")
                        st.write(f"**وضعیت:** {customer['status']}")
                        st.write(f"**ایجاد شده:** {customer['created_at']}")
                    with col2:
                        st.write(f"**شرکت:** {customer['company'] or 'ندارد'}")
                        st.write(f"**آخرین فعالیت:** {customer['last_activity'] or 'هیچ'}")
                        if st.button(f"حذف", key=f"del_{customer['id']}"):
                            if customer_manager.delete_customer(customer['id']):
                                st.success("مشتری با موفقیت حذف شد!")
                                st.rerun()
        else:
            st.info("مشتری‌ای یافت نشد")
    
    with tab2:
        st.subheader("افزودن مشتری جدید")
        
        with st.form("add_customer"):
            col1, col2 = st.columns(2)
            with col1:
                first_name = st.text_input("نام*", max_chars=50)
                last_name = st.text_input("نام خانوادگی*", max_chars=50)
                email = st.text_input("ایمیل*")
                phone = st.text_input("تلفن")
            with col2:
                company = st.text_input("شرکت")
                status = st.selectbox("وضعیت", ["احتمالی", "فعال", "غیرفعال"])
                address = st.text_area("آدرس")
                notes = st.text_area("یادداشت‌ها")
            
            submitted = st.form_submit_button("افزودن مشتری")
            
            if submitted:
                # Validate required fields
                if not first_name or not last_name or not email:
                    st.error("لطفاً همه فیلدهای الزامی را پر کنید (مشخص شده با *)")
                elif not validate_email(email):
                    st.error("لطفاً یک آدرس ایمیل معتبر وارد کنید")
                else:
                    # Format phone number
                    formatted_phone = format_phone_number(phone) if phone else None
                    
                    customer_data = {
                        'first_name': first_name,
                        'last_name': last_name,
                        'email': email,
                        'phone': formatted_phone,
                        'company': company,
                        'address': address,
                        'status': status,
                        'notes': notes
                    }
                    
                    if customer_manager.add_customer(customer_data):
                        st.success("مشتری با موفقیت اضافه شد!")
                        st.rerun()
                    else:
                        st.error("افزودن مشتری ناموفق. ممکن است ایمیل قبلاً موجود باشد.")
    
    with tab3:
        st.subheader("Edit Customer")
        
        # Select customer to edit
        customers = customer_manager.get_all_customers()
        if not customers.empty:
            customer_options = {f"{row['first_name']} {row['last_name']} ({row['email']})": row['id'] 
                              for idx, row in customers.iterrows()}
            
            selected_customer = st.selectbox("Select customer to edit", list(customer_options.keys()))
            
            if selected_customer:
                customer_id = customer_options[selected_customer]
                customer = customer_manager.get_customer_by_id(customer_id)
                
                if customer:
                    with st.form("edit_customer"):
                        col1, col2 = st.columns(2)
                        with col1:
                            first_name = st.text_input("First Name*", value=customer['first_name'])
                            last_name = st.text_input("Last Name*", value=customer['last_name'])
                            email = st.text_input("Email*", value=customer['email'])
                            phone = st.text_input("Phone", value=customer['phone'] or "")
                        with col2:
                            company = st.text_input("Company", value=customer['company'] or "")
                            status = st.selectbox("Status", ["Prospect", "Active", "Inactive"], 
                                                index=["Prospect", "Active", "Inactive"].index(customer['status']))
                            address = st.text_area("Address", value=customer['address'] or "")
                            notes = st.text_area("Notes", value=customer['notes'] or "")
                        
                        submitted = st.form_submit_button("Update Customer")
                        
                        if submitted:
                            if not first_name or not last_name or not email:
                                st.error("Please fill in all required fields (marked with *)")
                            elif not validate_email(email):
                                st.error("Please enter a valid email address")
                            else:
                                formatted_phone = format_phone_number(phone) if phone else None
                                
                                customer_data = {
                                    'first_name': first_name,
                                    'last_name': last_name,
                                    'email': email,
                                    'phone': formatted_phone,
                                    'company': company,
                                    'address': address,
                                    'status': status,
                                    'notes': notes
                                }
                                
                                if customer_manager.update_customer(customer_id, customer_data):
                                    st.success("Customer updated successfully!")
                                    st.rerun()
                                else:
                                    st.error("Failed to update customer")
        else:
            st.info("No customers available to edit")

def show_activity_tracking(activity_tracker, customer_manager):
    st.header("📝 Activity Tracking")
    
    tab1, tab2 = st.tabs(["View Activities", "Add Activity"])
    
    with tab1:
        st.subheader("Activity History")
        
        # Filters
        col1, col2, col3 = st.columns(3)
        with col1:
            customer_filter = st.selectbox("Filter by customer", ["All"] + 
                                         [f"{row['first_name']} {row['last_name']}" 
                                          for idx, row in customer_manager.get_all_customers().iterrows()])
        with col2:
            activity_type = st.selectbox("Activity type", ["All", "Call", "Email", "Meeting", "Note", "Task"])
        with col3:
            days_back = st.number_input("Days back", min_value=1, max_value=365, value=30)
        
        # Get activities
        activities = activity_tracker.get_filtered_activities(customer_filter, activity_type, days_back)
        
        if not activities.empty:
            for idx, activity in activities.iterrows():
                with st.expander(f"{activity['activity_type']} - {activity['customer_name']} ({activity['created_at']})"):
                    st.write(f"**Subject:** {activity['subject']}")
                    st.write(f"**Description:** {activity['description'] or 'No description'}")
                    st.write(f"**Created:** {activity['created_at']}")
                    if st.button(f"Delete Activity", key=f"del_act_{activity['id']}"):
                        if activity_tracker.delete_activity(activity['id']):
                            st.success("Activity deleted successfully!")
                            st.rerun()
        else:
            st.info("No activities found")
    
    with tab2:
        st.subheader("Add New Activity")
        
        customers = customer_manager.get_all_customers()
        if not customers.empty:
            with st.form("add_activity"):
                # Customer selection
                customer_options = {f"{row['first_name']} {row['last_name']} ({row['email']})": row['id'] 
                                  for idx, row in customers.iterrows()}
                selected_customer = st.selectbox("Select Customer*", list(customer_options.keys()))
                
                # Activity details
                col1, col2 = st.columns(2)
                with col1:
                    activity_type = st.selectbox("Activity Type*", ["Call", "Email", "Meeting", "Note", "Task"])
                    subject = st.text_input("Subject*", max_chars=100)
                with col2:
                    activity_date = st.date_input("Date", value=datetime.now().date())
                    activity_time = st.time_input("Time", value=datetime.now().time())
                
                description = st.text_area("Description")
                
                submitted = st.form_submit_button("Add Activity")
                
                if submitted:
                    if not selected_customer or not activity_type or not subject:
                        st.error("Please fill in all required fields (marked with *)")
                    else:
                        customer_id = customer_options[selected_customer]
                        activity_datetime = datetime.combine(activity_date, activity_time)
                        
                        activity_data = {
                            'customer_id': customer_id,
                            'activity_type': activity_type,
                            'subject': subject,
                            'description': description,
                            'activity_date': activity_datetime
                        }
                        
                        if activity_tracker.add_activity(activity_data):
                            st.success("Activity added successfully!")
                            st.rerun()
                        else:
                            st.error("Failed to add activity")
        else:
            st.info("No customers available. Please add customers first.")

def show_reports(reports_manager):
    st.header("📊 Reports & Analytics")
    
    tab1, tab2, tab3 = st.tabs(["Customer Reports", "Activity Reports", "Export Data"])
    
    with tab1:
        st.subheader("Customer Analytics")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Customer Status Distribution**")
            status_chart = reports_manager.get_customer_status_chart()
            if status_chart:
                st.plotly_chart(status_chart, use_container_width=True)
            else:
                st.info("No customer data available")
        
        with col2:
            st.write("**Customers Added Over Time**")
            growth_chart = reports_manager.get_customer_growth_chart()
            if growth_chart:
                st.plotly_chart(growth_chart, use_container_width=True)
            else:
                st.info("No customer growth data available")
        
        # Customer summary table
        st.subheader("Customer Summary")
        customer_summary = reports_manager.get_customer_summary()
        if not customer_summary.empty:
            st.dataframe(customer_summary, use_container_width=True)
        else:
            st.info("No customer summary available")
    
    with tab2:
        st.subheader("Activity Analytics")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Activity Types Distribution**")
            activity_chart = reports_manager.get_activity_type_chart()
            if activity_chart:
                st.plotly_chart(activity_chart, use_container_width=True)
            else:
                st.info("No activity data available")
        
        with col2:
            st.write("**Activity Timeline (Last 30 Days)**")
            timeline_chart = reports_manager.get_activity_timeline_chart()
            if timeline_chart:
                st.plotly_chart(timeline_chart, use_container_width=True)
            else:
                st.info("No activity timeline data available")
    
    with tab3:
        st.subheader("Export Data")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("Export Customers to Excel"):
                excel_data = reports_manager.export_customers_to_excel()
                if excel_data:
                    st.download_button(
                        label="Download Customers Excel",
                        data=excel_data,
                        file_name=f"customers_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
                else:
                    st.error("Failed to export customers")
        
        with col2:
            if st.button("Export Activities to Excel"):
                excel_data = reports_manager.export_activities_to_excel()
                if excel_data:
                    st.download_button(
                        label="Download Activities Excel",
                        data=excel_data,
                        file_name=f"activities_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
                else:
                    st.error("Failed to export activities")

def show_data_import(excel_importer):
    st.header("📥 Data Import")
    
    st.subheader("Import Customers from Excel")
    st.info("Upload an Excel file containing customer data. The system will automatically map columns and import the data.")
    
    uploaded_file = st.file_uploader("Choose Excel file", type=['xlsx', 'xls'])
    
    if uploaded_file is not None:
        # Preview the data
        try:
            df = pd.read_excel(uploaded_file)
            st.subheader("Data Preview")
            st.dataframe(df.head(), use_container_width=True)
            
            # Column mapping
            st.subheader("Column Mapping")
            st.write("Map your Excel columns to CRM fields:")
            
            col1, col2 = st.columns(2)
            
            available_columns = list(df.columns)
            
            with col1:
                first_name_col = st.selectbox("First Name", [""] + available_columns)
                last_name_col = st.selectbox("Last Name", [""] + available_columns)
                email_col = st.selectbox("Email", [""] + available_columns)
                phone_col = st.selectbox("Phone", [""] + available_columns)
            
            with col2:
                company_col = st.selectbox("Company", [""] + available_columns)
                address_col = st.selectbox("Address", [""] + available_columns)
                status_col = st.selectbox("Status", [""] + available_columns)
                notes_col = st.selectbox("Notes", [""] + available_columns)
            
            # Import settings
            st.subheader("Import Settings")
            col1, col2 = st.columns(2)
            
            with col1:
                skip_duplicates = st.checkbox("Skip duplicate emails", value=True)
                update_existing = st.checkbox("Update existing customers", value=False)
            
            with col2:
                default_status = st.selectbox("Default status for new customers", 
                                            ["Prospect", "Active", "Inactive"])
            
            # Import button
            if st.button("Import Data"):
                if not first_name_col or not last_name_col or not email_col:
                    st.error("Please map at least First Name, Last Name, and Email columns")
                else:
                    mapping = {
                        'first_name': first_name_col,
                        'last_name': last_name_col,
                        'email': email_col,
                        'phone': phone_col,
                        'company': company_col,
                        'address': address_col,
                        'status': status_col,
                        'notes': notes_col
                    }
                    
                    settings = {
                        'skip_duplicates': skip_duplicates,
                        'update_existing': update_existing,
                        'default_status': default_status
                    }
                    
                    with st.spinner("Importing data..."):
                        result = excel_importer.import_customers(df, mapping, settings)
                    
                    if result['success']:
                        st.success(f"Import completed! {result['imported']} customers imported, {result['updated']} updated, {result['skipped']} skipped.")
                        if result['errors']:
                            st.warning(f"{len(result['errors'])} errors occurred during import")
                            with st.expander("View Errors"):
                                for error in result['errors']:
                                    st.write(f"Row {error['row']}: {error['message']}")
                    else:
                        st.error(f"Import failed: {result['message']}")
        
        except Exception as e:
            st.error(f"Error reading Excel file: {str(e)}")

def show_settings(customer_manager):
    st.header("⚙️ Settings")
    
    tab1, tab2 = st.tabs(["Database Management", "Backup & Restore"])
    
    with tab1:
        st.subheader("Database Statistics")
        
        col1, col2 = st.columns(2)
        with col1:
            total_customers = customer_manager.get_total_customers()
            st.metric("Total Customers", total_customers)
        with col2:
            db_size = customer_manager.get_database_size()
            st.metric("Database Size", f"{db_size:.2f} MB")
        
        st.subheader("Data Management")
        
        if st.button("Clear All Data", type="secondary"):
            if st.session_state.get('confirm_clear', False):
                if customer_manager.clear_all_data():
                    st.success("All data cleared successfully!")
                    st.session_state.confirm_clear = False
                    st.rerun()
                else:
                    st.error("Failed to clear data")
            else:
                st.session_state.confirm_clear = True
                st.warning("Click again to confirm clearing all data. This action cannot be undone!")
    
    with tab2:
        st.subheader("Backup Database")
        
        if st.button("Create Backup"):
            backup_data = customer_manager.create_backup()
            if backup_data:
                st.download_button(
                    label="Download Backup",
                    data=backup_data,
                    file_name=f"crm_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql",
                    mime="application/sql"
                )
            else:
                st.error("Failed to create backup")
        
        st.subheader("Restore Database")
        st.warning("Restoring will replace all existing data!")
        
        backup_file = st.file_uploader("Upload backup file", type=['sql'])
        
        if backup_file is not None:
            if st.button("Restore Database"):
                try:
                    backup_content = backup_file.read().decode('utf-8')
                    if customer_manager.restore_backup(backup_content):
                        st.success("Database restored successfully!")
                        st.rerun()
                    else:
                        st.error("Failed to restore database")
                except Exception as e:
                    st.error(f"Error restoring backup: {str(e)}")

def show_sales_reports(sales_manager):
    st.header("📊 گزارش فروش")
    
    # خلاصه فروش
    summary = sales_manager.get_sales_summary()
    
    if summary:
        st.subheader("📈 خلاصه فروش")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("کل فاکتورها", summary.get('total_invoices', 0))
        with col2:
            st.metric("کل مشتریان", summary.get('total_customers', 0))
        with col3:
            st.metric("کل محصولات", summary.get('total_products', 0))
        with col4:
            net_sales = summary.get('total_net_sales', 0)
            st.metric("فروش خالص", f"{net_sales:,.0f} تومان")
    
    tab1, tab2, tab3 = st.tabs(["برترین مشتریان", "محصولات پرفروش", "فروش بر اساس تاریخ"])
    
    with tab1:
        st.subheader("🏆 برترین مشتریان")
        top_customers = sales_manager.get_top_customers(10)
        if not top_customers.empty:
            # فرمت کردن مبالغ
            top_customers['total_sales'] = top_customers['total_sales'].apply(lambda x: f"{x:,.0f} تومان")
            top_customers['avg_invoice_amount'] = top_customers['avg_invoice_amount'].apply(lambda x: f"{x:,.0f} تومان")
            
            # تغییر نام ستون‌ها
            top_customers.columns = ['نام مشتری', 'تعداد فاکتور', 'کل فروش', 'میانگین فاکتور']
            st.dataframe(top_customers, use_container_width=True)
        else:
            st.info("هیچ داده فروشی موجود نیست")
    
    with tab2:
        st.subheader("🏅 محصولات پرفروش")
        top_products = sales_manager.get_top_products(10)
        if not top_products.empty:
            # فرمت کردن مبالغ
            top_products['total_sales'] = top_products['total_sales'].apply(lambda x: f"{x:,.0f} تومان")
            
            # تغییر نام ستون‌ها  
            top_products.columns = ['نام محصول', 'تعداد فروش', 'کل تعداد', 'کل فروش']
            st.dataframe(top_products, use_container_width=True)
        else:
            st.info("هیچ داده محصولی موجود نیست")
    
    with tab3:
        st.subheader("📅 فروش بر اساس تاریخ")
        sales_by_date = sales_manager.get_sales_by_date()
        if not sales_by_date.empty:
            # نمودار فروش روزانه
            st.bar_chart(sales_by_date.set_index('invoice_date')['daily_sales'])
            
            # جدول تفصیلی
            sales_by_date['daily_sales'] = sales_by_date['daily_sales'].apply(lambda x: f"{x:,.0f} تومان")
            sales_by_date.columns = ['تاریخ', 'تعداد فاکتور', 'فروش روزانه']
            st.dataframe(sales_by_date, use_container_width=True)
        else:
            st.info("هیچ داده فروشی موجود نیست")

def show_data_import(excel_importer, sales_manager):
    st.header("📁 بارگذاری داده‌ها")
    
    tab1, tab2 = st.tabs(["بارگذاری فایل فروش", "بارگذاری مشتریان"])
    
    with tab1:
        st.subheader("📈 بارگذاری فایل فروش")
        st.info("فایل اکسل حاوی داده‌های فروش را آپلود کنید.")
        
        uploaded_file = st.file_uploader("فایل اکسل را انتخاب کنید", type=['xlsx', 'xls'])
        
        if uploaded_file is not None:
            # ذخیره فایل به طور موقت
            temp_path = f"temp_sales_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            # پیش‌نمایش داده‌ها
            try:
                df = pd.read_excel(temp_path)
                st.subheader("🔍 پیش‌نمایش داده‌ها")
                st.write(f"تعداد ردیف‌ها: {len(df)}")
                st.dataframe(df.head(10), use_container_width=True)
                
                if st.button("📥 وارد کردن داده‌ها", type="primary"):
                    with st.spinner("در حال وارد کردن داده‌ها..."):
                        result = sales_manager.import_excel_data(temp_path)
                    
                    if result['success']:
                        st.success(f"داده‌ها با موفقیت وارد شدند!")
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("مشتریان", result['customers_imported'])
                        with col2:
                            st.metric("محصولات", result['products_imported'])
                        with col3:
                            st.metric("فاکتورها", result['invoices_imported'])
                        
                        # پاک کردن فایل موقت
                        import os
                        if os.path.exists(temp_path):
                            os.remove(temp_path)
                        
                        st.rerun()
                    else:
                        st.error(f"خطا در وارد کردن داده‌ها: {result['message']}")
            
            except Exception as e:
                st.error(f"خطا در خواندن فایل: {str(e)}")
    
    with tab2:
        st.subheader("👥 بارگذاری مشتریان")
        st.info("فایل اکسل حاوی اطلاعات مشتریان را آپلود کنید.")
        
        # کد قبلی برای وارد کردن مشتریان (نگه داری همه کد قبلی)
        # ...
        st.info("این بخش برای وارد کردن مشتریان جداگانه می‌باشد.")

if __name__ == "__main__":
    main()
