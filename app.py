"""
================================================================================
FEE MANAGEMENT AND PAYMENT TRACKING SYSTEM - FLASK BACKEND
================================================================================
A simple, beginner-friendly, fully working web application for college fee
management and payment tracking.

Tech Stack:
- Backend: Python 3 with Flask framework
- Database: SQLite (via Python's built-in sqlite3 module)
- Password Security: werkzeug.security (generate_password_hash, check_password_hash)
- Frontend: HTML5, CSS3, Jinja2 templating

Default Admin Credentials (created on first run only):
- Username: admin
- Password: admin123
================================================================================
"""

# ------------------------------------------------------------------------------
# STEP 1: IMPORT REQUIRED MODULES
# ------------------------------------------------------------------------------
# Flask: Core web framework to handle HTTP requests, render templates, and manage sessions
from flask import Flask, render_template, request, redirect, url_for, session, flash

# sqlite3: Built-in Python library for interacting with SQLite databases
import sqlite3

# werkzeug.security: Industry-standard helper functions for secure password hashing
from werkzeug.security import generate_password_hash, check_password_hash

# datetime: For recording timestamps of payments and registrations
from datetime import datetime

# uuid & random: For generating unique payment IDs and order tokens
import uuid
import random

# os: For file and path operations
import os

# functools: For creating custom route-protection decorators
from functools import wraps


# ------------------------------------------------------------------------------
# STEP 2: APPLICATION CONFIGURATION
# ------------------------------------------------------------------------------
# Initialize the Flask application
app = Flask(__name__)

# Secret key used by Flask to securely sign session cookies (keep private in production)
app.secret_key = "college_fee_system_super_secret_key_2026"

# Name of the SQLite database file
DATABASE_NAME = "fees.db"


# ------------------------------------------------------------------------------
# STEP 3: DATABASE HELPER FUNCTIONS
# ------------------------------------------------------------------------------
def get_db_connection():
    """
    Establishes a connection to the SQLite database.
    Setting row_factory = sqlite3.Row allows accessing columns by name
    like a Python dictionary (e.g., row['student_id'] instead of row[0]).
    """
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    """
    Initializes the database tables on application startup.
    IMPORTANT RULES FOLLOWED:
    1. Database starts completely EMPTY.
    2. No sample students, no fake payments, no dummy fees.
    3. The ONLY thing created automatically is one default admin account
       (username: admin, password: admin123) so the administrator can log in.
    """
    connection = get_db_connection()
    cursor = connection.cursor()

    # 1. USERS TABLE: Stores login credentials and profile information
    # Both students and admin are stored here. Role is either 'student' or 'admin'.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,                  -- 'admin' or 'student'
            student_id TEXT UNIQUE,              -- e.g., 'STU001' (NULL for admin)
            name TEXT NOT NULL,                  -- Full name
            email TEXT UNIQUE NOT NULL,          -- Unique email address
            course TEXT,                         -- e.g., 'Computer Science' (NULL for admin)
            password_hash TEXT NOT NULL,         -- Securely hashed password
            created_at TEXT NOT NULL             -- Registration timestamp
        )
    """)

    # 2. FEES TABLE: Stores the fee structure assigned to each student by admin
    # Each student can have one active fee record with total fee and breakdown description.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,     -- Links to users.student_id
            total_fee REAL NOT NULL DEFAULT 0.0, -- Total fee assigned by admin
            description TEXT,                    -- e.g., 'Tuition, Lab, and Library Fees'
            academic_year TEXT,                  -- e.g., '2026-2027'
            updated_at TEXT NOT NULL,            -- Last update timestamp
            FOREIGN KEY (student_id) REFERENCES users (student_id)
        )
    """)

    # 3. PAYMENTS TABLE: Stores each successful online fee transaction
    # Every payment has a unique transaction ID, receipt number, date, and amount.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,             -- Links to users.student_id
            amount REAL NOT NULL,                 -- Amount paid in this transaction
            payment_method TEXT NOT NULL,         -- UPI, Debit Card, Credit Card, Net Banking
            payment_id TEXT UNIQUE NOT NULL,      -- Simulated Razorpay payment id (e.g. pay_sim_...)
            receipt_no TEXT UNIQUE NOT NULL,      -- Unique receipt number (e.g. REC2026...)
            status TEXT NOT NULL DEFAULT 'Success',-- 'Success' or 'Failed'
            payment_date TEXT NOT NULL,           -- Transaction timestamp
            FOREIGN KEY (student_id) REFERENCES users (student_id)
        )
    """)

    # 4. CREATE DEFAULT ADMIN ACCOUNT IF NOT ALREADY PRESENT
    # We check if an admin user already exists. If not, insert default admin.
    cursor.execute("SELECT * FROM users WHERE role = 'admin'")
    admin_exists = cursor.fetchone()

    if not admin_exists:
        # Default Admin Credentials
        default_admin_name = "System Administrator"
        default_admin_email = "admin@college.edu"
        default_admin_password = "admin123"
        hashed_password = generate_password_hash(default_admin_password)
        now_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO users (role, student_id, name, email, course, password_hash, created_at)
            VALUES (?, NULL, ?, ?, NULL, ?, ?)
        """, ('admin', default_admin_name, default_admin_email, hashed_password, now_time))

        connection.commit()
        print(">> Database initialized: Default admin account created (admin@college.edu / admin123).")
    else:
        connection.commit()

    connection.close()


# ------------------------------------------------------------------------------
# STEP 4: ACCESS CONTROL DECORATORS (LOGIN & ROLE PROTECTION)
# ------------------------------------------------------------------------------
def login_required(f):
    """
    Decorator to ensure user is logged in before accessing a route.
    If not logged in, redirects to login page with an alert message.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """
    Decorator to ensure logged-in user has the 'admin' role.
    If a student attempts to open an admin page, access is denied.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash("Access denied. Admin privileges required.", "danger")
            return redirect(url_for('student_dashboard'))
        return f(*args, **kwargs)
    return decorated_function


def student_required(f):
    """
    Decorator to ensure logged-in user has the 'student' role.
    If an admin attempts to open a student-specific page, redirect them.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for('login'))
        if session.get('role') != 'student':
            flash("Access denied. Student account required.", "danger")
            return redirect(url_for('admin_dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# ------------------------------------------------------------------------------
# STEP 5: AUTOMATIC FEE CALCULATION HELPER
# ------------------------------------------------------------------------------
def calculate_student_fees(student_id):
    """
    Automatically calculates:
    1. total_fee: Fee assigned by admin in fees table (0.0 if not assigned yet).
    2. paid_fee: Sum of all successful payments from payments table.
    3. pending_fee: max(0.0, total_fee - paid_fee).
    4. status:
       - 'Not Assigned' if total_fee is 0
       - 'Paid' if pending_fee is 0 and total_fee > 0
       - 'Partial' if paid_fee > 0 and pending_fee > 0
       - 'Pending' if paid_fee is 0 and total_fee > 0

    NEVER asks the user to manually type in paid/pending fees. Everything is
    computed on the fly directly from SQLite.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # Query assigned fee structure
    cursor.execute("SELECT total_fee, description, academic_year FROM fees WHERE student_id = ?", (student_id,))
    fee_row = cursor.fetchone()

    total_fee = float(fee_row['total_fee']) if fee_row else 0.0
    description = fee_row['description'] if fee_row else "Not Assigned"
    academic_year = fee_row['academic_year'] if fee_row else "N/A"

    # Query total paid fee from payments table
    cursor.execute("""
        SELECT SUM(amount) AS total_paid 
        FROM payments 
        WHERE student_id = ? AND status = 'Success'
    """, (student_id,))
    payment_row = cursor.fetchone()

    paid_fee = float(payment_row['total_paid']) if payment_row and payment_row['total_paid'] else 0.0

    # Calculate pending fee
    pending_fee = max(0.0, total_fee - paid_fee)

    # Determine status
    if total_fee == 0.0:
        status = "Not Assigned"
    elif pending_fee == 0.0:
        status = "Paid"
    elif paid_fee > 0.0 and pending_fee > 0.0:
        status = "Partial"
    else:
        status = "Pending"

    conn.close()

    return {
        'total_fee': total_fee,
        'paid_fee': paid_fee,
        'pending_fee': pending_fee,
        'status': status,
        'description': description,
        'academic_year': academic_year
    }


# ------------------------------------------------------------------------------
# STEP 6: ROUTES - HOME & AUTHENTICATION
# ------------------------------------------------------------------------------
@app.route('/')
def home():
    """
    Landing / Welcome Page.
    Introduces the college fee portal and provides direct links to Login and Register.
    If user is already logged in, redirects directly to their dashboard.
    """
    if 'user_id' in session:
        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('student_dashboard'))
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """
    Feature 2: Student Registration.
    - Captures Name, Email, Course, and Password.
    - System assigns a unique ID automatically (e.g. STU001, STU002).
    - Blocks duplicate emails.
    - Hashes password before storing in SQLite.
    """
    # If already logged in, redirect
    if 'user_id' in session:
        return redirect(url_for('home'))

    if request.method == 'POST':
        # Retrieve form data
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        course = request.form.get('course', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Basic Form Validations
        if not name or not email or not course or not password:
            flash("All fields are required. Please fill out the complete form.", "danger")
            return render_template('register.html', name=name, email=email, course=course)

        if password != confirm_password:
            flash("Passwords do not match. Please re-enter carefully.", "danger")
            return render_template('register.html', name=name, email=email, course=course)

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "warning")
            return render_template('register.html', name=name, email=email, course=course)

        conn = get_db_connection()
        cursor = conn.cursor()

        # Check if email is already registered (Block duplicate emails)
        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        existing_user = cursor.fetchone()
        if existing_user:
            conn.close()
            flash("An account with this email address already exists. Please log in.", "danger")
            return render_template('register.html', name=name, course=course)

        # Generate automatic unique Student ID (e.g., STU001, STU002, STU003)
        # We query the highest student number among existing students
        cursor.execute("SELECT student_id FROM users WHERE role = 'student' ORDER BY id DESC LIMIT 1")
        last_student = cursor.fetchone()

        if last_student and last_student['student_id']:
            try:
                # Extract integer from STU001 -> 1
                last_number = int(last_student['student_id'].replace("STU", ""))
                next_number = last_number + 1
            except ValueError:
                next_number = 1
        else:
            next_number = 1

        new_student_id = f"STU{next_number:03d}"

        # Hash password using werkzeug.security
        hashed_password = generate_password_hash(password)
        now_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Insert new student record into SQLite users table
        cursor.execute("""
            INSERT INTO users (role, student_id, name, email, course, password_hash, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, ('student', new_student_id, name, email, course, hashed_password, now_time))

        conn.commit()
        conn.close()

        flash(f"Registration successful! Your Student ID is {new_student_id}. Please log in.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Feature 1: User Login.
    Separate login for Student and Admin.
    Uses sessions, verifies hashed passwords, and directs users to their respective dashboards.
    """
    # If already logged in, redirect
    if 'user_id' in session:
        return redirect(url_for('home'))

    if request.method == 'POST':
        login_identifier = request.form.get('login_identifier', '').strip() # Email, Username, or Student ID
        password = request.form.get('password', '')
        selected_role = request.form.get('role', 'student') # 'student' or 'admin'

        if not login_identifier or not password:
            flash("Please enter both username/email/ID and password.", "danger")
            return render_template('login.html', selected_role=selected_role, login_identifier=login_identifier)

        conn = get_db_connection()
        cursor = conn.cursor()

        user = None

        if selected_role == 'admin':
            # Admin can log in using either username 'admin' or email 'admin@college.edu'
            cursor.execute("""
                SELECT * FROM users 
                WHERE role = 'admin' AND (email = ? OR email LIKE ? OR ? = 'admin')
            """, (login_identifier.lower(), f"{login_identifier.lower()}%", login_identifier.lower()))
            user = cursor.fetchone()
        else:
            # Student can log in using their assigned Student ID (e.g. STU001) or their registered email
            cursor.execute("""
                SELECT * FROM users 
                WHERE role = 'student' AND (student_id = ? OR email = ?)
            """, (login_identifier.upper(), login_identifier.lower()))
            user = cursor.fetchone()

        conn.close()

        # Verify user existence and password hash
        if user and check_password_hash(user['password_hash'], password):
            # Store user details in Flask session
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['email'] = user['email']
            session['role'] = user['role']
            session['student_id'] = user['student_id']
            session['course'] = user['course']

            flash(f"Welcome back, {user['name']}!", "success")

            # Redirect based on role
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('student_dashboard'))
        else:
            flash("Invalid credentials or incorrect role selected. Please try again.", "danger")
            return render_template('login.html', selected_role=selected_role, login_identifier=login_identifier)

    return render_template('login.html', selected_role='student')


@app.route('/logout')
def logout():
    """
    Logs out the current user by clearing the session.
    """
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for('login'))


# ------------------------------------------------------------------------------
# STEP 7: ROUTES - STUDENT DASHBOARD & ONLINE PAYMENT
# ------------------------------------------------------------------------------
@app.route('/student/dashboard')
@student_required
def student_dashboard():
    """
    Student Dashboard:
    Displays:
    - Student ID, Name, Email, Course
    - Automatically calculated Total Fee, Paid Fee, and Pending Fee
    - Payment History table
    - 'Pay Fees' button (enabled when pending fee > 0)
    - Friendly messages when fees are not assigned or no payments exist
    """
    student_id = session.get('student_id')

    # Automatically calculate fees from database
    fee_summary = calculate_student_fees(student_id)

    # Fetch payment history for this student
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM payments 
        WHERE student_id = ? 
        ORDER BY id DESC
    """, (student_id,))
    payment_history = cursor.fetchall()
    conn.close()

    return render_template(
        'student_dashboard.html',
        fee=fee_summary,
        payments=payment_history
    )


@app.route('/student/pay', methods=['GET', 'POST'])
@student_required
def pay_fee():
    """
    Feature 5 (Part 1): Online Payment Initiation.
    - Student enters amount to pay.
    - Validation: Amount must be > 0 and cannot exceed pending fee.
    - Simulates order creation (matching Razorpay's order generation step).
    """
    student_id = session.get('student_id')
    fee_summary = calculate_student_fees(student_id)

    # If no fee assigned yet, prevent payment
    if fee_summary['total_fee'] <= 0:
        flash("No fee has been assigned to your account yet. Payments are disabled.", "warning")
        return redirect(url_for('student_dashboard'))

    # If pending fee is zero, all fees are already cleared
    if fee_summary['pending_fee'] <= 0:
        flash("All your fees are already fully paid! Remaining balance is ₹0.", "info")
        return redirect(url_for('student_dashboard'))

    if request.method == 'POST':
        try:
            amount_str = request.form.get('amount', '').strip()
            amount = float(amount_str)
        except (ValueError, TypeError):
            flash("Please enter a valid numeric amount to pay.", "danger")
            return render_template('pay_fee.html', fee=fee_summary)

        # Validation: Amount must be positive
        if amount <= 0:
            flash("Payment amount must be greater than ₹0.", "danger")
            return render_template('pay_fee.html', fee=fee_summary)

        # Validation: Cannot exceed pending balance
        if amount > fee_summary['pending_fee']:
            flash(f"Amount cannot exceed your pending balance of ₹{fee_summary['pending_fee']:,.2f}.", "danger")
            return render_template('pay_fee.html', fee=fee_summary)

        # ----------------------------------------------------------------------
        # WHERE REAL RAZORPAY INTEGRATION WOULD GO:
        # ----------------------------------------------------------------------
        # In production with real Razorpay:
        # 1. import razorpay
        # 2. client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
        # 3. razorpay_order = client.order.create({
        #        'amount': int(amount * 100), # amount in paise
        #        'currency': 'INR',
        #        'payment_capture': '1'
        #    })
        # 4. order_id = razorpay_order['id']
        # ----------------------------------------------------------------------
        # For this first-year project, we generate a SIMULATED Razorpay order ID:
        simulated_order_id = f"order_sim_{uuid.uuid4().hex[:12]}"

        # Save order details in session to pass to payment gateway page
        session['active_payment_order'] = {
            'order_id': simulated_order_id,
            'amount': amount,
            'student_id': student_id,
            'student_name': session.get('name'),
            'student_email': session.get('email')
        }

        return redirect(url_for('payment_gateway'))

    return render_template('pay_fee.html', fee=fee_summary)


@app.route('/student/payment-gateway')
@student_required
def payment_gateway():
    """
    Feature 5 (Part 2): Simulated Razorpay Payment Checkout Page.
    Renders an authentic, clean payment interface supporting:
    - UPI (Google Pay, PhonePe, Paytm, Any UPI ID)
    - Debit / Credit Cards
    - Net Banking
    Allows simulating a successful payment or cancelling the transaction.
    """
    order = session.get('active_payment_order')
    if not order:
        flash("No active payment session found. Please start payment from dashboard.", "warning")
        return redirect(url_for('student_dashboard'))

    return render_template('payment_gateway.html', order=order)


@app.route('/student/payment-process', methods=['POST'])
@student_required
def process_payment():
    """
    Feature 5 (Part 3): Processes the payment result.
    On confirmation:
    - Generates unique payment ID (simulating Razorpay payment ID e.g. pay_sim_...)
    - Generates unique Receipt Number (e.g. REC20261124...)
    - Saves payment record in SQLite payments table
    - Redirects directly to the digital receipt page
    """
    order = session.get('active_payment_order')
    if not order:
        flash("Session expired or payment not found.", "danger")
        return redirect(url_for('student_dashboard'))

    # Retrieve selected payment method from simulated gateway
    payment_method = request.form.get('payment_method', 'UPI / Online Transfer')
    amount = float(order['amount'])
    student_id = order['student_id']

    # Generate unique simulated payment ID and Receipt number
    simulated_payment_id = f"pay_sim_{uuid.uuid4().hex[:10]}"
    receipt_no = f"REC{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(10, 99)}"
    now_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Record payment into database
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO payments (student_id, amount, payment_method, payment_id, receipt_no, status, payment_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (student_id, amount, payment_method, simulated_payment_id, receipt_no, 'Success', now_time))
    conn.commit()
    conn.close()

    # Clear active order from session
    session.pop('active_payment_order', None)

    flash(f"Payment of ₹{amount:,.2f} completed successfully! Receipt generated below.", "success")
    return redirect(url_for('view_receipt', receipt_no=receipt_no))


@app.route('/student/payment-cancel')
@student_required
def cancel_payment():
    """
    Handles payment cancellation by student. No money deducted.
    """
    session.pop('active_payment_order', None)
    flash("Payment was cancelled. No amount was deducted.", "info")
    return redirect(url_for('student_dashboard'))


# ------------------------------------------------------------------------------
# STEP 8: ROUTES - DIGITAL RECEIPT GENERATION
# ------------------------------------------------------------------------------
@app.route('/receipt/<receipt_no>')
@login_required
def view_receipt(receipt_no):
    """
    Feature 6: Receipt Generation.
    Displays a complete digital fee payment receipt with:
    - Receipt Number
    - Student ID, Name, Course, Email
    - Payment ID, Payment Method, Date/Time
    - Amount Paid
    - Remaining Pending Balance
    - Printable design with a 'Print / Save as PDF' button
    Accessible by the student who paid or by any admin.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # Fetch payment record
    cursor.execute("""
        SELECT p.*, u.name AS student_name, u.course, u.email
        FROM payments p
        JOIN users u ON p.student_id = u.student_id
        WHERE p.receipt_no = ?
    """, (receipt_no,))
    receipt = cursor.fetchone()

    conn.close()

    if not receipt:
        flash("Receipt not found.", "danger")
        return redirect(url_for('home'))

    # Security check: Students can only view their own receipts
    if session.get('role') == 'student' and receipt['student_id'] != session.get('student_id'):
        flash("Access denied. You can only view your own payment receipts.", "danger")
        return redirect(url_for('student_dashboard'))

    # Calculate remaining balance for this student
    fee_summary = calculate_student_fees(receipt['student_id'])

    return render_template(
        'receipt.html',
        receipt=receipt,
        fee=fee_summary
    )


# ------------------------------------------------------------------------------
# STEP 9: ROUTES - ADMIN DASHBOARD & FEE MANAGEMENT
# ------------------------------------------------------------------------------
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """
    Feature 8: Admin Dashboard.
    Displays:
    - Key statistics: Total Students, Total Fees Assigned, Total Fees Collected, Total Pending Dues
    - Table of all students with their fee status (Paid / Partial / Pending / Not Assigned)
    - Search bar to search students by Name or Student ID
    """
    search_query = request.args.get('search', '').strip()

    conn = get_db_connection()
    cursor = conn.cursor()

    # Query all students (with optional search filter)
    if search_query:
        cursor.execute("""
            SELECT * FROM users 
            WHERE role = 'student' AND (name LIKE ? OR student_id LIKE ? OR email LIKE ?)
            ORDER BY student_id ASC
        """, (f"%{search_query}%", f"%{search_query}%", f"%{search_query}%"))
    else:
        cursor.execute("""
            SELECT * FROM users 
            WHERE role = 'student' 
            ORDER BY student_id ASC
        """)
    students_rows = cursor.fetchall()

    # Build student fee report with automatic calculations
    students_list = []
    total_assigned_sum = 0.0
    total_collected_sum = 0.0

    for student in students_rows:
        student_fee = calculate_student_fees(student['student_id'])
        students_list.append({
            'student_id': student['student_id'],
            'name': student['name'],
            'email': student['email'],
            'course': student['course'],
            'total_fee': student_fee['total_fee'],
            'paid_fee': student_fee['paid_fee'],
            'pending_fee': student_fee['pending_fee'],
            'status': student_fee['status'],
            'description': student_fee['description']
        })

    # Overall system statistics (calculated across all students)
    cursor.execute("SELECT COUNT(*) AS total_students FROM users WHERE role = 'student'")
    total_students_count = cursor.fetchone()['total_students']

    cursor.execute("SELECT SUM(total_fee) AS total_fees FROM fees")
    total_fees_row = cursor.fetchone()
    total_assigned_sum = float(total_fees_row['total_fees']) if total_fees_row and total_fees_row['total_fees'] else 0.0

    cursor.execute("SELECT SUM(amount) AS total_paid FROM payments WHERE status = 'Success'")
    total_paid_row = cursor.fetchone()
    total_collected_sum = float(total_paid_row['total_paid']) if total_paid_row and total_paid_row['total_paid'] else 0.0

    total_pending_sum = max(0.0, total_assigned_sum - total_collected_sum)

    conn.close()

    return render_template(
        'admin_dashboard.html',
        students=students_list,
        search_query=search_query,
        stats={
            'total_students': total_students_count,
            'total_assigned': total_assigned_sum,
            'total_collected': total_collected_sum,
            'total_pending': total_pending_sum
        }
    )


@app.route('/admin/manage-fee/<student_id>', methods=['GET', 'POST'])
@admin_required
def manage_fee(student_id):
    """
    Feature 3: Fee Management (Admin).
    Admin can assign or update fee structure per student (Total fee, description, academic year).
    Validations:
    - Fee must be a positive number.
    - Fee cannot be set lower than the amount already paid by this student.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # Fetch student details
    cursor.execute("SELECT * FROM users WHERE student_id = ? AND role = 'student'", (student_id,))
    student = cursor.fetchone()

    if not student:
        conn.close()
        flash("Student record not found.", "danger")
        return redirect(url_for('admin_dashboard'))

    # Fetch existing fee record if present
    cursor.execute("SELECT * FROM fees WHERE student_id = ?", (student_id,))
    fee_record = cursor.fetchone()

    # Calculate already paid amount to prevent reducing total fee below what's collected
    cursor.execute("SELECT SUM(amount) AS total_paid FROM payments WHERE student_id = ? AND status = 'Success'", (student_id,))
    paid_row = cursor.fetchone()
    already_paid = float(paid_row['total_paid']) if paid_row and paid_row['total_paid'] else 0.0

    if request.method == 'POST':
        total_fee_str = request.form.get('total_fee', '').strip()
        description = request.form.get('description', '').strip()
        academic_year = request.form.get('academic_year', '').strip()

        try:
            total_fee = float(total_fee_str)
        except (ValueError, TypeError):
            flash("Please enter a valid numeric value for Total Fee.", "danger")
            return render_template('manage_fee.html', student=student, fee=fee_record, already_paid=already_paid)

        if total_fee <= 0:
            flash("Total Fee must be greater than ₹0.", "danger")
            return render_template('manage_fee.html', student=student, fee=fee_record, already_paid=already_paid)

        if total_fee < already_paid:
            flash(f"Total Fee cannot be less than ₹{already_paid:,.2f} because the student has already paid that amount.", "danger")
            return render_template('manage_fee.html', student=student, fee=fee_record, already_paid=already_paid)

        now_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if fee_record:
            # Update existing fee structure
            cursor.execute("""
                UPDATE fees 
                SET total_fee = ?, description = ?, academic_year = ?, updated_at = ?
                WHERE student_id = ?
            """, (total_fee, description, academic_year, now_time, student_id))
            flash(f"Fee structure for {student['name']} ({student_id}) updated successfully!", "success")
        else:
            # Insert new fee structure
            cursor.execute("""
                INSERT INTO fees (student_id, total_fee, description, academic_year, updated_at)
                VALUES (?, ?, ?, ?, ?)
            """, (student_id, total_fee, description, academic_year, now_time))
            flash(f"Fee structure for {student['name']} ({student_id}) assigned successfully!", "success")

        conn.commit()
        conn.close()
        return redirect(url_for('admin_dashboard'))

    conn.close()
    return render_template('manage_fee.html', student=student, fee=fee_record, already_paid=already_paid)


@app.route('/admin/transactions')
@admin_required
def admin_transactions():
    """
    Feature 8 (Sub-feature): All Transactions History.
    Admin can view all fee payments made across the entire college with receipt links.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT p.*, u.name AS student_name, u.course
        FROM payments p
        JOIN users u ON p.student_id = u.student_id
        ORDER BY p.id DESC
    """)
    transactions = cursor.fetchall()
    conn.close()

    return render_template('admin_transactions.html', transactions=transactions)


@app.route('/admin/pending-dues')
@admin_required
def admin_pending_dues():
    """
    Feature 8 (Sub-feature): Pending Dues List.
    Filters and displays only students who currently have pending fee balances.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE role = 'student' ORDER BY student_id ASC")
    students = cursor.fetchall()
    conn.close()

    dues_list = []
    total_dues_sum = 0.0

    for student in students:
        fee_summary = calculate_student_fees(student['student_id'])
        if fee_summary['pending_fee'] > 0:
            total_dues_sum += fee_summary['pending_fee']
            dues_list.append({
                'student_id': student['student_id'],
                'name': student['name'],
                'email': student['email'],
                'course': student['course'],
                'total_fee': fee_summary['total_fee'],
                'paid_fee': fee_summary['paid_fee'],
                'pending_fee': fee_summary['pending_fee'],
                'status': fee_summary['status']
            })

    return render_template('admin_dues.html', dues=dues_list, total_dues_sum=total_dues_sum)


# ------------------------------------------------------------------------------
# STEP 10: APPLICATION ENTRY POINT
# ------------------------------------------------------------------------------
if __name__ == '__main__':
    # Initialize SQLite database and default admin on application startup
    init_db()

    # Run the Flask development server on localhost:5000 with debug mode enabled
    print("\n========================================================")
    print(" College Fee Management System is running!")
    print(" Access URL: http://127.0.0.1:5000")
    print(" Default Admin: admin@college.edu or admin / admin123")
    print("========================================================\n")
    app.run(debug=True, host='127.0.0.1', port=5000)
