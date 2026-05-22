# Supermarket ERP System

A complete Flask-based ERP system for supermarket management with features for products, billing, employees, customers, sales tracking, and inventory management.

## Features

- **Dashboard**: Overview with sales charts, summary cards, and quick navigation
- **Products**: CRUD operations for product management
- **Billing**: Create bills with customer selection and product cart
- **Employees**: CRUD operations for employee management
- **Customers**: CRUD operations for customer management
- **Sales**: View all bills, filter by date/customer, see top-selling products
- **Inventory**: Low stock alerts, inventory logs, stock updates

## Installation

### Prerequisites
- Python 3.x
- MySQL Server

### Step 1: Setup Database
1. Open MySQL Workbench or MySQL CLI
2. Run the SQL script:
   ```sql
   source supermarket_erp.sql
   ```

### Step 2: Install Python Dependencies
```bash
pip install flask mysql-connector-python
```

### Step 3: Update Database Configuration
Edit `app.py` and `db.py` with your MySQL credentials:
```python
DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'your_username',
    'password': 'your_password',
    'database': 'supermarket_erp'
}
```

### Step 4: Run the Application
```bash
python app.py
```

### Step 5: Access the Application
Open your browser and go to: `http://127.0.0.1:5000`

## Default Login Credentials

| Username | Password | Role |
|----------|----------|------|
| admin | password | admin |
| dhanush | dhanush123 | cashier |
| anila | anila123 | cashier |

## Project Structure

```
supermarket_erp/
├── app.py                 # Main Flask application
├── db.py                  # Database configuration
├── supermarket_erp.sql   # Database setup script
├── templates/
│   ├── base.html           # Base template with navigation
│   ├── login.html          # Login page
│   ├── dashboard.html      # Dashboard with charts
│   ├── products.html       # Product management
│   ├── billing.html        # Billing/cart page
│   ├── employees.html      # Employee management
│   ├── customers.html      # Customer management
│   ├── sales.html          # Sales records
│   └── inventory.html      # Inventory management
└── static/
    └── style.css           # Custom styles
```

## Database Triggers

The system includes automatic triggers:
- **trg_reduce_stock**: Reduces product stock when a bill is generated
- **trg_log_sale**: Logs every sale to inventory_log
- **trg_log_stock_update**: Logs manual stock updates

## Views

- **low_stock_view**: Shows products with stock < 10
- **sales_summary_view**: Total sold and revenue per product
- **customer_bill_summary**: Bills and spending per customer
