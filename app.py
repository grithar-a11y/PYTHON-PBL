"""
College Fee Management & Payment Tracking System (Flask + SQLite3)
Simple, beginner-friendly backend with automatic fee calculations,
simulated Razorpay payment flow, and printable digital receipts.
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from functools import wraps
import uuid
import random
import os

# ------------------------------------------------------------------------------
# APP & DATABASE CONFIGURATION
# ------------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "college_fee_system_super_secret_key_2026")

# Use /tmp on Vercel (serverless filesystem is read-only); use local folder otherwise
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_NAME = "/tmp/fees.db" if (os.environ.get("VERCEL") or not os.access(BASE_DIR, os.W_OK)) else os.path.join(BASE_DIR, "fees.db")
_db_initialized = False


def get_db_connection():
    """Connect to SQLite with dictionary-style row access."""
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create empty tables on first run and seed only the default admin account."""
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            student_id TEXT UNIQUE,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            course TEXT,
            dob TEXT,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    try:
        cur.execute("ALTER TABLE users ADD COLUMN dob TEXT")
    except sqlite3.OperationalError:
        pass
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            total_fee REAL NOT NULL DEFAULT 0.0,
            description TEXT,
            academic_year TEXT,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES users (student_id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            amount REAL NOT NULL,
            payment_method TEXT NOT NULL,
            payment_id TEXT UNIQUE NOT NULL,
            receipt_no TEXT UNIQUE NOT NULL,
            status TEXT NOT NULL DEFAULT 'Success',
            payment_date TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES users (student_id)
        )
    """)

    # Create default admin only if no admin exists yet
    if not cur.execute("SELECT 1 FROM users WHERE role = 'admin'").fetchone():
        cur.execute(
            "INSERT INTO users (role, student_id, name, email, course, password_hash, created_at) VALUES (?, NULL, ?, ?, NULL, ?, ?)",
            ("admin", "System Administrator", "admin@college.edu", generate_password_hash("admin123"), datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        print(">> Database initialized: Default admin account created.")

    conn.commit()
    conn.close()


@app.before_request
def ensure_db_initialized():
    """Auto-initialize DB before requests (essential for Vercel/cloud WSGI servers)."""
    global _db_initialized
    if not _db_initialized or not os.path.exists(DATABASE_NAME):
        init_db()
        _db_initialized = True


# ------------------------------------------------------------------------------
# ACCESS CONTROL & FEE CALCULATION HELPERS
# ------------------------------------------------------------------------------
def role_required(required_role=None):
    """Protect routes so only logged-in users (with matching role) can access them."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                flash("Please log in to access this page.", "warning")
                return redirect(url_for('login'))
            if required_role and session.get('role') != required_role:
                flash("Access denied for your account role.", "danger")
                return redirect(url_for('admin_dashboard' if session.get('role') == 'admin' else 'student_dashboard'))
            return f(*args, **kwargs)
        return wrapper
    return decorator


def format_fee_summary(total_fee, paid_fee, description="Not Assigned", academic_year="N/A"):
    """Compute pending balance and status from total and paid amounts."""
    total_fee = float(total_fee or 0.0)
    paid_fee = float(paid_fee or 0.0)
    pending_fee = max(0.0, total_fee - paid_fee)

    if total_fee == 0.0:
        status = "Not Assigned"
    elif pending_fee == 0.0:
        status = "Paid"
    elif paid_fee > 0.0:
        status = "Partial"
    else:
        status = "Pending"

    return {
        'total_fee': total_fee,
        'paid_fee': paid_fee,
        'pending_fee': pending_fee,
        'status': status,
        'description': description or "Not Assigned",
        'academic_year': academic_year or "N/A"
    }


def calculate_student_fees(student_id):
    """Fetch a single student's fee summary in one SQL query."""
    conn = get_db_connection()
    row = conn.execute("""
        SELECT COALESCE(f.total_fee, 0.0) AS total_fee,
               COALESCE(f.description, 'Not Assigned') AS description,
               COALESCE(f.academic_year, 'N/A') AS academic_year,
               COALESCE(SUM(CASE WHEN p.status = 'Success' THEN p.amount ELSE 0 END), 0.0) AS paid_fee
        FROM users u
        LEFT JOIN fees f ON u.student_id = f.student_id
        LEFT JOIN payments p ON u.student_id = p.student_id
        WHERE u.student_id = ?
        GROUP BY u.student_id
    """, (student_id,)).fetchone()
    conn.close()

    if not row:
        return format_fee_summary(0.0, 0.0)
    return format_fee_summary(row['total_fee'], row['paid_fee'], row['description'], row['academic_year'])


def get_students_with_fees(search_query=""):
    """Fetch all students and their computed fee status in a single SQL query."""
    conn = get_db_connection()
    sql = """
        SELECT u.student_id, u.name, u.email, u.course,
               COALESCE(f.total_fee, 0.0) AS total_fee,
               COALESCE(f.description, 'Not Assigned') AS description,
               COALESCE(f.academic_year, 'N/A') AS academic_year,
               COALESCE(SUM(CASE WHEN p.status = 'Success' THEN p.amount ELSE 0 END), 0.0) AS paid_fee
        FROM users u
        LEFT JOIN fees f ON u.student_id = f.student_id
        LEFT JOIN payments p ON u.student_id = p.student_id
        WHERE u.role = 'student'
    """
    params = []
    if search_query:
        like = f"%{search_query}%"
        sql += " AND (u.name LIKE ? OR u.student_id LIKE ? OR u.email LIKE ?)"
        params = [like, like, like]

    sql += " GROUP BY u.student_id ORDER BY u.student_id ASC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()

    students = []
    for r in rows:
        summary = format_fee_summary(r['total_fee'], r['paid_fee'], r['description'], r['academic_year'])
        students.append({
            'student_id': r['student_id'],
            'name': r['name'],
            'email': r['email'],
            'course': r['course'],
            **summary
        })
    return students


# ------------------------------------------------------------------------------
# HOME & AUTHENTICATION ROUTES
# ------------------------------------------------------------------------------
@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('admin_dashboard' if session.get('role') == 'admin' else 'student_dashboard'))
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('home'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        course = request.form.get('course', '').strip()
        dob = request.form.get('dob', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not all([name, email, course, password]):
            flash("All fields are required. Please fill out the complete form.", "danger")
            return render_template('register.html', name=name, email=email, course=course, dob=dob)
        if password != confirm_password:
            flash("Passwords do not match. Please re-enter carefully.", "danger")
            return render_template('register.html', name=name, email=email, course=course, dob=dob)
        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "warning")
            return render_template('register.html', name=name, email=email, course=course, dob=dob)

        conn = get_db_connection()
        if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            conn.close()
            flash("An account with this email address already exists. Please log in.", "danger")
            return render_template('register.html', name=name, course=course, dob=dob)

        # Auto-generate next sequential Student ID (STU001, STU002, ...)
        last = conn.execute("SELECT student_id FROM users WHERE role = 'student' ORDER BY id DESC LIMIT 1").fetchone()
        next_num = int(last['student_id'].replace("STU", "")) + 1 if last and last['student_id'] else 1
        new_student_id = f"STU{next_num:03d}"

        conn.execute(
            "INSERT INTO users (role, student_id, name, email, course, dob, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ('student', new_student_id, name, email, course, dob, generate_password_hash(password), datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        conn.close()

        flash(f"Registration successful! Your Student ID is {new_student_id}. Please log in.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('home'))

    if request.method == 'POST':
        identifier = request.form.get('login_identifier', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'student')

        if not identifier or not password:
            flash("Please enter both username/email/ID and password.", "danger")
            return render_template('login.html', selected_role=role, login_identifier=identifier)

        conn = get_db_connection()
        if role == 'admin':
            user = conn.execute(
                "SELECT * FROM users WHERE role = 'admin' AND (email = ? OR email LIKE ? OR ? = 'admin')",
                (identifier.lower(), f"{identifier.lower()}%", identifier.lower())
            ).fetchone()
        else:
            user = conn.execute(
                "SELECT * FROM users WHERE role = 'student' AND (student_id = ? OR email = ?)",
                (identifier.upper(), identifier.lower())
            ).fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            for key in ('name', 'email', 'role', 'student_id', 'course', 'dob'):
                session[key] = user[key]
            session['user_id'] = user['id']
            flash(f"Welcome back, {user['name']}!", "success")
            return redirect(url_for('admin_dashboard' if user['role'] == 'admin' else 'student_dashboard'))

        flash("Invalid credentials or incorrect role selected. Please try again.", "danger")
        return render_template('login.html', selected_role=role, login_identifier=identifier)

    return render_template('login.html', selected_role='student')


@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for('login'))


# ------------------------------------------------------------------------------
# STUDENT DASHBOARD & SIMULATED RAZORPAY PAYMENT ROUTES
# ------------------------------------------------------------------------------
@app.route('/student/dashboard')
@role_required('student')
def student_dashboard():
    student_id = session.get('student_id')
    conn = get_db_connection()
    payments = conn.execute("SELECT * FROM payments WHERE student_id = ? ORDER BY id DESC", (student_id,)).fetchall()
    conn.close()
    return render_template('student_dashboard.html', fee=calculate_student_fees(student_id), payments=payments)


@app.route('/student/pay', methods=['GET', 'POST'])
@role_required('student')
def pay_fee():
    student_id = session.get('student_id')
    fee_summary = calculate_student_fees(student_id)

    if request.method == 'POST':
        if fee_summary['total_fee'] <= 0:
            flash("No fee has been assigned to your account yet. Payments are disabled.", "warning")
            return render_template('pay_fee.html', fee=fee_summary)
        if fee_summary['pending_fee'] <= 0:
            flash("All your fees are already fully paid! Remaining balance is ₹0.", "info")
            return render_template('pay_fee.html', fee=fee_summary)

        try:
            amount = float(request.form.get('amount', '').strip())
        except (ValueError, TypeError):
            flash("Please enter a valid numeric amount to pay.", "danger")
            return render_template('pay_fee.html', fee=fee_summary)

        if amount <= 0:
            flash("Payment amount must be greater than ₹0.", "danger")
            return render_template('pay_fee.html', fee=fee_summary)
        if amount > fee_summary['pending_fee']:
            flash(f"Amount cannot exceed your pending balance of ₹{fee_summary['pending_fee']:,.2f}.", "danger")
            return render_template('pay_fee.html', fee=fee_summary)

        # Real Razorpay order creation (client.order.create(...)) goes here in production
        session['active_payment_order'] = {
            'order_id': f"order_sim_{uuid.uuid4().hex[:12]}",
            'amount': amount,
            'student_id': student_id,
            'student_name': session.get('name'),
            'student_email': session.get('email')
        }
        return redirect(url_for('payment_gateway'))

    return render_template('pay_fee.html', fee=fee_summary)


@app.route('/student/payment-gateway')
@role_required('student')
def payment_gateway():
    order = session.get('active_payment_order')
    if not order:
        flash("No active payment session found. Please start payment from dashboard.", "warning")
        return redirect(url_for('student_dashboard'))
    return render_template('payment_gateway.html', order=order)


@app.route('/student/payment-process', methods=['POST'])
@role_required('student')
def process_payment():
    order = session.get('active_payment_order')
    if not order:
        flash("Session expired or payment not found.", "danger")
        return redirect(url_for('student_dashboard'))

    payment_method = request.form.get('payment_method', 'UPI / Online Transfer')
    amount = float(order['amount'])
    payment_id = f"pay_sim_{uuid.uuid4().hex[:10]}"
    receipt_no = f"REC{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(10, 99)}"

    conn = get_db_connection()
    conn.execute(
        "INSERT INTO payments (student_id, amount, payment_method, payment_id, receipt_no, status, payment_date) VALUES (?, ?, ?, ?, ?, 'Success', ?)",
        (order['student_id'], amount, payment_method, payment_id, receipt_no, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()

    session.pop('active_payment_order', None)
    flash(f"Payment of ₹{amount:,.2f} completed successfully! Receipt generated below.", "success")
    return redirect(url_for('view_receipt', receipt_no=receipt_no))


@app.route('/student/payment-cancel')
@role_required('student')
def cancel_payment():
    session.pop('active_payment_order', None)
    flash("Payment was cancelled. No amount was deducted.", "info")
    return redirect(url_for('student_dashboard'))


@app.route('/receipt/<receipt_no>')
@role_required()
def view_receipt(receipt_no):
    conn = get_db_connection()
    receipt = conn.execute("""
        SELECT p.*, u.name AS student_name, u.course, u.email
        FROM payments p JOIN users u ON p.student_id = u.student_id
        WHERE p.receipt_no = ?
    """, (receipt_no,)).fetchone()
    conn.close()

    if not receipt:
        flash("Receipt not found.", "danger")
        return redirect(url_for('home'))
    if session.get('role') == 'student' and receipt['student_id'] != session.get('student_id'):
        flash("Access denied. You can only view your own payment receipts.", "danger")
        return redirect(url_for('student_dashboard'))

    return render_template('receipt.html', receipt=receipt, fee=calculate_student_fees(receipt['student_id']))


# ------------------------------------------------------------------------------
# ADMIN DASHBOARD, FEE MANAGEMENT & REPORTS
# ------------------------------------------------------------------------------
@app.route('/admin/dashboard')
@role_required('admin')
def admin_dashboard():
    search_query = request.args.get('search', '').strip()
    students_list = get_students_with_fees(search_query)

    conn = get_db_connection()
    totals = conn.execute("""
        SELECT
            (SELECT COUNT(*) FROM users WHERE role = 'student') AS total_students,
            (SELECT COALESCE(SUM(total_fee), 0.0) FROM fees) AS total_assigned,
            (SELECT COALESCE(SUM(amount), 0.0) FROM payments WHERE status = 'Success') AS total_collected
    """).fetchone()
    conn.close()

    stats = {
        'total_students': totals['total_students'],
        'total_assigned': float(totals['total_assigned']),
        'total_collected': float(totals['total_collected']),
        'total_pending': max(0.0, float(totals['total_assigned']) - float(totals['total_collected']))
    }
    return render_template('admin_dashboard.html', students=students_list, search_query=search_query, stats=stats)


@app.route('/admin/manage-fee/<student_id>', methods=['GET', 'POST'])
@role_required('admin')
def manage_fee(student_id):
    conn = get_db_connection()
    student = conn.execute("SELECT * FROM users WHERE student_id = ? AND role = 'student'", (student_id,)).fetchone()
    if not student:
        conn.close()
        flash("Student record not found.", "danger")
        return redirect(url_for('admin_dashboard'))

    fee_record = conn.execute("SELECT * FROM fees WHERE student_id = ?", (student_id,)).fetchone()
    paid_row = conn.execute("SELECT COALESCE(SUM(amount), 0.0) AS total_paid FROM payments WHERE student_id = ? AND status = 'Success'", (student_id,)).fetchone()
    already_paid = float(paid_row['total_paid'])

    if request.method == 'POST':
        description = request.form.get('description', '').strip()
        academic_year = request.form.get('academic_year', '').strip()
        try:
            total_fee = float(request.form.get('total_fee', '').strip())
        except (ValueError, TypeError):
            conn.close()
            flash("Please enter a valid numeric value for Total Fee.", "danger")
            return render_template('manage_fee.html', student=student, fee=fee_record, already_paid=already_paid)

        if total_fee <= 0:
            conn.close()
            flash("Total Fee must be greater than ₹0.", "danger")
            return render_template('manage_fee.html', student=student, fee=fee_record, already_paid=already_paid)
        if total_fee < already_paid:
            conn.close()
            flash(f"Total Fee cannot be less than ₹{already_paid:,.2f} because the student has already paid that amount.", "danger")
            return render_template('manage_fee.html', student=student, fee=fee_record, already_paid=already_paid)

        now_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if fee_record:
            conn.execute(
                "UPDATE fees SET total_fee = ?, description = ?, academic_year = ?, updated_at = ? WHERE student_id = ?",
                (total_fee, description, academic_year, now_time, student_id)
            )
            flash(f"Fee structure for {student['name']} ({student_id}) updated successfully!", "success")
        else:
            conn.execute(
                "INSERT INTO fees (student_id, total_fee, description, academic_year, updated_at) VALUES (?, ?, ?, ?, ?)",
                (student_id, total_fee, description, academic_year, now_time)
            )
            flash(f"Fee structure for {student['name']} ({student_id}) assigned successfully!", "success")

        conn.commit()
        conn.close()
        return redirect(url_for('admin_dashboard'))

    conn.close()
    return render_template('manage_fee.html', student=student, fee=fee_record, already_paid=already_paid)


@app.route('/admin/transactions')
@role_required('admin')
def admin_transactions():
    conn = get_db_connection()
    transactions = conn.execute("""
        SELECT p.*, u.name AS student_name, u.course
        FROM payments p JOIN users u ON p.student_id = u.student_id
        ORDER BY p.id DESC
    """).fetchall()
    conn.close()
    return render_template('admin_transactions.html', transactions=transactions)


@app.route('/admin/pending-dues')
@role_required('admin')
def admin_pending_dues():
    dues_list = [s for s in get_students_with_fees() if s['pending_fee'] > 0]
    total_dues_sum = sum(s['pending_fee'] for s in dues_list)
    return render_template('admin_dues.html', dues=dues_list, total_dues_sum=total_dues_sum)


if __name__ == '__main__':
    init_db()
    print("College Fee Management System running at http://127.0.0.1:5000")
    app.run(debug=True, host='127.0.0.1', port=5000)
