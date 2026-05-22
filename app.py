from flask import Flask, render_template, request, redirect, session
from flask import flash
import mysql.connector
import json

app = Flask(__name__)
app.secret_key = "erp_secret_key"


# ---------------- DB CONNECTION ----------------
def get_connection():
    return mysql.connector.connect(
        host='127.0.0.1',
        user='ASDA',
        password='ASDA@2002',
        database='supermarket_erp'
    )

# ---------------- ROLE BASED ACCESS CONTROL ----------------
from functools import wraps

def require_role(*allowed_roles):
    """Decorator to restrict access to specific roles"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user' not in session:
                return redirect('/')
            user_role = session['user'].get('role')
            if user_role not in allowed_roles:
                flash("Access denied! You don't have permission to view this page.")
                return redirect('/dashboard')
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Role-based access helpers
def get_user_role():
    """Get current user's role"""
    if 'user' in session:
        return session['user'].get('role')
    return None

def is_admin():
    """Check if current user is admin"""
    return get_user_role() == 'admin'

def is_cashier():
    """Check if current user is cashier"""
    return get_user_role() == 'cashier'

def is_manager():
    """Check if current user is manager"""
    return get_user_role() == 'manager'

# Template context processor to make role functions available in all templates
@app.context_processor
def inject_role_functions():
    return dict(
        get_user_role=get_user_role,
        is_admin=is_admin,
        is_cashier=is_cashier,
        is_manager=is_manager
    )



# ---------------- LOGIN ----------------
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE username=%s AND password=%s",
            (username, password)
        )
        user = cursor.fetchone()

        if user:
            session['user'] = user
            return redirect('/dashboard')
        else:
            return render_template('login.html', error="Invalid username or password")

    return render_template('login.html')


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/')


# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
@require_role('admin', 'cashier', 'manager')
def dashboard():
    if 'user' not in session:
        return redirect('/')

    conn = get_connection()
    cursor = conn.cursor()

   # Get last 7 days daily sales
    cursor.execute("""
        SELECT DATE(bill_date) AS sale_date, SUM(total_amount)
        FROM bills
        WHERE bill_date >= CURDATE() - INTERVAL 6 DAY
        GROUP BY DATE(bill_date)
        ORDER BY sale_date
    """)
    data = cursor.fetchall()

    labels = []
    sales  = []
    for row in data:
        labels.append(row[0].strftime('%d %b'))
        sales.append(float(row[1]))


    # Get summary counts
    cursor.execute("SELECT COUNT(*) FROM products")
    product_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM employees")
    employee_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM customers")
    customer_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM bills WHERE DATE(bill_date) = CURDATE()")
    today_bills = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(total_amount) FROM bills WHERE DATE(bill_date) = CURDATE()")
    today_sales = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COUNT(*) FROM low_stock_view")
    low_stock_count = cursor.fetchone()[0]

    return render_template(
        'dashboard.html',
        labels=labels,
        sales=sales,
        product_count=product_count,
        employee_count=employee_count,
        customer_count=customer_count,
        today_bills=today_bills,
        today_sales=today_sales,
        low_stock_count=low_stock_count
    )


# =========================================================
# ===================== PRODUCTS ===========================
# =========================================================

# VIEW + SEARCH
@app.route('/products')
@require_role('admin', 'cashier', 'manager')
def products():
    if 'user' not in session:
        return redirect('/')

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    search = request.args.get('search')

    if search:
        cursor.execute(
            "SELECT * FROM products WHERE name LIKE %s",
            ('%' + search + '%',)
        )
    else:
        cursor.execute("SELECT * FROM products")

    data = cursor.fetchall()

    return render_template('products.html', products=data)


# ADD PRODUCT
@app.route('/add_product', methods=['POST'])
@require_role('admin', 'manager')
def add_product():
    data = request.form

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO products (product_id, name, category, price, stock_quantity, supplier_id)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        data['product_id'],
        data['name'],
        data['category'],
        data['price'],
        data['stock'],
        data['supplier_id']
    ))

    conn.commit()
    flash("Product added successfully!")
    return redirect('/products')


# UPDATE PRODUCT
@app.route('/update_product', methods=['POST'])
@require_role('admin', 'manager')
def update_product():
    data = request.form

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE products 
        SET name=%s, category=%s, price=%s, stock_quantity=%s, supplier_id=%s
        WHERE product_id=%s
    """, (
        data['name'],
        data['category'],
        data['price'],
        data['stock'],
        data['supplier_id'],
        data['product_id']
    ))

    conn.commit()
    flash("Product updated successfully!")
    return redirect('/products')


# DELETE PRODUCT
@app.route('/delete_product', methods=['POST'])
@require_role('admin', 'manager')
def delete_product():
    product_id = request.form['product_id']

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM products WHERE product_id=%s",
        (product_id,)
    )

    conn.commit()
    flash("Product deleted successfully!")
    return redirect('/products')


@app.route('/get_product/<int:product_id>')
def get_product(product_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM products WHERE product_id=%s",
        (product_id,)
    )

    product = cursor.fetchone()

    return product if product else {}


# =========================================================
# ===================== EMPLOYEES ==========================
# =========================================================

# VIEW + SEARCH EMPLOYEES
@app.route('/employees')
@require_role('admin', 'manager')
def employees():
    if 'user' not in session:
        return redirect('/')

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    search = request.args.get('search')

    if search:
        cursor.execute(
            "SELECT * FROM employees WHERE name LIKE %s OR role LIKE %s",
            ('%' + search + '%', '%' + search + '%')
        )
    else:
        cursor.execute("SELECT * FROM employees")

    data = cursor.fetchall()

    return render_template('employees.html', employees=data)


# ADD EMPLOYEE
@app.route('/add_employee', methods=['POST'])
@require_role('admin', 'manager')
def add_employee():
    data = request.form

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO employees (employee_id, name, role, phone, salary)
        VALUES (%s, %s, %s, %s, %s)
    """, (
        data['employee_id'],
        data['name'],
        data['role'],
        data['phone'],
        data['salary']
    ))

    conn.commit()
    flash("Employee added successfully!")
    return redirect('/employees')


# UPDATE EMPLOYEE
@app.route('/update_employee', methods=['POST'])
@require_role('admin', 'manager')
def update_employee():
    data = request.form

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE employees 
        SET name=%s, role=%s, phone=%s, salary=%s
        WHERE employee_id=%s
    """, (
        data['name'],
        data['role'],
        data['phone'],
        data['salary'],
        data['employee_id']
    ))

    conn.commit()
    flash("Employee updated successfully!")
    return redirect('/employees')


# DELETE EMPLOYEE
@app.route('/delete_employee', methods=['POST'])
@require_role('admin', 'manager')
def delete_employee():
    employee_id = request.form['employee_id']

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM employees WHERE employee_id=%s",
        (employee_id,)
    )

    conn.commit()
    flash("Employee deleted successfully!")
    return redirect('/employees')


@app.route('/get_employee/<int:employee_id>')
def get_employee(employee_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM employees WHERE employee_id=%s",
        (employee_id,)
    )

    employee = cursor.fetchone()

    return employee if employee else {}


# =========================================================
# ===================== CUSTOMERS ==========================
# =========================================================

# VIEW + SEARCH CUSTOMERS
@app.route('/customers')
@require_role('admin', 'cashier', 'manager')
def customers():
    if 'user' not in session:
        return redirect('/')

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    search = request.args.get('search')

    if search:
        cursor.execute(
            "SELECT * FROM customers WHERE name LIKE %s OR phone LIKE %s",
            ('%' + search + '%', '%' + search + '%')
        )
    else:
        cursor.execute("SELECT * FROM customers")

    data = cursor.fetchall()

    return render_template('customers.html', customers=data)


# ADD CUSTOMER
@app.route('/add_customer', methods=['POST'])
@require_role('admin', 'cashier', 'manager')
def add_customer():
    data = request.form

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO customers (customer_id, name, phone, email, address)
        VALUES (%s, %s, %s, %s, %s)
    """, (
        data['customer_id'],
        data['name'],
        data['phone'],
        data['email'],
        data['address']
    ))

    conn.commit()
    flash("Customer added successfully!")
    return redirect('/customers')


# UPDATE CUSTOMER
@app.route('/update_customer', methods=['POST'])
@require_role('admin', 'cashier', 'manager')
def update_customer():
    data = request.form

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE customers 
        SET name=%s, phone=%s, email=%s, address=%s
        WHERE customer_id=%s
    """, (
        data['name'],
        data['phone'],
        data['email'],
        data['address'],
        data['customer_id']
    ))

    conn.commit()
    flash("Customer updated successfully!")
    return redirect('/customers')


# DELETE CUSTOMER
@app.route('/delete_customer', methods=['POST'])
@require_role('admin', 'cashier', 'manager')
def delete_customer():
    customer_id = request.form['customer_id']

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM customers WHERE customer_id=%s",
        (customer_id,)
    )

    conn.commit()
    flash("Customer deleted successfully!")
    return redirect('/customers')


@app.route('/get_customer/<int:customer_id>')
def get_customer(customer_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM customers WHERE customer_id=%s",
        (customer_id,)
    )

    customer = cursor.fetchone()

    return customer if customer else {}


# =========================================================
# ===================== SALES ==============================
# =========================================================

@app.route('/sales')
@require_role('admin')
def sales():
    if 'user' not in session:
        return redirect('/')

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Get filter parameters
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    customer_filter = request.args.get('customer')

    query = """
        SELECT b.bill_id, b.bill_date, b.total_amount,
               c.name as customer_name, c.phone as customer_phone,
               e.name as employee_name
        FROM bills b
        LEFT JOIN customers c ON b.customer_id = c.customer_id
        LEFT JOIN employees e ON b.employee_id = e.employee_id
        WHERE 1=1
    """
    params = []

    if date_from:
        query += " AND DATE(b.bill_date) >= %s"
        params.append(date_from)

    if date_to:
        query += " AND DATE(b.bill_date) <= %s"
        params.append(date_to)

    if customer_filter:
        query += " AND c.name LIKE %s"
        params.append('%' + customer_filter + '%')

    query += " ORDER BY b.bill_date DESC"

    cursor.execute(query, params)
    bills = cursor.fetchall()

    # Get sales summary
    cursor.execute("""
        SELECT 
            COUNT(*) as total_bills,
            SUM(total_amount) as total_revenue,
            AVG(total_amount) as avg_bill
        FROM bills
    """)
    summary = cursor.fetchone()

    # Get today's sales
    cursor.execute("""
        SELECT 
            COUNT(*) as today_bills,
            SUM(total_amount) as today_revenue
        FROM bills
        WHERE DATE(bill_date) = CURDATE()
    """)
    today_summary = cursor.fetchone()

    # Get sales by product
    cursor.execute("""
        SELECT 
            p.name as product_name,
            SUM(bi.quantity) as total_sold,
            SUM(bi.quantity * bi.price) as total_revenue
        FROM bill_items bi
        JOIN products p ON bi.product_id = p.product_id
        GROUP BY p.product_id, p.name
        ORDER BY total_sold DESC
        LIMIT 10
    """)
    product_sales = cursor.fetchall()

    return render_template('sales.html',
                         bills=bills,
                         summary=summary,
                         today_summary=today_summary,
                         product_sales=product_sales)


@app.route('/get_bill_items/<int:bill_id>')
def get_bill_items(bill_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT bi.*, p.name as product_name
        FROM bill_items bi
        JOIN products p ON bi.product_id = p.product_id
        WHERE bi.bill_id = %s
    """, (bill_id,))

    items = cursor.fetchall()
    return {'items': items}


# DELETE BILL (Admin only)
@app.route('/delete_bill', methods=['POST'])
@require_role('admin')
def delete_bill():
    bill_id = request.form['bill_id']

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # First restore stock for all items in the bill
        cursor.execute("""
            SELECT product_id, quantity FROM bill_items WHERE bill_id = %s
        """, (bill_id,))
        items = cursor.fetchall()

        for item in items:
            product_id, quantity = item
            cursor.execute("""
                UPDATE products 
                SET stock_quantity = stock_quantity + %s 
                WHERE product_id = %s
            """, (quantity, product_id))

        # Delete bill items (cascade will handle this, but being explicit)
        cursor.execute("DELETE FROM bill_items WHERE bill_id = %s", (bill_id,))

        # Delete the bill
        cursor.execute("DELETE FROM bills WHERE bill_id = %s", (bill_id,))

        conn.commit()
        flash("Bill deleted successfully! Stock has been restored.")
    except Exception as e:
        conn.rollback()
        flash(f"Error deleting bill: {str(e)}")

    return redirect('/sales')


# =========================================================
# ===================== INVENTORY ==========================
# =========================================================

@app.route('/inventory')
@require_role('admin', 'manager')
def inventory():
    if 'user' not in session:
        return redirect('/')

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Get low stock products
    cursor.execute("SELECT * FROM low_stock_view")
    low_stock = cursor.fetchall()

    # Get inventory log
    cursor.execute("""
        SELECT il.*, p.name as product_name
        FROM inventory_log il
        JOIN products p ON il.product_id = p.product_id
        ORDER BY il.log_date DESC
        LIMIT 100
    """)
    inventory_logs = cursor.fetchall()

    # Get stock summary
    cursor.execute("""
        SELECT 
            COUNT(*) as total_products,
            SUM(stock_quantity) as total_stock,
            AVG(stock_quantity) as avg_stock,
            COUNT(CASE WHEN stock_quantity < 10 THEN 1 END) as low_stock_count
        FROM products
    """)
    stock_summary = cursor.fetchone()

    # Get products by category
    cursor.execute("""
        SELECT 
            category,
            COUNT(*) as product_count,
            SUM(stock_quantity) as total_stock
        FROM products
        GROUP BY category
    """)
    category_summary = cursor.fetchall()

    return render_template('inventory.html',
                         low_stock=low_stock,
                         inventory_logs=inventory_logs,
                         stock_summary=stock_summary,
                         category_summary=category_summary)


@app.route('/update_stock', methods=['POST'])
@require_role('admin', 'manager')
def update_stock():
    if 'user' not in session:
        return redirect('/')

    product_id = request.form['product_id']
    new_stock = request.form['new_stock']

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE products 
        SET stock_quantity = %s
        WHERE product_id = %s
    """, (new_stock, product_id))

    conn.commit()
    flash("Stock updated successfully!")
    return redirect('/inventory')


# =========================================================
# ===================== BILLING ============================
# =========================================================

@app.route('/billing')
@require_role('admin', 'cashier', 'manager')
def billing():
    if 'user' not in session:
        return redirect('/')

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()

    cursor.execute("SELECT * FROM customers")
    customers = cursor.fetchall()

    return render_template(
        'billing.html',
        products=products,
        customers=customers
    )


@app.route('/get_product_price/<int:product_id>')
def get_product_price(product_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT product_id, name, price, stock_quantity FROM products WHERE product_id=%s",
        (product_id,)
    )

    product = cursor.fetchone()
    return product if product else {}


@app.route('/generate_bill', methods=['POST'])
@require_role('admin', 'cashier', 'manager')
def generate_bill():

    if 'user' not in session:
        return redirect('/')

    try:
        cart = json.loads(request.form['cart_data'])
        total = request.form['total_amount']

        # Extract customer ID from input (format: "1 - John")
        customer_input = request.form.get('customer')
        customer_id = customer_input.split(" - ")[0] if customer_input else None

        employee_id = session['user']['user_id']

        conn = get_connection()
        cursor = conn.cursor()

        # Insert bill
        cursor.execute("""
            INSERT INTO bills (customer_id, employee_id, total_amount)
            VALUES (%s, %s, %s)
        """, (customer_id, employee_id, total))

        bill_id = cursor.lastrowid

        # Insert items
        for item in cart:
            cursor.execute("""
                INSERT INTO bill_items (bill_id, product_id, quantity, price)
                VALUES (%s, %s, %s, %s)
            """, (
                bill_id,
                item['id'],
                item['qty'],
                item['price']
            ))

        conn.commit()

        flash("Bill generated successfully! Bill ID: " + str(bill_id))
        return redirect('/billing')

    except Exception as e:
        return str(e)


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
