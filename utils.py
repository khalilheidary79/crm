import re
import unicodedata
from datetime import datetime
import logging

def validate_email(email):
    """Validate email format"""
    try:
        if not email:
            return False
        
        # Basic email regex pattern
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    except Exception as e:
        logging.error(f"Error validating email: {e}")
        return False

def format_phone_number(phone):
    """Format phone number to a consistent format"""
    try:
        if not phone:
            return None
        
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', str(phone))
        
        if not digits:
            return None
        
        # Handle different phone number formats
        if len(digits) == 10:
            # US format: (XXX) XXX-XXXX
            return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
        elif len(digits) == 11 and digits.startswith('1'):
            # US format with country code: +1 (XXX) XXX-XXXX
            return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
        else:
            # International or other format: +XX XXXXXXXXX
            return f"+{digits}"
    except Exception as e:
        logging.error(f"Error formatting phone number: {e}")
        return phone

def normalize_string(text):
    """Normalize string by removing accents and converting to lowercase"""
    try:
        if not text:
            return ""
        
        # Convert to string if not already
        text = str(text)
        
        # Remove accents/diacritics
        normalized = unicodedata.normalize('NFD', text)
        ascii_text = normalized.encode('ascii', 'ignore').decode('ascii')
        
        # Convert to lowercase and strip whitespace
        return ascii_text.lower().strip()
    except Exception as e:
        logging.error(f"Error normalizing string: {e}")
        return text

def clean_text(text, max_length=None):
    """Clean and sanitize text input"""
    try:
        if not text:
            return None
        
        # Convert to string and strip whitespace
        clean = str(text).strip()
        
        # Remove extra whitespace
        clean = re.sub(r'\s+', ' ', clean)
        
        # Truncate if max_length specified
        if max_length and len(clean) > max_length:
            clean = clean[:max_length].strip()
        
        return clean if clean else None
    except Exception as e:
        logging.error(f"Error cleaning text: {e}")
        return text

def format_datetime(dt, format_string='%Y-%m-%d %H:%M:%S'):
    """Format datetime object to string"""
    try:
        if isinstance(dt, str):
            # Try to parse string datetime
            dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
        
        if isinstance(dt, datetime):
            return dt.strftime(format_string)
        
        return str(dt)
    except Exception as e:
        logging.error(f"Error formatting datetime: {e}")
        return str(dt)

def parse_datetime(date_string):
    """Parse datetime string to datetime object"""
    try:
        if not date_string:
            return None
        
        # Common datetime formats to try
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%d',
            '%d/%m/%Y %H:%M:%S',
            '%d/%m/%Y %H:%M',
            '%d/%m/%Y',
            '%m/%d/%Y %H:%M:%S',
            '%m/%d/%Y %H:%M',
            '%m/%d/%Y',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M:%SZ',
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(str(date_string), fmt)
            except ValueError:
                continue
        
        # If all formats fail, return None
        return None
    except Exception as e:
        logging.error(f"Error parsing datetime: {e}")
        return None

def validate_status(status):
    """Validate customer status"""
    valid_statuses = ['Active', 'Inactive', 'Prospect']
    if status and str(status).title() in valid_statuses:
        return str(status).title()
    return 'Prospect'

def sanitize_filename(filename):
    """Sanitize filename for safe file operations"""
    try:
        if not filename:
            return "untitled"
        
        # Remove or replace invalid characters
        filename = str(filename)
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        filename = re.sub(r'\s+', '_', filename)
        filename = filename.strip('.')
        
        # Limit length
        if len(filename) > 200:
            filename = filename[:200]
        
        return filename if filename else "untitled"
    except Exception as e:
        logging.error(f"Error sanitizing filename: {e}")
        return "untitled"

def calculate_age(birth_date):
    """Calculate age from birth date"""
    try:
        if not birth_date:
            return None
        
        if isinstance(birth_date, str):
            birth_date = parse_datetime(birth_date)
        
        if birth_date:
            today = datetime.now()
            age = today.year - birth_date.year
            if today.month < birth_date.month or (today.month == birth_date.month and today.day < birth_date.day):
                age -= 1
            return age
        
        return None
    except Exception as e:
        logging.error(f"Error calculating age: {e}")
        return None

def extract_domain_from_email(email):
    """Extract domain from email address"""
    try:
        if not email or '@' not in email:
            return None
        
        return email.split('@')[1].lower()
    except Exception as e:
        logging.error(f"Error extracting domain from email: {e}")
        return None

def format_currency(amount, currency='USD'):
    """Format amount as currency"""
    try:
        if amount is None:
            return None
        
        amount = float(amount)
        
        if currency.upper() == 'USD':
            return f"${amount:,.2f}"
        else:
            return f"{amount:,.2f} {currency}"
    except Exception as e:
        logging.error(f"Error formatting currency: {e}")
        return str(amount)

def truncate_text(text, max_length=50, suffix="..."):
    """Truncate text to specified length with suffix"""
    try:
        if not text:
            return ""
        
        text = str(text)
        if len(text) <= max_length:
            return text
        
        return text[:max_length - len(suffix)] + suffix
    except Exception as e:
        logging.error(f"Error truncating text: {e}")
        return str(text)
