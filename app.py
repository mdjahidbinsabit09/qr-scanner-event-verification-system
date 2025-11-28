import os
import sqlite3
import qrcode
import base64
from io import BytesIO
from flask import Flask, render_template_string, request, send_file, redirect, url_for, session

app = Flask(__name__)
app.secret_key = 'super_secret_key_secure_event'  # Session er jonno secret key lagbe

# --- HOSTINGER CONFIGURATION ---
# Database file path absolute hote hobe, noito server khuje pabe na
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'event_database.db')

# --- CREDENTIALS ---
# Admin Credentials
ADMIN_USERNAME = 'devsabit'
ADMIN_PASSWORD = 'devdisable910@'

# Accounting/Staff Credentials (Add Info + Scan + Actions)
ACC_USERNAME = 'accounting'
ACC_PASSWORD = 'accakib'

# Database Setup (SQLite)
# Update: 'timeout=15' add kora hoyeche jate 30 jon user eksathe use korle DB locked error na dey
def get_db_connection():
    conn = sqlite3.connect(DB_PATH, timeout=15) # Wait up to 15 seconds for lock to clear
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    # Table create kora hocche (with new columns)
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT,
                  phone TEXT,
                  registration_number TEXT,
                  photo TEXT,
                  entry_status INTEGER DEFAULT 0,
                  gift_status INTEGER DEFAULT 0,
                  lunch_status INTEGER DEFAULT 0,
                  snacks_status INTEGER DEFAULT 0)''')
    
    # Settings table for Registration Toggle
    c.execute('''CREATE TABLE IF NOT EXISTS settings
                 (name TEXT PRIMARY KEY, value TEXT)''')
    # Default Registration ON ('1')
    c.execute("INSERT OR IGNORE INTO settings (name, value) VALUES ('reg_status', '1')")
    
    # Migration logic handles missing columns automatically
    try: c.execute("ALTER TABLE users ADD COLUMN registration_number TEXT")
    except sqlite3.OperationalError: pass 
    try: c.execute("ALTER TABLE users ADD COLUMN lunch_status INTEGER DEFAULT 0")
    except sqlite3.OperationalError: pass
    try: c.execute("ALTER TABLE users ADD COLUMN snacks_status INTEGER DEFAULT 0")
    except sqlite3.OperationalError: pass

    conn.commit()
    conn.close()

init_db()

# Helper function to check registration status
def is_reg_open():
    conn = get_db_connection()
    c = conn.cursor()
    try:
        c.execute("SELECT value FROM settings WHERE name='reg_status'")
        row = c.fetchone()
        return row['value'] == '1' if row else True
    except:
        return True
    finally:
        conn.close()

# --- HTML TEMPLATES (Frontend) ---

# UPDATED CSS Styles for Full Mobile View + Header & Footer
style = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Event System</title>
<style>
    /* Reset & Base Styles */
    body { 
        font-family: 'Segoe UI', sans-serif; 
        padding: 0; 
        margin: 0; 
        background: #f0f2f5; 
        text-align: center; 
        display: flex;
        flex-direction: column;
        min-height: 100vh;
    }
    
    /* Header Style */
    .app-header {
        background-color: #28a745; /* Green Background */
        color: white;
        padding: 15px;
        text-align: center;
        font-size: 22px;
        font-weight: bold;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        margin-bottom: 20px;
    }

    /* Footer Style */
    .app-footer {
        background-color: #e9ecef;
        padding: 15px;
        text-align: center;
        font-size: 13px;
        color: #555;
        margin-top: auto; /* Pushes footer to bottom */
        border-top: 1px solid #ddd;
    }
    .app-footer a {
        color: #007bff;
        text-decoration: none;
        font-weight: bold;
    }
    
    /* Container: Mobile First (Full Screen) */
    .container { 
        width: 100%; 
        max-width: 600px; 
        margin: 0 auto; 
        background: white; 
        padding: 20px; 
        flex: 1; /* Allows container to grow */
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        justify-content: flex-start; 
    }

    /* Desktop View: Card Style */
    @media (min-width: 600px) {
        .container { 
            border-radius: 15px; 
            box-shadow: 0 10px 25px rgba(0,0,0,0.1); 
            display: block; 
            margin-bottom: 40px;
            flex: 0 1 auto;
        }
    }

    /* Inputs & Buttons */
    input, button { 
        width: 100%; 
        padding: 15px; 
        margin: 10px 0; 
        border-radius: 8px; 
        border: 1px solid #ddd; 
        box-sizing: border-box; 
        font-size: 16px; /* Prevents zoom on iPhone */
    }
    
    button { background: #007bff; color: white; font-weight: bold; border: none; cursor: pointer; transition: 0.2s; }
    button:active { transform: scale(0.98); opacity: 0.9; }
    
    .btn-green { background: #28a745; }
    .btn-orange { background: #fd7e14; }
    .btn-purple { background: #6f42c1; }
    .btn-teal { background: #20c997; }
    .btn-red { background: #dc3545; }
    .btn-disabled { background: #6c757d; cursor: not-allowed; opacity: 0.7; }
    
    img { max-width: 100%; height: auto; margin-top: 15px; border-radius: 10px; }
    .alert { padding: 15px; background: #ffeeba; color: #856404; border-radius: 8px; margin-bottom: 15px; }
    h1 { color: #333; margin-bottom: 20px; font-size: 24px; }
    h2 { color: #444; font-size: 20px; }

    /* Stats CSS */
    .stats-container {
        display: flex;
        justify-content: center;
        margin-bottom: 25px;
        flex-wrap: wrap;
        gap: 15px;
    }
    .stat-box { display: flex; flex-direction: column; align-items: center; }
    .stat-circle {
        width: 65px; height: 65px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
        color: white; font-size: 18px; font-weight: bold; margin-bottom: 5px; box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    .stat-label { font-size: 12px; color: #555; font-weight: bold; }
    
    .circle-blue { background: linear-gradient(135deg, #007bff, #0056b3); }
    .circle-green { background: linear-gradient(135deg, #28a745, #1e7e34); }
    .circle-orange { background: linear-gradient(135deg, #fd7e14, #d96608); }
    .circle-purple { background: linear-gradient(135deg, #6f42c1, #4e2a8e); }
    .circle-teal { background: linear-gradient(135deg, #20c997, #138361); }

    /* Table CSS */
    table { width: 100%; border-collapse: collapse; font-size: 13px; text-align: center; }
    th, td { padding: 10px 5px; border-bottom: 1px solid #eee; }
    th { background-color: #f8f9fa; font-size: 11px; text-transform: uppercase; color: #666; }
    tr:last-child td { border-bottom: none; }
</style>
</head>
<body>
    <!-- HEADER SECTION -->
    <div class="app-header">
        Accounting Department
    </div>
"""

# Global Footer
footer = """
    <!-- FOOTER SECTION -->
    <div class="app-footer">
        Developed By <a href="https://sabit.reflecters.com" target="_blank">MD Jahid Bin Sabit</a>
    </div>
</body>
</html>
"""

# --- ROUTES ---

# 5. Login Page (Handles both Admin & Accounting)
@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        # Check Admin
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['logged_in'] = True
            session['role'] = 'admin'
            
            next_url = request.args.get('next')
            if next_url: return redirect(next_url)
            return redirect(url_for('home'))
            
        # Check Accounting
        elif username == ACC_USERNAME and password == ACC_PASSWORD:
            session['logged_in'] = True
            session['role'] = 'accounting'
            return redirect(url_for('home'))
            
        else:
            error = "Invalid Username or Password!"
    
    html = f"""
    {style}
    <div class="container">
        <div style="margin-top:auto; margin-bottom:auto;">
            <h1>System Login</h1>
            {f'<div class="alert" style="background:#f8d7da; color:#721c24;">{error}</div>' if error else ''}
            <form method="POST">
                <input type="text" name="username" placeholder="Username" required>
                <input type="password" name="password" placeholder="Password" required>
                <button type="submit">Login</button>
            </form>
            <br>
            <p style="font-size: 12px; color: #666;">Authorized access only</p>
        </div>
    </div>
    {footer}
    """
    return render_template_string(html)

# Toggle Registration Route
@app.route('/toggle_reg')
def toggle_reg():
    if not session.get('logged_in') or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT value FROM settings WHERE name='reg_status'")
    row = c.fetchone()
    current = row['value'] if row else '1'
    new_val = '0' if current == '1' else '1'
    c.execute("INSERT OR REPLACE INTO settings (name, value) VALUES ('reg_status', ?)", (new_val,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

# 6. Admin Dashboard (Restricted to Admin Only)
@app.route('/admin')
def admin_dashboard():
    if not session.get('logged_in'): return redirect(url_for('login', next=request.url))
    if session.get('role') != 'admin': return render_template_string(f"{style}<div class='container'><h1>Access Denied</h1><p>Only Admins can access the Dashboard.</p><a href='/'>Back to Registration</a></div>{footer}")
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM users ORDER BY id DESC")
    users = c.fetchall()
    conn.close()
    
    # --- STATISTICS ---
    total_reg = len(users)
    total_entry = sum(1 for user in users if user['entry_status'])
    total_gift = sum(1 for user in users if user['gift_status'])
    total_lunch = sum(1 for user in users if user['lunch_status'])
    total_snacks = sum(1 for user in users if user['snacks_status'])
    
    # Get Registration Status
    reg_open = is_reg_open()
    reg_status_text = "Registration is OPEN" if reg_open else "Registration is CLOSED"
    reg_btn_text = "Turn OFF Registration" if reg_open else "Turn ON Registration"
    reg_btn_class = "btn-red" if reg_open else "btn-green"
    reg_status_color = "green" if reg_open else "red"

    rows = ""
    for user in users:
        entry = "✅" if user['entry_status'] else "❌"
        gift = "✅" if user['gift_status'] else "❌"
        lunch = "✅" if user['lunch_status'] else "❌"
        snacks = "✅" if user['snacks_status'] else "❌"
        reg_num = user['registration_number'] if 'registration_number' in user.keys() and user['registration_number'] else "N/A"
        
        rows += f"""
        <tr>
            <td>{user['id']}</td>
            <td style="text-align:left;">
                <b>{user['name']}</b><br>
                <span style="font-size:11px; color:#888;">{reg_num}</span>
            </td>
            <td>{entry}</td>
            <td>{gift}</td>
            <td>{lunch}</td>
            <td>{snacks}</td>
            <td>
                <a href='/qr/{user['id']}' style='color:#6f42c1; text-decoration:none; font-weight:bold; font-size:12px; margin-right:4px;'>QR</a>
                <a href='/verify/{user['id']}' style='color:#007bff; text-decoration:none; font-weight:bold; font-size:12px; margin-right:4px;'>View</a>
                <a href='/edit/{user['id']}' style='color:#fd7e14; text-decoration:none; font-weight:bold; font-size:12px; margin-right:4px;'>Edit</a>
                <a href='/delete/{user['id']}' style='color:#dc3545; text-decoration:none; font-weight:bold; font-size:12px;' onclick="return confirm('Delete?')">Del</a>
            </td>
        </tr>
        """

    html = f"""
    {style}
    <div class="container" style="max-width: 900px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
            <h2 style="margin:0;">Dashboard</h2>
            <a href="/logout" style="color:red; font-weight:bold; font-size:14px;">Logout</a>
        </div>

        <div style="background:#f8f9fa; padding:10px; border-radius:8px; margin-bottom:20px; border:1px solid #ddd;">
            <p style="margin:0 0 10px 0; color:{reg_status_color}; font-weight:bold;">{reg_status_text}</p>
            <a href="/toggle_reg"><button class="{reg_btn_class}" style="margin:0;">{reg_btn_text}</button></a>
        </div>

        <div class="stats-container">
            <div class="stat-box"><div class="stat-circle circle-blue">{total_reg}</div><div class="stat-label">Reg</div></div>
            <div class="stat-box"><div class="stat-circle circle-green">{total_entry}</div><div class="stat-label">Entry</div></div>
            <div class="stat-box"><div class="stat-circle circle-orange">{total_gift}</div><div class="stat-label">Gift</div></div>
            <div class="stat-box"><div class="stat-circle circle-purple">{total_lunch}</div><div class="stat-label">Lunch</div></div>
            <div class="stat-box"><div class="stat-circle circle-teal">{total_snacks}</div><div class="stat-label">Snacks</div></div>
        </div>
        
        <div style="overflow-x:auto; margin-bottom:20px;">
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th style="text-align:left;">User</th>
                        <th>In</th>
                        <th>Gft</th>
                        <th>Lun</th>
                        <th>Snk</th>
                        <th>Act</th>
                    </tr>
                </thead>
                <tbody>{rows}</tbody>
            </table>
        </div>
        
        <div style="display:flex; gap:10px; flex-wrap:wrap;">
            <a href="/" style="flex:1;"><button class="btn-green">Add New</button></a>
            <a href="/scanner" style="flex:1;"><button class="btn-orange">Scanner</button></a>
        </div>
    </div>
    {footer}
    """
    return render_template_string(html)

# 8. Edit User Route
@app.route('/edit/<int:user_id>', methods=['GET', 'POST'])
def edit_user(user_id):
    if not session.get('logged_in'): return redirect(url_for('login', next=request.url))
    if session.get('role') != 'admin': return render_template_string(f"{style}<div class='container'><h1>Access Denied</h1></div>{footer}")
        
    conn = get_db_connection()
    c = conn.cursor()

    if request.method == 'POST':
        c.execute("UPDATE users SET name=?, phone=?, registration_number=?, entry_status=?, gift_status=?, lunch_status=?, snacks_status=? WHERE id=?", 
                  (request.form['name'], request.form['phone'], request.form['registration_number'], 
                   1 if 'entry_status' in request.form else 0, 1 if 'gift_status' in request.form else 0,
                   1 if 'lunch_status' in request.form else 0, 1 if 'snacks_status' in request.form else 0, user_id))
        conn.commit()
        conn.close()
        return redirect(url_for('admin_dashboard'))

    c.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = c.fetchone()
    conn.close()
    
    current_reg = user['registration_number'] if 'registration_number' in user.keys() and user['registration_number'] else ""

    html = f"""
    {style}
    <div class="container">
        <h1>Edit User Info</h1>
        <form method="POST">
            <input type="text" name="name" value="{user['name']}" required>
            <input type="text" name="registration_number" value="{current_reg}" placeholder="Enter Reg No" required>
            <input type="text" name="phone" value="{user['phone']}" required>
            
            <div style="text-align:left; margin: 15px 0; background:#f9f9f9; padding:15px; border-radius:8px;">
                <p style="margin:0 0 10px 0; font-weight:bold;">Status Override:</p>
                <label style="display:flex; align-items:center; margin-bottom:8px; gap:8px;">
                    <input type="checkbox" name="entry_status" style="width:20px; margin:0;" {'checked' if user['entry_status'] else ''}> Entry
                </label>
                <label style="display:flex; align-items:center; margin-bottom:8px; gap:8px;">
                    <input type="checkbox" name="gift_status" style="width:20px; margin:0;" {'checked' if user['gift_status'] else ''}> Gift
                </label>
                 <label style="display:flex; align-items:center; margin-bottom:8px; gap:8px;">
                    <input type="checkbox" name="lunch_status" style="width:20px; margin:0;" {'checked' if user['lunch_status'] else ''}> Lunch
                </label>
                 <label style="display:flex; align-items:center; gap:8px;">
                    <input type="checkbox" name="snacks_status" style="width:20px; margin:0;" {'checked' if user['snacks_status'] else ''}> Snacks
                </label>
            </div>
            <button type="submit" class="btn-green">Update Info</button>
        </form>
        <br>
        <a href="/admin">Cancel</a>
    </div>
    {footer}
    """
    return render_template_string(html)

# 9. Delete User Route
@app.route('/delete/<int:user_id>')
def delete_user(user_id):
    if not session.get('logged_in'): return redirect(url_for('login', next=request.url))
    if session.get('role') != 'admin': return render_template_string(f"{style}<div class='container'><h1>Access Denied</h1></div>{footer}")
    conn = get_db_connection()
    conn.cursor().execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

# 7. Logout Route
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# 1. Registration Page
@app.route('/', methods=['GET', 'POST'])
def home():
    if not session.get('logged_in'): return redirect(url_for('login', next=request.url))

    # Check Registration Status
    reg_open = is_reg_open()

    if request.method == 'POST':
        if not reg_open:
            return render_template_string(f"{style}<div class='container'><h1>Registration Closed</h1><p>Registration is currently disabled by Admin.</p><a href='/'>Refresh</a></div>{footer}")

        name = request.form['name']
        phone = request.form['phone']
        reg_num = request.form['registration_number']
        photo = request.files['photo']
        photo_data = base64.b64encode(photo.read()).decode('utf-8') if photo.filename != '' else ""
        
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("INSERT INTO users (name, phone, registration_number, photo) VALUES (?, ?, ?, ?)", (name, phone, reg_num, photo_data))
        user_id = c.lastrowid
        conn.commit()
        conn.close()
        return redirect(url_for('show_qr', user_id=user_id))
        
    # Nav links logic
    nav_links = ""
    if session.get('role') == 'admin':
        nav_links = """<div style='display:flex; gap:10px; margin-top:20px;'><a href="/admin" style="flex:1;"><button class="btn-green" style="margin:0; padding:10px;">Dashboard</button></a><a href="/scanner" style="flex:1;"><button class="btn-orange" style="margin:0; padding:10px;">Scanner</button></a></div>"""
    elif session.get('role') == 'accounting':
        nav_links = """<div style='display:flex; gap:10px; margin-top:20px;'><a href="/scanner" style="flex:1;"><button class="btn-orange" style="margin:0; padding:10px;">Scanner</button></a></div>"""
    
    # If registration closed, show message instead of form
    if not reg_open:
        form_content = f"""
        <div style="padding:40px 20px; background:#f8d7da; color:#721c24; border-radius:8px; margin-bottom:20px;">
            <h2>Registration Closed</h2>
            <p>New registrations are currently turned off.</p>
        </div>
        """
    else:
        form_content = """
        <form method="POST" enctype="multipart/form-data">
            <input type="text" name="name" placeholder="Name" required>
            <input type="text" name="registration_number" placeholder="Registration No" required>
            <input type="tel" name="phone" placeholder="Phone Number" required>
            <label style="display:block; text-align:left; margin-top:10px; color:#666;">Photo (Optional):</label>
            <input type="file" name="photo" accept="image/*">
            <button type="submit">Submit & Get QR</button>
        </form>
        """

    html = f"""
    {style}
    <div class="container">
        <h1>Event Registration</h1>
        {form_content}
        {nav_links}
        <br>
        <a href="/logout" style="color:red; font-size:12px;">Logout ({session.get('role')})</a>
    </div>
    {footer}
    """
    return render_template_string(html)

# 2. QR Code Display
@app.route('/qr/<int:user_id>')
def show_qr(user_id):
    if not session.get('logged_in'): return redirect(url_for('login', next=request.url))
        
    qr_data = url_for('verify_user', user_id=user_id, _external=True)
    img = qrcode.make(qr_data)
    img_io = BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    img_base64 = base64.b64encode(img_io.getvalue()).decode()
    
    back_link = "<a href='/admin'>Back to Dashboard</a>" if session.get('role') == 'admin' else ""
    
    html = f"""
    {style}
    <div class="container">
        <h1 style="color:#28a745;">Registration Success!</h1>
        <p>User ID: <b>{user_id}</b></p>
        <img src="data:image/png;base64,{img_base64}" alt="QR Code" style="width:250px;">
        <br><br>
        <a href="/download_qr/{user_id}" download="qr_code_{user_id}.png">
            <button class="btn-green">Download QR</button>
        </a>
        <br><br>
        <a href="/">Register Another</a><br><br>
        {back_link}
    </div>
    {footer}
    """
    return render_template_string(html)

# Download Helper
@app.route('/download_qr/<int:user_id>')
def download_qr(user_id):
    if not session.get('logged_in'): return redirect(url_for('login'))
    qr_data = url_for('verify_user', user_id=user_id, _external=True)
    img = qrcode.make(qr_data)
    img_io = BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    return send_file(img_io, mimetype='image/png', as_attachment=True, download_name=f'qr_{user_id}.png')

# 3. Scanner Page
@app.route('/scanner')
def scanner():
    if not session.get('logged_in'): return redirect(url_for('login', next=request.url))
    # Allow admin AND accounting
    if session.get('role') not in ['admin', 'accounting']: 
        return render_template_string(f"{style}<div class='container'><h1>Access Denied</h1></div>{footer}")

    # Back button logic
    back_url = "/admin" if session.get('role') == 'admin' else "/"
    back_text = "Back to Dashboard" if session.get('role') == 'admin' else "Back to Home"

    html = f"""
    {style}
    <script src="https://unpkg.com/html5-qrcode" type="text/javascript"></script>
    <div class="container">
        <h1>Scanner</h1>
        <div id="reader" width="100%"></div>
        <p id="status">Camera loading...</p>
        <a href="{back_url}"><button class="btn-orange">{back_text}</button></a>
    </div>
    <script>
        function onScanSuccess(decodedText, decodedResult) {{ window.location.href = decodedText; }}
        let html5QrcodeScanner = new Html5QrcodeScanner("reader", {{ fps: 10, qrbox: 250, videoConstraints: {{ facingMode: "environment" }} }});
        html5QrcodeScanner.render(onScanSuccess);
        document.getElementById('status').innerText = "Scan a QR Code";
    </script>
    {footer}
    """
    return render_template_string(html)

# 4. Verification & Action Page
@app.route('/verify/<int:user_id>', methods=['GET', 'POST'])
def verify_user(user_id):
    if not session.get('logged_in'): return redirect(url_for('login', next=request.url))
    
    # Allow admin AND accounting to verify/act
    if session.get('role') not in ['admin', 'accounting']:
        return render_template_string(f"{style}<div class='container'><h1>Access Denied</h1><p>Unauthorized access.</p><a href='/'>Back to Home</a></div>")
        
    conn = get_db_connection()
    c = conn.cursor()
    
    if request.method == 'POST':
        action = request.form['action']
        if action == 'entry': c.execute("UPDATE users SET entry_status = 1 WHERE id = ?", (user_id,))
        elif action == 'lunch': c.execute("UPDATE users SET lunch_status = 1 WHERE id = ?", (user_id,))
        elif action == 'snacks': c.execute("UPDATE users SET snacks_status = 1 WHERE id = ?", (user_id,))
        elif action == 'gift': c.execute("UPDATE users SET gift_status = 1 WHERE id = ?", (user_id,))
        conn.commit()
    
    c.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = c.fetchone()
    conn.close()
    
    if not user: return "User not found!"

    # Button States
    entry_btn = "disabled class='btn-disabled'" if user['entry_status'] else "class='btn-green'"
    gift_btn = "disabled class='btn-disabled'" if user['gift_status'] else "class='btn-orange'"
    lunch_btn = "disabled class='btn-disabled'" if user['lunch_status'] else "class='btn-purple'"
    snacks_btn = "disabled class='btn-disabled'" if user['snacks_status'] else "class='btn-teal'"
    
    status_msg = ""
    if user['entry_status'] and user['lunch_status'] and user['snacks_status'] and user['gift_status']:
        status_msg = "<div class='alert' style='background:#f8d7da; color:#721c24;'>⚠️ ALL DONE</div>"
    
    reg_num = user['registration_number'] if 'registration_number' in user.keys() and user['registration_number'] else "N/A"
    
    if user["photo"]: photo_html = f'<img src="data:image/jpeg;base64,{user["photo"]}" style="width:150px; height:150px; object-fit:cover;">'
    else: photo_html = '<div style="width:150px; height:150px; background:#f0f0f0; display:flex; align-items:center; justify-content:center; margin:10px auto; border-radius:5px; color:#777;">No Photo</div>'

    # Back button logic
    back_url = "/admin" if session.get('role') == 'admin' else "/"
    back_text = "Dashboard" if session.get('role') == 'admin' else "Home"

    html = f"""
    {style}
    <div class="container">
        <h1>Verification</h1>
        {status_msg}
        {photo_html}
        <h2 style="margin:5px 0;">{user['name']}</h2>
        <h3 style="color:#007bff; margin:0;">Reg: {reg_num}</h3>
        <p style="color:#666; margin-top:5px;">{user['phone']}</p>
        <hr style="border-top:1px solid #eee; width:100%; margin:15px 0;">
        <form method="POST" style="display:flex; flex-direction:column; gap:12px;">
            <button type="submit" name="action" value="entry" {entry_btn}>1. Entry</button>
            <button type="submit" name="action" value="gift" {gift_btn}>2. Give Gift</button>
            <button type="submit" name="action" value="lunch" {lunch_btn}>3. Lunch</button>
            <button type="submit" name="action" value="snacks" {snacks_btn}>4. Snacks</button>
        </form>
        <br>
        <div style="display:flex; gap:10px;">
             <a href="/scanner" style="flex:1;"><button style="background:#444; margin:0;">Scan Next</button></a>
             <a href="{back_url}" style="flex:1;"><button style="background:#666; margin:0;">{back_text}</button></a>
        </div>
    </div>
    {footer}
    """
    return render_template_string(html)

if __name__ == '__main__':
    app.run(debug=True, port=80)