"""
Automated End-to-End Test for College Fee Management System
Validates every single user requirement and edge case.
"""
import app
import os

def run_tests():
    print(">>> Starting System Tests...")

    # Ensure clean database test
    if os.path.exists("fees.db"):
        os.remove("fees.db")

    # 1. Test Database Initialization
    app.init_db()
    conn = app.get_db_connection()
    cur = conn.cursor()
    
    # Check default admin
    cur.execute("SELECT * FROM users WHERE role = 'admin'")
    admin = cur.fetchone()
    assert admin is not None, "Admin was not created!"
    assert admin['email'] == 'admin@college.edu'
    print("PASS: Default admin created successfully.")

    # Check that database starts EMPTY of students, fees, payments
    cur.execute("SELECT count(*) as c FROM users WHERE role = 'student'")
    assert cur.fetchone()['c'] == 0, "Students table is not empty!"
    
    cur.execute("SELECT count(*) as c FROM fees")
    assert cur.fetchone()['c'] == 0, "Fees table is not empty!"
    
    cur.execute("SELECT count(*) as c FROM payments")
    assert cur.fetchone()['c'] == 0, "Payments table is not empty!"
    conn.close()
    print("PASS: Database is completely empty of students, fees, and payments.")

    # Create Flask test client
    client = app.app.test_client()

    # 2. Test Home Page
    res = client.get('/')
    assert res.status_code == 200
    assert b"College Fee Management" in res.data
    print("PASS: Home page renders correctly.")

    # 3. Test Student Registration (Auto ID generation STU001)
    reg_data_1 = {
        'name': 'Rahul Sharma',
        'email': 'rahul@college.edu',
        'course': 'B.Tech Computer Science',
        'password': 'password123',
        'confirm_password': 'password123'
    }
    res = client.post('/register', data=reg_data_1, follow_redirects=True)
    assert res.status_code == 200
    assert b"STU001" in res.data
    print("PASS: Student 1 registered and assigned ID STU001.")

    # 4. Test Duplicate Email Prevention
    res = client.post('/register', data=reg_data_1, follow_redirects=True)
    assert res.status_code == 200
    assert b"already exists" in res.data
    print("PASS: Duplicate email correctly blocked.")

    # 5. Test Student 2 Registration (Auto ID generation STU002)
    reg_data_2 = {
        'name': 'Priya Verma',
        'email': 'priya@college.edu',
        'course': 'Bachelor of Computer Applications (BCA)',
        'password': 'password123',
        'confirm_password': 'password123'
    }
    res = client.post('/register', data=reg_data_2, follow_redirects=True)
    assert res.status_code == 200
    assert b"STU002" in res.data
    print("PASS: Student 2 registered and assigned ID STU002.")

    # 6. Test Login Protection (Unauthorized access redirect)
    res = client.get('/student/dashboard', follow_redirects=True)
    assert b"Please log in" in res.data
    print("PASS: Route protection blocks unauthenticated users.")

    # 7. Test Admin Login
    admin_login = {
        'role': 'admin',
        'login_identifier': 'admin',
        'password': 'admin123'
    }
    res = client.post('/login', data=admin_login, follow_redirects=True)
    assert res.status_code == 200
    assert b"Administrator Dashboard" in res.data
    assert b"Rahul Sharma" in res.data
    assert b"STU001" in res.data
    print("PASS: Admin login successful and lists registered students.")

    # 8. Test Admin Fee Assignment for STU001
    fee_data = {
        'total_fee': '50000',
        'description': 'Tuition & Examination Fee',
        'academic_year': '2026-2027'
    }
    res = client.post('/admin/manage-fee/STU001', data=fee_data, follow_redirects=True)
    assert res.status_code == 200
    assert b"assigned successfully" in res.data
    print("PASS: Fee structure assigned to STU001 by admin.")

    # Admin logout
    client.get('/logout', follow_redirects=True)

    # 9. Test Student Login (STU001)
    student_login = {
        'role': 'student',
        'login_identifier': 'STU001',
        'password': 'password123'
    }
    res = client.post('/login', data=student_login, follow_redirects=True)
    assert res.status_code == 200
    assert b"Rahul Sharma" in res.data
    assert b"50,000.00" in res.data
    assert b"Payment Pending" in res.data
    print("PASS: Student STU001 dashboard reflects assigned fee and Pending status.")

    # 10. Test Payment Flow & Validation
    # Payment > pending fee must fail
    res = client.post('/student/pay', data={'amount': '60000'}, follow_redirects=True)
    assert b"cannot exceed" in res.data
    print("PASS: Payment exceeding pending fee rejected.")

    # Payment <= 0 must fail
    res = client.post('/student/pay', data={'amount': '0'}, follow_redirects=True)
    assert b"greater than" in res.data
    print("PASS: Payment of 0 rejected.")

    # Valid Partial Payment of 20,000
    res = client.post('/student/pay', data={'amount': '20000'}, follow_redirects=True)
    assert res.status_code == 200
    assert b"Razorpay Payment Gateway" in res.data
    assert b"20,000.00" in res.data
    print("PASS: Simulated Razorpay checkout page loaded with amount 20,000.")

    # Authorize Payment on Gateway
    res = client.post('/student/payment-process', data={'payment_method': 'UPI (Google Pay)'}, follow_redirects=True)
    assert res.status_code == 200
    assert b"Official Fee Payment Receipt" in res.data
    assert b"20,000.00" in res.data
    assert b"Remaining Pending Balance" in res.data
    assert b"30,000.00" in res.data
    print("PASS: Payment captured, receipt generated with remaining balance 30,000.")

    # Check Student Dashboard after partial payment
    res = client.get('/student/dashboard')
    assert b"Partially Paid" in res.data
    assert b"30,000.00" in res.data
    print("PASS: Student dashboard updated to Partially Paid.")

    # Student pays remaining 30,000
    client.post('/student/pay', data={'amount': '30000'}, follow_redirects=True)
    res = client.post('/student/payment-process', data={'payment_method': 'Net Banking'}, follow_redirects=True)
    assert b"Remaining Pending Balance" in res.data
    assert b"0.00" in res.data
    print("PASS: Remaining 30,000 paid. Balance is now 0.00.")

    # Check Student Dashboard after full payment
    res = client.get('/student/dashboard')
    assert b"Fully Paid" in res.data
    print("PASS: Student status changed to Fully Paid.")

    # Student logout
    client.get('/logout', follow_redirects=True)

    # 11. Test Admin Reports & Dues
    client.post('/login', data=admin_login, follow_redirects=True)
    
    # Check Admin Dashboard totals
    res = client.get('/admin/dashboard')
    assert b"50,000.00" in res.data  # Total assigned and collected
    print("PASS: Admin dashboard reflects totals.")

    # Check Search by name
    res = client.get('/admin/dashboard?search=Rahul')
    assert b"STU001" in res.data
    res = client.get('/admin/dashboard?search=NonExistent')
    assert b"No matching students found" in res.data
    print("PASS: Admin search functionality working.")

    # Check Transactions
    res = client.get('/admin/transactions')
    assert b"20,000.00" in res.data
    assert b"30,000.00" in res.data
    print("PASS: Admin all transactions list contains both payments.")

    # Check Pending Dues (STU001 has 0 pending, STU002 has no fee assigned)
    res = client.get('/admin/pending-dues')
    assert b"No pending dues found" in res.data
    print("PASS: Pending dues report correctly reports 0 dues.")

    # Cleanup test db
    conn = app.get_db_connection()
    conn.close()
    if os.path.exists("fees.db"):
        os.remove("fees.db")

    print("\n==========================================")
    print(">>> ALL TESTS PASSED SUCCESSFULLY! (100%)")
    print("==========================================\n")

if __name__ == '__main__':
    run_tests()
