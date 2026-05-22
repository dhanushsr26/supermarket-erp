-- ============================================================
-- SUPERMARKET ERP SOFTWARE
-- MySQL Database Setup Script
-- ============================================================
-- HOW TO RUN:
--   Option 1: MySQL Workbench → Open this file → Run (Ctrl+Shift+Enter)
--   Option 2: MySQL CLI → source /path/to/supermarket_erp.sql
-- ============================================================

-- Drop and recreate database (clean start)
DROP DATABASE IF EXISTS supermarket_erp;
CREATE DATABASE supermarket_erp;
USE supermarket_erp;

-- ============================================================
-- SECTION 1: TABLE DEFINITIONS
-- ============================================================

-- Table 1: users (for login system)
CREATE TABLE users (
    user_id   INT          AUTO_INCREMENT PRIMARY KEY,
    username  VARCHAR(50)  NOT NULL UNIQUE,
    password  VARCHAR(50)  NOT NULL,
    role      ENUM('admin', 'cashier', 'manager') NOT NULL
);

-- Table 2: suppliers
CREATE TABLE suppliers (
    supplier_id INT          AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    phone       VARCHAR(15),
    email       VARCHAR(100),
    address     TEXT
);

-- Table 3: products (references suppliers)
CREATE TABLE products (
    product_id     INT           AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(100)  NOT NULL,
    category       VARCHAR(50),
    price          DECIMAL(10,2) NOT NULL,
    stock_quantity INT           DEFAULT 0,
    supplier_id    INT,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
        ON DELETE SET NULL
);

-- Table 4: customers
CREATE TABLE customers (
    customer_id INT          AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    phone       VARCHAR(15),
    email       VARCHAR(100),
    address     TEXT
);

-- Table 5: employees
CREATE TABLE employees (
    employee_id INT           AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100)  NOT NULL,
    role        VARCHAR(50),
    phone       VARCHAR(15),
    salary      DECIMAL(10,2)
);

-- Table 6: bills (each billing transaction)
CREATE TABLE bills (
    bill_id      INT           AUTO_INCREMENT PRIMARY KEY,
    customer_id  INT,
    employee_id  INT,
    total_amount DECIMAL(10,2),
    bill_date    TIMESTAMP     DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        ON DELETE SET NULL,
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
        ON DELETE SET NULL
);

-- Table 7: bill_items (each product line in a bill)
CREATE TABLE bill_items (
    item_id    INT           AUTO_INCREMENT PRIMARY KEY,
    bill_id    INT,
    product_id INT,
    quantity   INT           NOT NULL,
    price      DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (bill_id)    REFERENCES bills(bill_id)       ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE SET NULL
);

-- Table 8: inventory_log (automatically filled by triggers)
CREATE TABLE inventory_log (
    log_id           INT          AUTO_INCREMENT PRIMARY KEY,
    product_id       INT,
    change_type      VARCHAR(30),
    quantity_changed INT,
    log_date         TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
        ON DELETE SET NULL
);

-- ============================================================
-- SECTION 2: TRIGGERS
-- ============================================================

-- TRIGGER 1: Automatically reduce product stock after a sale
DELIMITER $$
CREATE TRIGGER trg_reduce_stock
AFTER INSERT ON bill_items
FOR EACH ROW
BEGIN
    UPDATE products
    SET stock_quantity = stock_quantity - NEW.quantity
    WHERE product_id = NEW.product_id;
END$$
DELIMITER ;

-- TRIGGER 2: Log every sale into inventory_log
DELIMITER $$
CREATE TRIGGER trg_log_sale
AFTER INSERT ON bill_items
FOR EACH ROW
BEGIN
    INSERT INTO inventory_log (product_id, change_type, quantity_changed)
    VALUES (NEW.product_id, 'SALE', NEW.quantity);
END$$
DELIMITER ;

-- TRIGGER 3: Log manual stock updates (when admin edits stock directly)
DELIMITER $$
CREATE TRIGGER trg_log_stock_update
AFTER UPDATE ON products
FOR EACH ROW
BEGIN
    IF NEW.stock_quantity <> OLD.stock_quantity THEN
        INSERT INTO inventory_log (product_id, change_type, quantity_changed)
        VALUES (
            NEW.product_id,
            'STOCK UPDATE',
            NEW.stock_quantity - OLD.stock_quantity
        );
    END IF;
END$$
DELIMITER ;

-- ============================================================
-- SECTION 3: VIEWS
-- ============================================================

-- VIEW 1: Show all products with low stock (less than 10 units)
CREATE VIEW low_stock_view AS
SELECT
    product_id,
    name,
    category,
    stock_quantity,
    price
FROM products
WHERE stock_quantity < 10;

-- VIEW 2: Sales summary — total quantity sold and revenue per product
CREATE VIEW sales_summary_view AS
SELECT
    p.name                      AS product_name,
    SUM(bi.quantity)            AS total_sold,
    SUM(bi.quantity * bi.price) AS total_revenue
FROM bill_items bi
JOIN products p ON bi.product_id = p.product_id
GROUP BY p.product_id, p.name;

-- VIEW 3: Customer purchase summary — bills and total spending per customer
CREATE VIEW customer_bill_summary AS
SELECT
    c.name              AS customer_name,
    COUNT(b.bill_id)    AS total_bills,
    SUM(b.total_amount) AS total_spent
FROM customers c
JOIN bills b ON c.customer_id = b.customer_id
GROUP BY c.customer_id, c.name;

-- ============================================================
-- SECTION 4: SAMPLE DATA
-- ============================================================

-- Users (admin + 2 cashiers + 1 manager)
INSERT INTO users (username, password, role) VALUES
('admin',   'password',   'admin'),
('dhanush', 'dhanush123', 'cashier'),
('anila',   'anila123',   'cashier'),
('manager', 'manager123', 'manager');

-- Suppliers
INSERT INTO suppliers (name, phone, email, address) VALUES
('Fresh Farms Ltd',  '9876543210', 'freshfarms@email.com', 'Chennai'),
('Daily Needs Co.',  '9123456780', 'dailyneeds@email.com', 'Coimbatore'),
('Spice Hub',        '9000011111', 'spicehub@email.com',   'Madurai');

-- Products (includes 2 low-stock items to test low_stock_view)
INSERT INTO products (name, category, price, stock_quantity, supplier_id) VALUES
('Rice (1 kg)',              'Grains',      55.00, 100, 1),
('Wheat Flour (1 kg)',       'Grains',      40.00,  80, 1),
('Sugar (1 kg)',             'Essentials',  42.00,  60, 2),
('Salt (500 g)',             'Essentials',  15.00, 150, 2),
('Cooking Oil (1 L)',        'Oils',       120.00,  50, 2),
('Turmeric Powder (100 g)', 'Spices',      25.00,  40, 3),
('Red Chilli Powder (100g)','Spices',      30.00,  35, 3),
('Milk (1 L)',               'Dairy',       28.00,   7, 1),
('Butter (100 g)',           'Dairy',       55.00,   5, 1),
('Biscuits (Pack)',          'Snacks',      20.00, 200, 2);

-- Customers
INSERT INTO customers (name, phone, email, address) VALUES
('Ravi Kumar', '9876500001', 'ravi@gmail.com',   'Chennai'),
('Priya Devi', '9876500002', 'priya@gmail.com',  'Chennai'),
('Suresh M',   '9876500003', 'suresh@gmail.com', 'Tambaram');

-- Walk-in customer (for quick billing without registration)
INSERT INTO customers (customer_id, name, phone, email, address) VALUES
(0, 'Walk-In', '', '', '');

-- Employees
INSERT INTO employees (name, role, phone, salary) VALUES
('Dhanush S R', 'Cashier', '9000000001', 15000.00),
('Anila M',     'Cashier', '9000000002', 15000.00),
('Rajan P',     'Manager', '9000000003', 25000.00),
('Admin',       'Admin',   '9000000000', 0.00);

-- ============================================================
-- SECTION 5: VERIFICATION
-- ============================================================

SELECT 'supermarket_erp database created successfully!' AS Status;
