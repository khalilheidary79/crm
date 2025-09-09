import pandas as pd
from datetime import datetime
import logging
import re
from utils import validate_email, format_phone_number

class ExcelImporter:
    def __init__(self, database):
        self.db = database
    
    def import_customers(self, df, column_mapping, settings):
        """Import customers from DataFrame"""
        try:
            imported = 0
            updated = 0
            skipped = 0
            errors = []
            
            # Clean and prepare data
            processed_df = self._prepare_dataframe(df, column_mapping)
            
            for idx, row in processed_df.iterrows():
                try:
                    # Validate required fields
                    if not self._validate_row(row, idx + 2, errors):  # +2 for Excel row numbering
                        continue
                    
                    # Prepare customer data
                    customer_data = self._prepare_customer_data(row, settings)
                    
                    # Check if customer exists
                    existing_query = "SELECT id FROM customers WHERE email = ?"
                    existing = self.db.execute_query(existing_query, (customer_data['email'],))
                    
                    if existing:
                        if settings.get('update_existing', False):
                            # Update existing customer
                            update_query = '''
                                UPDATE customers 
                                SET first_name = ?, last_name = ?, phone = ?, 
                                    company = ?, address = ?, status = ?, notes = ?, 
                                    updated_at = CURRENT_TIMESTAMP
                                WHERE email = ?
                            '''
                            params = (
                                customer_data['first_name'],
                                customer_data['last_name'],
                                customer_data.get('phone'),
                                customer_data.get('company'),
                                customer_data.get('address'),
                                customer_data.get('status', settings.get('default_status', 'Prospect')),
                                customer_data.get('notes'),
                                customer_data['email']
                            )
                            
                            if self.db.execute_update(update_query, params):
                                updated += 1
                            else:
                                errors.append({'row': idx + 2, 'message': 'Failed to update customer'})
                        else:
                            skipped += 1
                    else:
                        # Insert new customer
                        insert_query = '''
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
                            customer_data.get('status', settings.get('default_status', 'Prospect')),
                            customer_data.get('notes')
                        )
                        
                        if self.db.execute_insert(insert_query, params):
                            imported += 1
                        else:
                            errors.append({'row': idx + 2, 'message': 'Failed to insert customer'})
                
                except Exception as e:
                    errors.append({'row': idx + 2, 'message': str(e)})
                    continue
            
            return {
                'success': True,
                'imported': imported,
                'updated': updated,
                'skipped': skipped,
                'errors': errors
            }
        
        except Exception as e:
            logging.error(f"Error in import_customers: {e}")
            return {
                'success': False,
                'message': str(e)
            }
    
    def _prepare_dataframe(self, df, column_mapping):
        """Prepare DataFrame with mapped columns"""
        try:
            # Create new DataFrame with mapped columns
            processed_data = {}
            
            for crm_field, excel_column in column_mapping.items():
                if excel_column and excel_column in df.columns:
                    processed_data[crm_field] = df[excel_column]
                else:
                    processed_data[crm_field] = None
            
            processed_df = pd.DataFrame(processed_data)
            
            # Clean data
            for column in processed_df.columns:
                if processed_df[column].dtype == 'object':
                    processed_df[column] = processed_df[column].astype(str).str.strip()
                    processed_df[column] = processed_df[column].replace(['nan', 'None', ''], None)
            
            return processed_df
        
        except Exception as e:
            logging.error(f"Error preparing DataFrame: {e}")
            raise
    
    def _validate_row(self, row, row_number, errors):
        """Validate row data"""
        try:
            # Check required fields
            if pd.isna(row['first_name']) or not row['first_name']:
                errors.append({'row': row_number, 'message': 'First name is required'})
                return False
            
            if pd.isna(row['last_name']) or not row['last_name']:
                errors.append({'row': row_number, 'message': 'Last name is required'})
                return False
            
            if pd.isna(row['email']) or not row['email']:
                errors.append({'row': row_number, 'message': 'Email is required'})
                return False
            
            # Validate email format
            if not validate_email(row['email']):
                errors.append({'row': row_number, 'message': 'Invalid email format'})
                return False
            
            return True
        
        except Exception as e:
            errors.append({'row': row_number, 'message': f'Validation error: {str(e)}'})
            return False
    
    def _prepare_customer_data(self, row, settings):
        """Prepare customer data dictionary"""
        try:
            customer_data = {
                'first_name': str(row['first_name']).strip() if not pd.isna(row['first_name']) else '',
                'last_name': str(row['last_name']).strip() if not pd.isna(row['last_name']) else '',
                'email': str(row['email']).strip().lower() if not pd.isna(row['email']) else '',
            }
            
            # Optional fields
            if not pd.isna(row['phone']) and row['phone']:
                customer_data['phone'] = format_phone_number(str(row['phone']))
            
            if not pd.isna(row['company']) and row['company']:
                customer_data['company'] = str(row['company']).strip()
            
            if not pd.isna(row['address']) and row['address']:
                customer_data['address'] = str(row['address']).strip()
            
            if not pd.isna(row['notes']) and row['notes']:
                customer_data['notes'] = str(row['notes']).strip()
            
            # Handle status
            if not pd.isna(row['status']) and row['status']:
                status = str(row['status']).strip().title()
                if status in ['Active', 'Inactive', 'Prospect']:
                    customer_data['status'] = status
                else:
                    customer_data['status'] = settings.get('default_status', 'Prospect')
            else:
                customer_data['status'] = settings.get('default_status', 'Prospect')
            
            return customer_data
        
        except Exception as e:
            logging.error(f"Error preparing customer data: {e}")
            raise
    
    def preview_import(self, df, column_mapping, max_rows=5):
        """Preview how data will be imported"""
        try:
            processed_df = self._prepare_dataframe(df, column_mapping)
            preview_data = []
            
            for idx, row in processed_df.head(max_rows).iterrows():
                customer_data = {
                    'first_name': row['first_name'] if not pd.isna(row['first_name']) else '',
                    'last_name': row['last_name'] if not pd.isna(row['last_name']) else '',
                    'email': row['email'] if not pd.isna(row['email']) else '',
                    'phone': format_phone_number(str(row['phone'])) if not pd.isna(row['phone']) and row['phone'] else '',
                    'company': row['company'] if not pd.isna(row['company']) else '',
                    'status': row['status'] if not pd.isna(row['status']) else 'Prospect'
                }
                preview_data.append(customer_data)
            
            return preview_data
        
        except Exception as e:
            logging.error(f"Error creating preview: {e}")
            return []
    
    def validate_excel_file(self, df):
        """Validate Excel file structure"""
        try:
            if df.empty:
                return {'valid': False, 'message': 'Excel file is empty'}
            
            if len(df.columns) < 3:
                return {'valid': False, 'message': 'Excel file must have at least 3 columns'}
            
            # Check for potential email columns
            email_columns = [col for col in df.columns if 'email' in col.lower() or 'mail' in col.lower()]
            if not email_columns:
                # Check if any column contains email-like values
                for col in df.columns:
                    sample_values = df[col].dropna().astype(str).head(10)
                    if any('@' in str(val) and '.' in str(val) for val in sample_values):
                        email_columns.append(col)
                        break
            
            if not email_columns:
                return {'valid': False, 'message': 'No email column detected'}
            
            return {'valid': True, 'message': 'Excel file is valid', 'suggested_email_column': email_columns[0]}
        
        except Exception as e:
            logging.error(f"Error validating Excel file: {e}")
            return {'valid': False, 'message': f'Validation error: {str(e)}'}
    
    def get_column_suggestions(self, df):
        """Suggest column mappings based on column names"""
        try:
            suggestions = {}
            columns_lower = {col.lower(): col for col in df.columns}
            
            # First name suggestions
            for pattern in ['first', 'fname', 'firstname', 'given', 'نام']:
                for col_lower, col_original in columns_lower.items():
                    if pattern in col_lower:
                        suggestions['first_name'] = col_original
                        break
                if 'first_name' in suggestions:
                    break
            
            # Last name suggestions
            for pattern in ['last', 'lname', 'lastname', 'surname', 'family', 'خانوادگی']:
                for col_lower, col_original in columns_lower.items():
                    if pattern in col_lower:
                        suggestions['last_name'] = col_original
                        break
                if 'last_name' in suggestions:
                    break
            
            # Email suggestions
            for pattern in ['email', 'mail', 'ایمیل']:
                for col_lower, col_original in columns_lower.items():
                    if pattern in col_lower:
                        suggestions['email'] = col_original
                        break
                if 'email' in suggestions:
                    break
            
            # Phone suggestions
            for pattern in ['phone', 'tel', 'mobile', 'cell', 'تلفن', 'موبایل']:
                for col_lower, col_original in columns_lower.items():
                    if pattern in col_lower:
                        suggestions['phone'] = col_original
                        break
                if 'phone' in suggestions:
                    break
            
            # Company suggestions
            for pattern in ['company', 'org', 'organization', 'business', 'شرکت']:
                for col_lower, col_original in columns_lower.items():
                    if pattern in col_lower:
                        suggestions['company'] = col_original
                        break
                if 'company' in suggestions:
                    break
            
            # Address suggestions
            for pattern in ['address', 'addr', 'location', 'آدرس']:
                for col_lower, col_original in columns_lower.items():
                    if pattern in col_lower:
                        suggestions['address'] = col_original
                        break
                if 'address' in suggestions:
                    break
            
            # Status suggestions
            for pattern in ['status', 'state', 'condition', 'وضعیت']:
                for col_lower, col_original in columns_lower.items():
                    if pattern in col_lower:
                        suggestions['status'] = col_original
                        break
                if 'status' in suggestions:
                    break
            
            return suggestions
        
        except Exception as e:
            logging.error(f"Error getting column suggestions: {e}")
            return {}
