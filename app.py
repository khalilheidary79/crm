import streamlit as st
import pandas as pd
from datetime import datetime
import os
import unicodedata

# Import custom modules from the managers directory
from managers.database import Database
from managers.customer_manager import CustomerManager
from managers.activity_tracker import ActivityTracker
from managers.reports import ReportsManager
from managers.excel_importer import ExcelImporter
from managers.sales_manager import SalesManager

from utils import format_phone_number, validate_email

def normalize_column_name(name):
    """Normalizes a column name by removing spaces, zero-width non-joiners,
    and converting Persian 'ک' and 'ی' to their Arabic forms for consistency."""
    name = str(name).strip()
    name = name.replace('\u200c', '').replace('\u202a', '').replace(' ', '')
    name = unicodedata.normalize('NFKC', name)
    name = name.replace('ی', 'ي').replace('ک', 'ك')
    return name

# Initialize database
@st.cache_resource
def init_database():
    return Database("crm_database.db")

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

def show_data_import(excel_importer, sales_manager, customer_manager):
    st.header("📁 بارگذاری داده‌ها")
    
    sales_tab, customer_tab = st.tabs(["📈 بارگذاری فایل فروش", "👥 بارگذاری مشتریان"])

    # -------------------- تب فروش --------------------
    with sales_tab:
        st.subheader("📈 بارگذاری فایل فروش")
        st.info("فایل اکسل حاوی داده‌های فروش را آپلود کنید.")

        uploaded_file = st.file_uploader("فایل اکسل فروش را انتخاب کنید", type=['xlsx', 'xls'], key="sales_upload")

        if uploaded_file is not None:
            temp_path = f"temp_sales_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            try:
                df = pd.read_excel(temp_path)
                
                original_columns = df.columns.tolist()
                st.subheader("🔍 پیش‌نمایش داده‌های فروش")
                st.write(f"تعداد ردیف‌ها: {len(df)}")
                st.write("**نام ستون‌های اصلی در فایل شما:**", original_columns)

                # Define a mapping from your file's columns to the required columns
                column_mapping = {
                    'TedadFactor': 'تاريخفاكتور',
                    'تعدادفروش': 'تعداد',
                    'في‌ناخالص': 'قيمت',
                    'كدمشتري': 'كدمشتري',
                    'نام‌كالا': 'نامكالا',
                }
                
                # Check for required columns and rename them if they exist
                renamed_df = pd.DataFrame()
                for original_col, required_col in column_mapping.items():
                    if original_col in df.columns:
                        renamed_df[required_col] = df[original_col]
                    else:
                        st.error(f"**خطا:** ستون `{original_col}` در فایل شما یافت نشد. لطفاً نام ستون‌ها را بررسی کنید.")
                        os.remove(temp_path)
                        return

                st.write("**نام ستون‌ها پس از استانداردسازی و تغییر نام:**", renamed_df.columns.tolist())
                st.dataframe(renamed_df.head(10), use_container_width=True)

                if st.button("📥 وارد کردن داده‌های فروش", type="primary"):
                    with st.spinner("در حال وارد کردن داده‌ها..."):
                        # Use the renamed DataFrame for import
                        # Note: The import_excel_data method in SalesManager might need to be updated to accept a DataFrame
                        # If it only accepts a path, you need to save the renamed_df to a new excel file and pass that path.
                        # For now, we will assume it can handle the dataframe.
                        result = sales_manager.import_excel_data(renamed_df)
                        
                    if result.get('success'):
                        st.success("داده‌ها با موفقیت وارد شدند!")
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("مشتریان", result.get('customers_imported', 0))
                        with col2:
                            st.metric("محصولات", result.get('products_imported', 0))
                        with col3:
                            st.metric("فاکتورها", result.get('invoices_imported', 0))
                        os.remove(temp_path)
                        st.rerun()
                    else:
                        st.error(f"خطا در وارد کردن داده‌ها: {result.get('message', 'نامشخص')}")
            except Exception as e:
                st.error(f"**خطا در خواندن فایل فروش:** {str(e)}")

    # -------------------- تب مشتریان --------------------
    with customer_tab:
        st.subheader("👥 بارگذاری مشتریان")
        st.info("فایل اکسل حاوی اطلاعات مشتریان را آپلود کنید.")

        uploaded_customer_file = st.file_uploader("فایل اکسل مشتریان را انتخاب کنید", type=['xlsx', 'xls'], key="customer_upload")

        if uploaded_customer_file is not None:
            temp_customer_path = f"temp_customers_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            with open(temp_customer_path, "wb") as f:
                f.write(uploaded_customer_file.getbuffer())

            try:
                df_customers = pd.read_excel(temp_customer_path)
                
                original_columns = df_customers.columns.tolist()
                st.subheader("🔍 پیش‌نمایش مشتریان")
                st.write(f"تعداد ردیف‌ها: {len(df_customers)}")
                st.write("**نام ستون‌های اصلی در فایل شما:**", original_columns)

                # Normalize column names in the DataFrame for mapping
                normalized_map = {normalize_column_name(col): col for col in original_columns}

                # Check for required columns after normalization
                required_customer_columns = ['كدمشتري', 'ناممشتري']
                
                if not all(col in normalized_map for col in required_customer_columns):
                    missing_cols = [col for col in required_customer_columns if col not in normalized_map]
                    st.error(f"**خطا:** ستون‌های زیر در فایل مشتریان یافت نشدند: {', '.join(missing_cols)}")
                    st.warning("لطفاً از املای صحیح و کامل ستون‌ها مطمئن شوید.")
                    os.remove(temp_customer_path)
                    return
                else:
                    df_customers.rename(columns={
                        normalized_map['كدمشتري']: 'كدمشتري',
                        normalized_map['ناممشتري']: 'نام مشتری'
                    }, inplace=True)
                    
                    st.write("**نام ستون‌ها پس از استانداردسازی و تغییر نام:**", df_customers.columns.tolist())
                    st.dataframe(df_customers.head(10), use_container_width=True)
                    
                    if st.button("📥 وارد کردن مشتریان", type="primary"):
                        with st.spinner("در حال وارد کردن مشتریان..."):
                            customers_data = df_customers[['كدمشتري', 'نام مشتری']].drop_duplicates().to_dict(orient='records')
                            result = customer_manager.import_customer_batch(customers_data)

                        if result.get('success'):
                            st.success("مشتریان با موفقیت وارد شدند!")
                            st.metric("مشتریان ثبت‌شده", result.get('imported', 0))
                            if result.get('updated', 0) > 0:
                                st.metric("مشتریان به‌روزرسانی‌شده", result.get('updated', 0))
                            if result.get('errors'):
                                st.warning(f"{len(result['errors'])} خطا در برخی ردیف‌ها رخ داده است.")
                            os.remove(temp_customer_path)
                            st.rerun()
                        else:
                            st.error(f"خطا در وارد کردن مشتریان: {result.get('message', 'نامشخص')}")
            except Exception as e:
                st.error(f"خطا در خواندن فایل مشتریان: {str(e)}")

# Functions for other pages (Dashboard, Customer Management, etc.)
def show_dashboard(customer_manager, activity_tracker, reports_manager):
    st.header("📊 داشبورد")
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
        col1, col2, col3 = st.columns(3)
        with col1:
            search_term = st.text_input("جستجو مشتریان", placeholder="نام، ایمیل یا تلفن")
        with col2:
            status_filter = st.selectbox("فیلتر بر اساس وضعیت", ["همه", "فعال", "غیرفعال", "احتمالی"])
        with col3:
            sort_by = st.selectbox("مرتب سازی بر اساس", ["نام", "تاریخ ایجاد", "آخرین فعالیت"])
        customers = customer_manager.search_customers(search_term, status_filter, sort_by)
        if not customers.empty:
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
                if not first_name or not last_name or not email:
                    st.error("لطفاً همه فیلدهای الزامی را پر کنید (مشخص شده با *)")
                elif not validate_email(email):
                    st.error("لطفاً یک آدرس ایمیل معتبر وارد کنید")
                else:
                    formatted_phone = format_phone_number(phone) if phone else None
                    customer_data = {'first_name': first_name, 'last_name': last_name, 'email': email, 'phone': formatted_phone, 'company': company, 'address': address, 'status': status, 'notes': notes}
                    if customer_manager.add_customer(customer_data):
                        st.success("مشتری با موفقیت اضافه شد!")
                        st.rerun()
                    else:
                        st.error("افزودن مشتری ناموفق. ممکن است ایمیل قبلاً موجود باشد.")
    with tab3:
        st.subheader("ویرایش مشتری")
        customers = customer_manager.get_all_customers()
        if not customers.empty:
            customer_options = {f"{row['first_name']} {row['last_name']} ({row['email']})": row['id'] for idx, row in customers.iterrows()}
            selected_customer = st.selectbox("مشتری مورد نظر برای ویرایش را انتخاب کنید", list(customer_options.keys()))
            if selected_customer:
                customer_id = customer_options[selected_customer]
                customer = customer_manager.get_customer_by_id(customer_id)
                if customer:
                    with st.form("edit_customer"):
                        col1, col2 = st.columns(2)
                        with col1:
                            first_name = st.text_input("نام*", value=customer['first_name'])
                            last_name = st.text_input("نام خانوادگی*", value=customer['last_name'])
                            email = st.text_input("ایمیل*", value=customer['email'])
                            phone = st.text_input("تلفن", value=customer['phone'] or "")
                        with col2:
                            company = st.text_input("شرکت", value=customer['company'] or "")
                            status = st.selectbox("وضعیت", ["احتمالی", "فعال", "غیرفعال"], index=["احتمالی", "فعال", "غیرفعال"].index(customer['status']))
                            address = st.text_area("آدرس", value=customer['address'] or "")
                            notes = st.text_area("یادداشت‌ها", value=customer['notes'] or "")
                        submitted = st.form_submit_button("به روز رسانی مشتری")
                        if submitted:
                            if not first_name or not last_name or not email:
                                st.error("لطفاً همه فیلدهای الزامی را پر کنید (مشخص شده با *)")
                            elif not validate_email(email):
                                st.error("لطفاً یک آدرس ایمیل معتبر وارد کنید")
                            else:
                                formatted_phone = format_phone_number(phone) if phone else None
                                customer_data = {'first_name': first_name, 'last_name': last_name, 'email': email, 'phone': formatted_phone, 'company': company, 'address': address, 'status': status, 'notes': notes}
                                if customer_manager.update_customer(customer_id, customer_data):
                                    st.success("مشتری با موفقیت به روز رسانی شد!")
                                    st.rerun()
                                else:
                                    st.error("به روز رسانی مشتری ناموفق بود")
        else:
            st.info("مشتری برای ویرایش موجود نیست")
            
def show_sales_reports(sales_manager):
    st.header("📊 گزارش فروش")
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
            top_customers['total_sales'] = top_customers['total_sales'].apply(lambda x: f"{x:,.0f} تومان")
            top_customers['avg_invoice_amount'] = top_customers['avg_invoice_amount'].apply(lambda x: f"{x:,.0f} تومان")
            top_customers.columns = ['نام مشتری', 'تعداد فاکتور', 'کل فروش', 'میانگین فاکتور']
            st.dataframe(top_customers, use_container_width=True)
        else:
            st.info("هیچ داده فروشی موجود نیست")
    with tab2:
        st.subheader("🏅 محصولات پرفروش")
        top_products = sales_manager.get_top_products(10)
        if not top_products.empty:
            top_products['total_sales'] = top_products['total_sales'].apply(lambda x: f"{x:,.0f} تومان")
            top_products.columns = ['نام محصول', 'تعداد فروش', 'کل تعداد', 'کل فروش']
            st.dataframe(top_products, use_container_width=True)
        else:
            st.info("هیچ داده محصولی موجود نیست")
    with tab3:
        st.subheader("📅 فروش بر اساس تاریخ")
        sales_by_date = sales_manager.get_sales_by_date()
        if not sales_by_date.empty:
            st.bar_chart(sales_by_date.set_index('invoice_date')['daily_sales'])
            sales_by_date['daily_sales'] = sales_by_date['daily_sales'].apply(lambda x: f"{x:,.0f} تومان")
            sales_by_date.columns = ['تاریخ', 'تعداد فاکتور', 'فروش روزانه']
            st.dataframe(sales_by_date, use_container_width=True)
        else:
            st.info("هیچ داده فروشی موجود نیست")
            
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

def main():
    st.set_page_config(
        page_title="سیستم مدیریت فروش",
        page_icon="🏪",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("🏪 سیستم مدیریت فروش و مشتریان")
    
    customer_manager, activity_tracker, reports_manager, excel_importer, sales_manager = init_managers()
    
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
        show_data_import(excel_importer, sales_manager, customer_manager)
    elif page == "تنظیمات":
        show_settings(customer_manager)

if __name__ == "__main__":
    main()