# 🎓 College Fee Management and Payment Tracking System

A complete, beginner-friendly, and fully connected web application built with **Python (Flask)**, **HTML5**, **CSS3**, and **SQLite3**. 

Designed as a first-year college project to solve manual fee collection problems: long bank queues, calculation mistakes, duplicate entries, lost receipts, and lack of real-time balance transparency for students and administration.

---

## 📌 Important Rule & Default Admin Credentials

> [!IMPORTANT]
> **The database starts completely EMPTY.**
> - **No sample students**, **no dummy fees**, and **no fake payments** are pre-loaded.
> - The **ONLY** account created automatically on first run is one default administrator account so that you can immediately log into the admin portal:
>   - **Admin Username / Email:** `admin` or `admin@college.edu`
>   - **Admin Password:** `admin123`
>   - **Role:** Administrator

All student accounts, fee structures, and payments are created dynamically by you as you test the project.

---

## 🚀 Key Features (In Methodology Order)

1. **User Login & Session Protection**:
   - Separate login portals for **Student** and **Administrator**.
   - Secure password hashing using `werkzeug.security` (`generate_password_hash` & `check_password_hash`).
   - Route-level session access protection: students cannot access admin pages, and vice-versa.
   - Secure logout that terminates session state.

2. **Student Registration & Auto ID Generation**:
   - Students register with Full Name, Email, Degree/Course, and Password.
   - System automatically assigns a unique Student ID (e.g., `STU001`, `STU002`, `STU003`).
   - Enforces unique email constraint (duplicate registrations are blocked).

3. **Fee Structure Management (Admin)**:
   - Admin assigns and updates the fee breakdown per student (e.g., Tuition, Lab, Exam, Library fees).
   - Validates that total fee cannot be negative or lower than any amount already paid.

4. **Automatic Real-Time Fee Calculation**:
   - Automatically computes:
     $$\text{Pending Balance} = \text{Total Assigned Fee} - \text{Total Paid Fee}$$
   - Status badges are updated on the fly:
     - `Not Assigned` (Total fee is 0)
     - `Pending` (Unpaid, Paid = 0)
     - `Partial` (Paid > 0 and Pending > 0)
     - `Paid` (Pending = 0)
   - Never asks the user to calculate or type balances manually.

5. **Online Payment (Simulated Razorpay Flow)**:
   - Student clicks "Pay Fees" and enters an amount.
   - Strict validation: Amount must be $> 0$ and cannot exceed the pending balance.
   - Multi-step checkout matching real Razorpay:
     1. **Order Creation:** Generates a unique order reference (`order_sim_...`).
     2. **Payment Checkout Modal:** Displays merchant name, order ID, amount, and payment options (**UPI**, **Debit/Credit Card**, **Net Banking**).
     3. **Payment Capture:** Generates a verified transaction ID (`pay_sim_...`) and official receipt number.
   - Structured comments in `app.py` clearly highlight where production Razorpay API keys (`KEY_ID`, `KEY_SECRET`) and checkout scripts belong.

6. **Official Digital Receipt Generation**:
   - Generates an official, computer-verified college payment receipt.
   - Displays Receipt Number, Student ID, Student Name, Course, Amount Paid, Payment Method, Date/Time, and Remaining Balance Due.
   - Includes a **"Print / Save as PDF"** button utilizing clean CSS print stylesheets (`@media print`) for instant PDF export without extra software.

7. **SQLite Database Storage**:
   - Uses Python's native `sqlite3` module (zero external database configuration required).
   - Clean relational structure across 3 tables: `users`, `fees`, and `payments`.

8. **Admin Dashboard & Analytics**:
   - Quick statistics cards: Total Students, Total Fees Assigned, Total Fees Collected, Total Pending Dues.
   - Student list with live fee status badges.
   - Instant search bar by Student Name or Student ID.
   - Dedicated **Pending Dues Report** for collection follow-ups.
   - Chronological **All Transactions History** across the institution.

---

## 📁 Project Folder Structure

```text
python el/
│
├── app.py                     # Main Flask backend with line-by-line comments
├── test_app.py                # Automated end-to-end verification test suite
├── requirements.txt           # Python dependencies (Flask >= 3.0.0)
├── .gitignore                 # Files excluded from Git version control
├── README.md                  # Comprehensive documentation & Viva guide
│
├── static/
│   └── css/
│       └── style.css          # Responsive CSS styles & printable receipt stylesheet
│
└── templates/
    ├── base.html              # Base layout with navbar, alerts & footer
    ├── index.html             # Landing page introducing the portal
    ├── login.html             # Role-based login (Student / Admin)
    ├── register.html          # Student registration with auto-assigned ID
    ├── student_dashboard.html # Student portal: fee cards & payment history
    ├── pay_fee.html           # Payment amount input & balance validation
    ├── payment_gateway.html   # Simulated Razorpay checkout page
    ├── receipt.html           # Digital fee receipt with print/save as PDF
    ├── admin_dashboard.html   # Admin overview: stats, search & student table
    ├── manage_fee.html        # Admin form to assign/update fee structures
    ├── admin_transactions.html# Admin view of all college transactions
    └── admin_dues.html        # Admin report of students with pending balances
```

---

## 🛠️ Step-by-Step Instructions to Run in VS Code

### Step 1: Open the Project in Visual Studio Code
1. Launch **Visual Studio Code**.
2. Click **File** > **Open Folder...**
3. Select this folder: `c:\Users\svesk\OneDrive\Desktop\CODING\python el`.
4. Open the integrated terminal in VS Code:
   - Keyboard shortcut: <kbd>Ctrl</kbd> + <kbd>`</kbd> (Backtick)
   - Or click **Terminal** > **New Terminal** in the top menu.

---

### Step 2: Create and Activate a Virtual Environment
In the VS Code terminal (PowerShell or Bash):

**On Windows (PowerShell):**
```powershell
# 1. Create a virtual environment named 'venv'
python -m venv venv

# 2. Activate the virtual environment
.\venv\Scripts\Activate.ps1
```
*(If PowerShell shows an execution policy warning, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and re-run activate).*

**On Windows (Command Prompt - cmd):**
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

**On macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

---

### Step 3: Install Required Dependencies
Install Flask from `requirements.txt`:
```bash
pip install -r requirements.txt
```
*(Note: `sqlite3`, `hashlib`, `datetime`, and `uuid` are standard Python libraries and do not need extra pip installation).*

---

### Step 4: Run the Application
Start the Flask development server:
```bash
python app.py
```

You will see output similar to:
```text
========================================================
 College Fee Management System is running!
 Access URL: http://127.0.0.1:5000
 Default Admin: admin@college.edu or admin / admin123
========================================================
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
```

---

### Step 5: Open in Google Chrome or Any Browser
Open your browser and navigate to:
```text
http://127.0.0.1:5000
```

---

## 🧪 How to Test Each Feature (Test Walkthrough)

Follow this quick guide to experience and demonstrate the entire system:

### 1. Test Administrator Login (Empty Database)
1. On the home page, click **Login** in the top navigation.
2. Select the **Administrator** role.
3. Enter Username: `admin` and Password: `admin123`.
4. Click **Sign In**.
5. Notice the Admin Dashboard:
   - Statistics show `Total Students: 0`, `Total Fees: ₹0.00`, `Total Collected: ₹0.00`.
   - The student table displays an empty state: *"The database is currently empty. No students have registered yet."*

### 2. Test Student Registration (Auto ID & Uniqueness)
1. Click **Logout** from the top right.
2. Click **Student Register** in the navbar.
3. Register a student:
   - Full Name: `Rahul Sharma`
   - Email: `rahul@college.edu`
   - Course: `B.Tech Computer Science`
   - Password: `password123`
   - Confirm Password: `password123`
4. Click **Register Student Account**.
5. Notice the flash message: **"Registration successful! Your Student ID is STU001. Please log in."**
6. *(Optional test)*: Try registering again with `rahul@college.edu` — the system blocks duplicate emails!

### 3. Test Student Login (Before Fee Assignment)
1. Select **Student** role on the login page.
2. Enter Student ID `STU001` (or email `rahul@college.edu`) and password `password123`.
3. The Student Dashboard opens:
   - Shows Student ID `STU001` badge and course details.
   - Status badge shows **"Fee Not Assigned"**.
   - Friendly notice appears: *"No fee has been assigned yet. Please contact college administration..."*
   - Payment history displays *"No payments made yet"*.
   - Click **Logout**.

### 4. Admin Assigns Fee Structure
1. Log back in as **Administrator** (`admin` / `admin123`).
2. You will now see `Rahul Sharma (STU001)` in the student table with status `Not Assigned`.
3. Click the **➕ Assign Fee** button.
4. Fill in the fee details:
   - Total Fee: `60000`
   - Description: `Tuition: 45000, Lab: 10000, Exam: 5000`
   - Academic Year: `2026-2027`
5. Click **Save Fee Structure**.
6. The Admin Dashboard updates immediately:
   - Total Fees Assigned: `₹60,000.00`
   - Total Pending Dues: `₹60,000.00`
   - Status for Rahul updates to **Pending** (red badge).
7. Log out of Admin.

### 5. Student Makes a Partial Online Payment (Simulated Razorpay)
1. Log in as student `STU001` / `password123`.
2. Notice the Student Dashboard:
   - Total Fee Assigned: `₹60,000.00`
   - Fee Paid: `₹0.00`
   - Remaining Balance Due: `₹60,000.00`
   - Status: **Payment Pending**.
3. Click the green **💳 Pay Fees Now (₹60,000.00)** button.
4. Try entering `70000` (exceeds balance) &rarr; system rejects with an error.
5. Enter a partial amount: `25000`. Click **Proceed to Payment Gateway**.
6. The **Simulated Razorpay Checkout Page** loads:
   - Shows Order ID (`order_sim_...`), Merchant Name (*Apex Institute of Technology*), and Amount: `₹25,000.00`.
   - Select payment method: **UPI**, **Debit/Credit Card**, or **Net Banking**.
   - Click **Authorize & Pay ₹25,000.00**.

### 6. Official Digital Receipt Generation
1. Immediately upon payment completion, the **Official Fee Payment Receipt** is displayed:
   - Unique Receipt Number (e.g., `REC20261124...`).
   - Transaction ID (`pay_sim_...`).
   - Student info, Course, and Payment Method.
   - Amount Paid: `₹25,000.00`.
   - **Remaining Pending Balance: `₹35,000.00`**.
   - Official digital verification stamp.
2. Click **🖨️ Print / Save as PDF**:
   - The browser print window opens cleanly with header and buttons hidden, allowing one-click PDF export!
3. Click **Back to Student Dashboard**:
   - Status has now changed to **Partially Paid** (yellow badge).
   - Remaining Balance: `₹35,000.00`.
   - The payment is logged in the **Payment History** table with a link to view/print the receipt anytime.

### 7. Completing Remaining Balance & Checking Admin Reports
1. Click **Pay Fees Now** again, enter the remaining `35000`, and complete payment.
2. The dashboard updates to **Fully Paid** (green badge) and Remaining Balance shows `₹0.00`. The Pay button displays **"All Dues Cleared"**.
3. Log out and sign in as **Admin**:
   - Total Collected: `₹60,000.00`. Total Pending: `₹0.00`.
   - Check **Pending Dues**: displays *"No pending dues found! All registered students have cleared their balances."*
   - Check **All Transactions**: lists both payments with receipt numbers and amounts.
   - Use the **Search Bar**: search for `Rahul` or `STU001` to filter records instantly.

---

## 💡 Viva / Presentation Explanation Guide

Use this section to prepare for your project viva, practical examination, or presentation.

### 1. How Frontend, Backend, and Database Connect
```mermaid
flowchart LR
    A["Frontend\n(HTML5 / CSS3 / Jinja2)"] -- "1. HTTP Request (GET/POST)\n(Form submit / Button click)" --> B["Backend\n(Python Flask - app.py)"]
    B -- "2. SQL Query (SELECT/INSERT/UPDATE)\n(via sqlite3 cursor)" --> C[("Database\n(SQLite - fees.db)")]
    C -- "3. Query Results\n(Rows / Records)" --> B
    B -- "4. Render Template with Data\n(HTML + Flash Messages)" --> A
```

- **Frontend (HTML/CSS)**: The user interface where students and administrators view data and submit forms. Uses **Jinja2 templating** (`{{ fee.total_fee }}`, `{% if %}`, `{% for %}`) to inject dynamic backend data directly into HTML.
- **Backend (Python Flask)**: Acts as the central controller. Handles routing (URL endpoints like `/login`, `/student/pay`), enforces business logic (validating amounts, generating Student IDs), and manages user sessions (`session['user_id']`).
- **Database (SQLite)**: A lightweight, serverless relational database stored as a single file (`fees.db`). It persists student credentials, fee structures, and transaction records.

---

### 2. Frequently Asked Viva Questions & Answers

#### Q1: Why use SQLite instead of MySQL or PostgreSQL?
> **Answer:** SQLite is embedded directly into Python through the standard library `sqlite3`. It requires zero server setup, zero configuration files, and zero port management. For a college fee portal prototype, it creates the database file (`fees.db`) automatically and runs reliably on any computer.

#### Q2: How is password security maintained?
> **Answer:** Passwords are never stored in plain text. When a student registers, we use `werkzeug.security.generate_password_hash()`, which applies a cryptographic salted hash algorithm (PBKDF2/SHA-256). During login, `check_password_hash()` compares the entered password against the stored hash without ever reversing the hash.

#### Q3: How does the application know who is logged in?
> **Answer:** We use **Flask Sessions** (`session['user_id']`, `session['role']`). When a user logs in successfully, Flask signs a cryptographically secure HTTP cookie using `app.secret_key`. On every subsequent page request, Flask reads the cookie to verify the user's identity and permissions.

#### Q4: How is the Razorpay payment gateway simulated?
> **Answer:** A real Razorpay integration requires three steps:
> 1. Backend creates an order using the Razorpay Python SDK (`client.order.create()`).
> 2. Frontend opens Razorpay Checkout modal with the Order ID.
> 3. Razorpay sends back `razorpay_payment_id` and `razorpay_signature` to verify.
>
> In our project, because real Razorpay API keys require a verified business entity, our application simulates this exact flow: it generates an order ID, displays an authentic checkout interface with payment methods (UPI, Card, Net Banking), and upon confirmation, issues a simulated payment ID (`pay_sim_...`) and stores the transaction. Comments in `app.py` show where real API keys belong.

#### Q5: How is the unique Student ID generated?
> **Answer:** When a student registers, the system queries the `users` table for the highest existing student number (`SELECT student_id FROM users WHERE role = 'student' ORDER BY id DESC LIMIT 1`). It increments the integer by 1 and formats it with leading zeros (e.g. `STU001`, `STU002`), guaranteeing sequential, collision-free IDs.

#### Q6: Why avoid heavy ORMs (like SQLAlchemy) or JavaScript frameworks (like React)?
> **Answer:** As a first-year project, keeping the code procedural with raw SQL queries (`SELECT`, `INSERT`, `UPDATE`) and standard server-side rendered HTML makes the logic 100% transparent. Any examiner can read `app.py` and immediately trace how HTTP requests interact with SQLite tables.

---

## 📦 Automated Test Suite

An automated test script `test_app.py` is included to verify all routes, calculations, and security constraints:
```bash
python test_app.py
```
This tests:
- Database initialization and default admin creation
- Student registration and duplicate email blocking
- Automatic ID assignment (`STU001`, `STU002`)
- Fee structure assignment by admin
- Over-payment and zero-payment rejection
- Simulated Razorpay order creation and payment capture
- Receipt generation and remaining balance accuracy
- Status transitions: `Not Assigned` &rarr; `Pending` &rarr; `Partial` &rarr; `Paid`
- Admin search, transactions log, and pending dues report

---

## 👨‍💻 Project Metadata
- **Project Name:** Fee Management and Payment Tracking System
- **Academic Level:** First-Year Engineering / Diploma / BCA / B.Sc Computer Science
- **Language:** Python 3.10+
- **Framework:** Flask 3.x
- **Database:** SQLite 3
- **Frontend:** HTML5, CSS3, Jinja2
