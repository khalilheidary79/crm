BEGIN TRANSACTION;
CREATE TABLE activities (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        customer_id INTEGER NOT NULL,
                        activity_type TEXT NOT NULL,
                        subject TEXT NOT NULL,
                        description TEXT,
                        activity_date TIMESTAMP NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (customer_id) REFERENCES customers (id) ON DELETE CASCADE
                    );
CREATE TABLE customers (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        customer_code TEXT UNIQUE,
                        name TEXT NOT NULL,
                        company TEXT,
                        phone TEXT,
                        address TEXT,
                        email TEXT,
                        status TEXT DEFAULT 'فعال',
                        notes TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
CREATE TABLE invoice_items (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        invoice_id INTEGER,
                        product_code TEXT,
                        product_name TEXT,
                        quantity REAL,
                        unit_price REAL,
                        total_price REAL,
                        net_price REAL,
                        row_number INTEGER,
                        FOREIGN KEY (invoice_id) REFERENCES invoices (id) ON DELETE CASCADE
                    );
CREATE TABLE invoices (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        invoice_number TEXT UNIQUE,
                        system_code TEXT,
                        customer_id INTEGER,
                        customer_name TEXT,
                        invoice_date TEXT,
                        total_amount REAL,
                        net_amount REAL,
                        discount_amount REAL,
                        discount_percent REAL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (customer_id) REFERENCES customers (id)
                    );
CREATE TABLE products (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        product_code TEXT UNIQUE,
                        name TEXT NOT NULL,
                        category TEXT,
                        price REAL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
CREATE INDEX idx_customers_code ON customers(customer_code);
CREATE INDEX idx_customers_name ON customers(name);
CREATE INDEX idx_customers_status ON customers(status);
CREATE INDEX idx_products_code ON products(product_code);
CREATE INDEX idx_invoices_number ON invoices(invoice_number);
CREATE INDEX idx_invoices_date ON invoices(invoice_date);
CREATE INDEX idx_invoices_customer ON invoices(customer_id);
CREATE INDEX idx_invoice_items_invoice ON invoice_items(invoice_id);
CREATE INDEX idx_activities_customer_id ON activities(customer_id);
CREATE INDEX idx_activities_date ON activities(activity_date);
CREATE TRIGGER update_customers_timestamp 
                    AFTER UPDATE ON customers
                    FOR EACH ROW
                    BEGIN
                        UPDATE customers SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
                    END;
DELETE FROM "sqlite_sequence";
COMMIT;
