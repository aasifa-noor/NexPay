from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector
import qrcode # Library to generate unique QR codes
import os # Library to manage file paths
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__)
app.secret_key = 'nexpay_secure_key'
# Email Configuration
SENDER_EMAIL = "nexpay.official.service@gmail.com"
APP_PASSWORD = "pbtt jpdc umfs hrpt"

# Database Connection
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Ashab@1234",
        database="nexpay_db"
    )

# Home Redirect
@app.route('/')
def index():
    return render_template('index.html')

# Login Logic

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u_name = request.form.get('username')
        u_pass = request.form.get('password')
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Check username and password
        cursor.execute("SELECT * FROM users WHERE username = %s AND user_pass = %s", (u_name, u_pass))
        user = cursor.fetchone()
        
        if user:
            # STEP 1: Save the PREVIOUS login time for the dashboard box
            session['last_active_time'] = user['last_login'] if user['last_login'] else "First Login Today"

            # STEP 2: Update database using NOW() to avoid "Incorrect datetime" errors
            cursor.execute("""
                UPDATE users 
                SET login_count = login_count + 1, 
                    last_login = NOW() 
                WHERE username = %s
            """, (u_name,))
            
            conn.commit() 
            session['logged_in'] = True
            session['username'] = user['username']
            
            conn.close()
            return redirect(url_for('dashboard'))
            
        conn.close()
        return "<h1>Invalid Login!</h1><a href='/login'>Try Again</a>"
        
    return render_template('login.html')

# New User

# Part 1: This just OPENS the empty form
@app.route('/new_user_form')
def new_user_form():
    return render_template('new_user_form.html')

# Part 2: This SAVES the data when the user clicks the button
@app.route('/save_new_user', methods=['POST'])
def save_new_user():
    # Fetching all 11 fields from the form
    name = request.form.get('account_holder_name')
    phone = request.form.get('phone')
    bank = request.form.get('bank_name')
    acc_no = request.form.get('account_no')
    aadhaar = request.form.get('aadhaar_no')
    atm = request.form.get('atm_card_no')
    upi_id = request.form.get('upi_id')
    bal = request.form.get('balance')
    u_pin = request.form.get('upi_pin')
    u_type = request.form.get('user_type')
    password = request.form.get('login_pass') 

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Matching your exact database column names
    cursor.execute("""
        INSERT INTO users (account_holder_name, phone, bank_name, account_no, aadhaar_no, atm_card_no, upi_id, balance, upi_pin, user_type, pass) 
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (name, phone, bank, acc_no, aadhaar, atm, upi_id, bal, u_pin, u_type, password))
    
    conn.commit()
    conn.close()
    
    # You mentioned it goes to index, but you want it to go to LOGIN
    return redirect(url_for('login'))

# Registration Step 1: Phone & Password Check
@app.route('/register_step1', methods=['GET', 'POST'])
def register_step1():
    if request.method == 'POST':
        # Collect Personal & Identity data
        session['full_name'] = request.form['full_name']
        session['phone'] = request.form['phone']
        session['email'] = request.form['email']
        session['aadhaar_no'] = request.form['aadhaar_no'] # Matches your DB screenshot
        return redirect(url_for('register_step2'))
    return render_template('register_step1.html')

@app.route('/register_step2', methods=['GET', 'POST'])
def register_step2():
    if request.method == 'POST':
        # 1. Check if they picked 'Other' or a list bank
        selected_bank = request.form.get('bank_name')
        if selected_bank == "Other":
            session['bank_name'] = request.form.get('custom_bank_name')
        else:
            session['bank_name'] = selected_bank

        # 2. Get the Account and ATM details
        # The names below MUST match the 'name' attribute in your HTML
        session['account_no'] = request.form.get('account_no')
        session['atm_card_no'] = request.form.get('atm_card_no')
        
        # 3. Move to the next step
        return redirect(url_for('register_step3'))
    
    # This part shows the page when you first open it
    return render_template('register_step2.html')

@app.route('/register_step3', methods=['GET', 'POST'])
def register_step3():
    if request.method == 'POST':
        # 1. Get data from the Step 3 Form
        username = request.form.get('username')
        user_pass = request.form.get('user_pass')
        upi_id = request.form.get('upi_id')
        upi_pin = request.form.get('upi_pin')
        balance = request.form.get('balance')

        # 2. Get data saved in Session from Step 1 and Step 2
        full_name = session.get('full_name')
        user_phone = session.get('phone')
        user_email = session.get('email')
        aadhaar_no = session.get('aadhaar_no')
        bank_name = session.get('bank_name')
        account_no = session.get('account_no')
        atm_card_no = session.get('atm_card_no')

        # 3. Save everything to MySQL Database
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # The query must have exactly 12 columns and 12 %s
            query = """INSERT INTO users 
                       (username, user_pass, account_holder_name, phone, email, aadhaar_no, 
                        bank_name, account_no, atm_card_no, upi_id, upi_pin, balance) 
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
            
            values = (username, user_pass, full_name, user_phone, user_email, 
                      aadhaar_no, bank_name, account_no, atm_card_no, 
                      upi_id, upi_pin, balance)
            
            cursor.execute(query, values)
            conn.commit()
            conn.close()
            print("Step 1: Database saved successfully.")

            # 4. Send the "Welcome" Email
            try:
                # Connect to Google Mail Server
                server = smtplib.SMTP('smtp.gmail.com', 587)
                server.starttls() 
                server.login(SENDER_EMAIL, APP_PASSWORD)

                # Create the Email Message
                msg = MIMEMultipart()
                msg['From'] = f"NexPay Support <{SENDER_EMAIL}>"
                msg['To'] = user_email
                msg['Subject'] = "Welcome to NexPay - Account Created!"

                body = f"Hello {full_name},\n\nYour NexPay account is now active!\nUsername: {username}\n\nThank you for choosing NexPay."
                msg.attach(MIMEText(body, 'plain'))

                # Send and Close
                server.send_message(msg)
                server.quit()
                print("Step 2: Welcome email sent!")

            except Exception as mail_err:
                print(f"Email Error: {mail_err}")

            # 5. Show the SUCCESS page (welcome.html)
            # We pass the username so the page can say "Hello [Name]"
            return render_template('welcome.html', user_name=username)

        except Exception as db_err:
            print(f"Database Error: {db_err}")
            return f"Error saving to database: {db_err}"

    # If it is a 'GET' request, just show the Step 3 Form
    return render_template('register_step3.html')
# Forgot Password
@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        phone = request.form.get('phone')
        id_type = request.form.get('id_type')
        digits = request.form.get('last_digits')
        new_p = request.form.get('new_password')
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE phone = %s", (phone,))
        user = cursor.fetchone()
        
        if user:
            db_val = user['aadhaar_no'] if id_type == 'aadhaar' else user['atm_card_no']
            if str(db_val).endswith(digits):
                cursor.execute("UPDATE users SET user_pass=%s WHERE phone=%s", (new_p, phone))
                conn.commit()
                conn.close()
                return "<h1>Reset Success!</h1><a href='/login'>Login</a>"
        conn.close()
        return "<h1>Verification Failed!</h1>"
    return render_template('forgot_password.html')

# Dashboard with unique QR Code Generation
@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Get user information
    cursor.execute("SELECT * FROM users WHERE username = %s", (session['username'],))
    user = cursor.fetchone() 

    # 2. NEW: Count unread notifications for the red dot
    # It checks the 'notifications' table for this user where is_read is 0 (No)
    cursor.execute("SELECT COUNT(*) as unread_count FROM notifications WHERE user_id = %s AND is_read = 0", (user['id'],))
    unread_data = cursor.fetchone()
    unread_count = unread_data['unread_count']

    conn.close()

    # 3. Create the QR code
    qr_filename = f"qr_{user['phone']}.png"
    qr_path = os.path.join('static', qr_filename)

    if not os.path.exists(qr_path):
        qr_img = qrcode.make(user['upi_id']) 
        qr_img.save(qr_path)

    # 4. Send 'unread_count' to your HTML
    return render_template('dashboard.html', user=user, qr_file=qr_filename, unread_count=unread_count)

# Route to show the Check Balance page
@app.route('/check_balance_init')
def check_balance_init():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    username = session.get('username')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # We fetch the user's bank name to show it on the page
    cursor.execute("SELECT bank_name FROM users WHERE username = %s", (username,))
    user_data = cursor.fetchone()
    conn.close()
    
    return render_template('check_balance.html', bank=user_data['bank_name'])

# Route to verify PIN and show the actual balance
@app.route('/verify_balance', methods=['POST'])
def verify_balance():
    user_pin = request.form.get('upi_pin')
    username = session.get('username')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # ✅ Update: Added bank_name to the SELECT statement
    cursor.execute("SELECT upi_pin, balance, bank_name FROM users WHERE username = %s", (username,))
    user_data = cursor.fetchone()
    conn.close()
    
    if user_data and user_data['upi_pin'] == user_pin:
        # ✅ Update: Pass both balance and bank_name to the HTML template
        return render_template('balance_result.html', 
                               balance=user_data['balance'], 
                               bank=user_data['bank_name'])
    else:
        return "<h1>Incorrect UPI PIN!</h1><a href='/check_balance_init'>Try Again</a>"
    
# balance result  
@app.route('/balance_success')
def balance_success():
    # 1. Get the ID we saved during login
    user_id = session.get('user_id') 
    
    if not user_id:
        return redirect(url_for('login'))
        
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)
    
    # 2. FIX: Change 'initial_balance' to 'balance'
    cursor.execute("SELECT balance FROM users WHERE id = %s", (user_id,))
    user_data = cursor.fetchone()
    db.close()
    
    # 3. Get the correct value
    current_balance = user_data['balance'] if user_data else "0.00"
    
    return render_template('balance_result.html', balance=current_balance)

# Route to show the contact list/search page
@app.route('/to_mobile')
def to_mobile():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    return render_template('to_mobile.html')

# Route to show payment screen for a specific number
@app.route('/pay_details', methods=['POST'])
def pay_details():
    # .strip() is very important to remove hidden spaces from the scan
    target_data = request.form.get('phone', '').strip() 
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # MISTAKE FIX: You MUST check both columns
    cursor.execute("SELECT * FROM users WHERE phone = %s OR upi_id = %s", 
                   (target_data, target_data))
    receiver = cursor.fetchone()
    
    cursor.execute("SELECT bank_name FROM users WHERE username = %s", (session['username'],))
    sender_bank = cursor.fetchone()
    conn.close()

    if receiver:
        return render_template('pay_amount.html', 
                               name=receiver['account_holder_name'], 
                               phone=receiver['phone'], 
                               bank=sender_bank['bank_name'])
    
    return "<h1>User not found!</h1><a href='/scanner'>Try Again</a>"

# Final Route to verify PIN and transfer money
@app.route('/process_payment', methods=['POST'])
def process_payment():
    try:
        amount = float(request.form.get('amount'))
    except ValueError:
        return "<h1>Invalid Amount!</h1>"

    # This 'target' could be a phone number OR an account number
    target = request.form.get('target_phone')
    entered_pin = request.form.get('upi_pin')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Verify Sender (the person logged in)
    cursor.execute("SELECT * FROM users WHERE username = %s", (session['username'],))
    sender = cursor.fetchone()

    # 2. UPDATED: Find Receiver by phone OR account_no
    cursor.execute("""
        SELECT * FROM users 
        WHERE phone = %s OR account_no = %s
    """, (target, target))
    receiver = cursor.fetchone()
    
    r_name = receiver['account_holder_name'] if receiver else "Unknown"
    r_id = receiver['id'] if receiver else None
    r_bank = receiver['bank_name'] if receiver else "Unknown Bank"
    # We need the receiver's real phone to update their balance correctly
    r_phone = receiver['phone'] if receiver else None 
    
    # 3. Check for Success
    if sender and receiver and sender['upi_pin'] == entered_pin and sender['balance'] >= amount:
        # UPDATED: Use sender['phone'] and r_phone for balance updates
        cursor.execute("UPDATE users SET balance = balance - %s WHERE phone = %s", (amount, sender['phone']))
        cursor.execute("UPDATE users SET balance = balance + %s WHERE phone = %s", (amount, r_phone))
        
        # Record Success in History
        cursor.execute("""
            INSERT INTO transactions (user_id, sender_name, receiver_name, bank_name, amount, transaction_type, status)
            VALUES (%s, %s, %s, %s, %s, 'Debit', 'Success')
        """, (sender['id'], sender['account_holder_name'], r_name, r_bank, amount))
        # --- NEW: NOTIFICATION LOGIC START ---
        # This sends a message to the RECEIVER'S account
        notif_msg = f"Received ₹{amount} from {sender['account_holder_name']}"
        cursor.execute("""
            INSERT INTO notifications (user_id, message, is_read) 
            VALUES (%s, %s, 0)
        """, (receiver['id'], notif_msg))
        
        conn.commit()
        conn.close()
        return render_template('success.html', amount=amount, receiver_name=r_name)
    
    else:
        # 4. FAILED PATH
        reason = "Wrong PIN/Low Balance" if receiver else "Receiver Not Found"
        
        # Record Failure in History
        if sender:
            cursor.execute("""
                INSERT INTO transactions (user_id, sender_name, receiver_name, bank_name, amount, transaction_type, status)
                VALUES (%s, %s, %s, %s, %s, 'Debit', 'Failed')
            """, (sender['id'], sender['account_holder_name'], r_name, r_bank, amount))
        
        conn.commit()
        conn.close()
        return f"<h1>Transaction Failed! {reason}</h1><a href='/dashboard'>Back</a>"
    
# Route to open the Bank Account search page
@app.route('/to_bank')
def to_bank():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    return render_template('to_bank.html')

# Route to find account details and show them in the attractive box
@app.route('/bank_details', methods=['POST'])
def bank_details():
    acc_no = request.form.get('account_no')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Search for receiver by Account Number
    cursor.execute("SELECT * FROM users WHERE account_no = %s", (acc_no,))
    receiver = cursor.fetchone()
    
    # Get current user's bank name for the debit section
    cursor.execute("SELECT bank_name FROM users WHERE username = %s", (session['username'],))
    sender_data = cursor.fetchone()
    conn.close()

    if receiver:
        # Pass the data to your attractive detail page
        return render_template('pay_bank.html', 
                               bank=receiver['bank_name'], 
                               name=receiver['account_holder_name'], 
                               acc=receiver['account_no'],
                               sender_bank=sender_data['bank_name'])
    
    return "<h1>Account not found!</h1><a href='/to_bank'>Try Again</a>"

# Route to open the QR Scanner page
@app.route('/scanner')
def scanner():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    return render_template('scanner.html')

# Route to process the scanned UPI ID
@app.route('/process_scan', methods=['POST'])
def process_scan():
    scanned_upi = request.form.get('upi_id')
    # This stores the receiver's ID so we can use it on the payment page
    session['receiver_upi'] = scanned_upi 
    return redirect(url_for('payment_page'))

# Message column
@app.route('/messages')
def messages():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    username = session.get('username')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Fetch the user's ID first
    cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
    user = cursor.fetchone()
    
    # Fetch all messages for this user, newest first
    cursor.execute("SELECT * FROM messages WHERE user_id = %s ORDER BY created_at DESC", (user['id'],))
    user_messages = cursor.fetchall()
    conn.close()
    
    return render_template('messages.html', messages=user_messages)

@app.route('/delete_message/<int:msg_id>', methods=['POST'])
def delete_message(msg_id):
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    entered_pass = request.form.get('confirm_password')
    username = session.get('username')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Verify the user's password
    cursor.execute("SELECT user_pass FROM users WHERE username = %s", (username,))
    user = cursor.fetchone()
    
    if user and user['user_pass'] == entered_pass:
        # Delete the specific message
        cursor.execute("DELETE FROM messages WHERE id = %s", (msg_id,))
        conn.commit()
        conn.close()
        return redirect(url_for('messages'))
    else:
        conn.close()
        # You can add a flash message here for "Wrong Password"
        return "<h1>Incorrect Password!</h1><a href='/messages'>Back</a>"
# --- ALERT / FREEZE LOGIC ---
@app.route('/trigger_alert', methods=['POST'])
def trigger_alert():
    if 'username' not in session:
        return redirect(url_for('login'))
        
    username = session.get('username')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Update status to frozen
    cursor.execute("UPDATE users SET is_frozen = 1 WHERE username = %s", (username,))
    
    # 2. Get User ID
    cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
    user = cursor.fetchone()
    
    # 3. Create the Security Message
    msg = "SECURITY ALERT: Your account has been frozen as requested. Transactions are now blocked."
    cursor.execute("INSERT INTO messages (user_id, content) VALUES (%s, %s)", (user['id'], msg))
    
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))
# History 
@app.route('/history')
def history():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    username = session.get('username')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Fetch user data (Fixed parentheses error)
    cursor.execute("SELECT account_holder_name FROM users WHERE username = %s", (username,))
    user_data = cursor.fetchone()
    my_name = user_data['account_holder_name']

    # 2. Fetch all transactions (Sent or Received)
    cursor.execute("""
        SELECT * FROM transactions 
        WHERE sender_name = %s OR receiver_name = %s 
        ORDER BY date_time DESC
    """, (my_name, my_name))
    
    raw_transactions = cursor.fetchall()

    # 3. FIX THE LOGIC: Tag each transaction (Fixed colons and indentation)
    for tx in raw_transactions:
        if tx['sender_name'] == my_name:
            tx['my_role'] = 'Debit'  # You sent this
            tx['display_name'] = tx['receiver_name'] # Show who you sent it TO
        else:
            tx['my_role'] = 'Credit' # You received this
            tx['display_name'] = tx['sender_name'] # Show who sent it TO YOU

    conn.close()
    # Pass 'raw_transactions' to the HTML
    return render_template('history.html', transactions=raw_transactions)

# profile 
# Route to show the Profile
@app.route('/profile')
def profile():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Fetch the user details
    cursor.execute("SELECT * FROM users WHERE username = %s", (session['username'],))
    user_data = cursor.fetchone()
    conn.close()

    # 2. Safety Check: If user is not found, stop here
    if not user_data:
        return "User not found. Please log in again."

    # 3. Create 'last_active' variable for the HTML
    # This prevents the AttributeError
    login_time = user_data.get('last_login')
    formatted_time = login_time.strftime("%b %d, %I:%M %p") if login_time else "Just now"
    
    # 4. Pass BOTH 'user' and 'last_active' to the template
    return render_template('profile.html', user=user_data, last_active=formatted_time)

# Route to save the Edited Profile
@app.route('/update_profile', methods=['POST'])
def update_profile():
    if 'username' not in session:
        return redirect(url_for('login'))
        
    # Get all 3 things from the form
    new_username = request.form.get('username')
    new_phone = request.form.get('phone')
    new_email = request.form.get('email')  # <-- ADDED THIS
    user_id = request.form.get('user_id')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # UPDATE command now includes the email column
    sql = "UPDATE users SET username = %s, phone = %s, email = %s WHERE id = %s"
    cursor.execute(sql, (new_username, new_phone, new_email, user_id))
    
    conn.commit()
    conn.close()
    
    # SEND THE CONFIRMATION EMAIL
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SENDER_EMAIL, APP_PASSWORD)

        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = new_email
        msg['Subject'] = "NexPay - Profile Updated Successfully"
        
        body = f"Hello {new_username},\n\nYour profile has been updated. Your new registered email is: {new_email}."
        msg.attach(MIMEText(body, 'plain'))

        server.send_message(msg)
        server.quit()
        print("Profile update email sent!")
    except Exception as e:
        print(f"Database updated, but email failed: {e}")
    
    # Update session so the dashboard shows the new name
    session['username'] = new_username
    return redirect(url_for('profile'))

# 1. Route to show the Edit Profile page
@app.route('/edit_profile_page')
def edit_profile_page():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    # This fetches EVERYTHING (including email) for the current user
    cursor.execute("SELECT * FROM users WHERE username = %s", (session['username'],))
    user_data = cursor.fetchone()
    conn.close()
    
    # Make sure your HTML file name is 'edit_profile.html'
    return render_template('edit_profile.html', user=user_data)

# Notification 
@app.route('/notifications')
def notifications():
    if 'username' not in session:
        return redirect('/login')
        
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Find the logged-in user
    cursor.execute("SELECT id FROM users WHERE username = %s", (session['username'],))
    user = cursor.fetchone()
    
    # 2. Get all notifications for this user
    cursor.execute("SELECT * FROM notifications WHERE user_id = %s ORDER BY created_at DESC", (user['id'],))
    user_notifications = cursor.fetchall()
    
    conn.close()
    return render_template('notifications.html', notifications=user_notifications)

# Route to show the Help page
@app.route('/help')
def help_page():
    # This renders your templates/help.html file
    return render_template('help.html')

# Route to handle the Contact Form submission
@app.route('/submit_contact', methods=['POST'])
def submit_contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')

        # Insert the message into your new MySQL table
        cursor.execute("INSERT INTO contact_messages (name, email, message) VALUES (%s, %s, %s)", 
                       (name, email, message))
        db.commit()

        # Redirect to your success page after sending
        return render_template('success.html')
    
# Route to show the Settings page
@app.route('/settings')
def settings_page():
    # This renders your templates/settings.html file
    return render_template('settings.html')

# electricity route
@app.route('/electricity')
def electricity():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('electricity.html')

@app.route('/process_electricity', methods=['POST'])
def process_electricity():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    provider = request.form.get('provider')
    amount = float(request.form.get('amount'))
    entered_pin = request.form.get('upi_pin')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Verify User
    cursor.execute("SELECT * FROM users WHERE username = %s", (session['username'],))
    user = cursor.fetchone()
    
    if user and user['upi_pin'] == entered_pin and user['balance'] >= amount:
        # Deduct money
        cursor.execute("UPDATE users SET balance = balance - %s WHERE id = %s", (amount, user['id']))
        
        # Add to transaction history
        cursor.execute("""
            INSERT INTO transactions (user_id, sender_name, receiver_name, bank_name, amount, transaction_type, status)
            VALUES (%s, %s, %s, %s, %s, 'Debit', 'Success')
        """, (user['id'], user['account_holder_name'], provider, user['bank_name'], amount))
        
        conn.commit()
        conn.close()
        return render_template('success.html', amount=amount, receiver_name=provider)
    else:
        conn.close()
        return "<h1>Payment Failed! Wrong PIN or Low Balance.</h1><a href='/electricity'>Try Again</a>"
    
#route for DTH
@app.route('/dth')
def dth():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('dth.html')

@app.route('/process_dth', methods=['POST'])
def process_dth():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    operator = request.form.get('operator')
    sub_id = request.form.get('subscriber_id')
    amount = float(request.form.get('amount'))
    entered_pin = request.form.get('upi_pin')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Verify User
    cursor.execute("SELECT * FROM users WHERE username = %s", (session['username'],))
    user = cursor.fetchone()
    
    if user and user['upi_pin'] == entered_pin and user['balance'] >= amount:
        # 2. Deduct Balance
        cursor.execute("UPDATE users SET balance = balance - %s WHERE id = %s", (amount, user['id']))
        
        # 3. Add to History (Using Subscriber ID in the receiver name)
        receiver_info = f"{operator} ({sub_id})"
        cursor.execute("""
            INSERT INTO transactions (user_id, sender_name, receiver_name, bank_name, amount, transaction_type, status)
            VALUES (%s, %s, %s, %s, %s, 'Debit', 'Success')
        """, (user['id'], user['account_holder_name'], receiver_info, user['bank_name'], amount))
        
        conn.commit()
        conn.close()
        return render_template('success.html', amount=amount, receiver_name=operator)
    else:
        conn.close()
        return "<h1>Recharge Failed! Wrong PIN or Low Balance.</h1><a href='/dth'>Try Again</a>"
    
# Route to show the Mobile Recharge page
@app.route('/mobile_recharge')
def mobile_recharge():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('mobile_recharge.html')

# Route to process mobile recharge
@app.route('/process_recharge', methods=['POST'])
def process_recharge():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    mobile = request.form.get('mobile_no')
    operator = request.form.get('operator')
    amount = float(request.form.get('amount'))
    entered_pin = request.form.get('upi_pin')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # 1. Verify User PIN and Balance
    cursor.execute("SELECT * FROM users WHERE username = %s", (session['username'],))
    user = cursor.fetchone()
    
    if user and user['upi_pin'] == entered_pin and user['balance'] >= amount:
        # 2. Deduct Balance
        cursor.execute("UPDATE users SET balance = balance - %s WHERE id = %s", (amount, user['id']))
        
        # 3. Add to History
        receiver_info = f"{operator} Recharge ({mobile})"
        cursor.execute("""
            INSERT INTO transactions (user_id, sender_name, receiver_name, bank_name, amount, transaction_type, status)
            VALUES (%s, %s, %s, %s, %s, 'Debit', 'Success')
        """, (user['id'], user['account_holder_name'], receiver_info, user['bank_name'], amount))
        
        conn.commit()
        conn.close()
        return render_template('success.html', amount=amount, receiver_name=operator)
    else:
        conn.close()
        return "<h1>Recharge Failed! Wrong PIN or Low Balance.</h1><a href='/mobile_recharge'>Try Again</a>"
    
# 1. Route to show the Loan Page
@app.route('/loan')
def loan_page():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('loan.html')

# 2. Route to process the Loan
@app.route('/apply_loan', methods=['POST'])
def apply_loan():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    loan_type = request.form.get('loan_type')
    amount = float(request.form.get('amount'))
    entered_pin = request.form.get('upi_pin')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM users WHERE username = %s", (session['username'],))
    user = cursor.fetchone()
    
    if user and user['upi_pin'] == entered_pin:
        # Increase balance for loan
        cursor.execute("UPDATE users SET balance = balance + %s WHERE id = %s", (amount, user['id']))
        
        # Record in transactions
        cursor.execute("""
            INSERT INTO transactions (user_id, sender_name, receiver_name, bank_name, amount, transaction_type, status)
            VALUES (%s, 'NexPay Finance', %s, 'NexPay Digital', %s, 'Credit', 'Success')
        """, (user['id'], user['account_holder_name'], amount))
        
        conn.commit()
        conn.close()
        return render_template('success.html', amount=amount, receiver_name="Loan Account")
    else:
        conn.close()
        return "<h1>Verification Failed!</h1><a href='/loan'>Try Again</a>"
    
#product QR code
# 1. Main Page: Shows the "Create" button and the "Saved List"
@app.route('/product_qr')
def product_qr():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Get user ID
    cursor.execute("SELECT id FROM users WHERE username = %s", (session['username'],))
    user = cursor.fetchone()

    # Fetch all SAVED QR codes for this user
    cursor.execute("SELECT * FROM product_qrs WHERE user_id = %s", (user['id'],))
    saved_items = cursor.fetchall()
    conn.close()
    
    return render_template('product_qr.html', saved_items=saved_items)

# 2. Action: Generates, Saves to Database, and Redirects back
@app.route('/generate_item_qr', methods=['POST'])
def generate_item_qr():
    if 'username' not in session:
        return redirect(url_for('login'))
        
    item = request.form.get('item_name')
    price = request.form.get('item_price')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, upi_id FROM users WHERE username = %s", (session['username'],))
    user = cursor.fetchone()

    # Create the Payment Link
    upi_link = f"upi://pay?pa={user['upi_id']}&pn={session['username']}&am={price}&tn={item}"
    
    # Generate and Save Image
    qr_filename = f"prod_{user['id']}_{item}.png"
    qr_path = os.path.join('static', qr_filename)
    qr_img = qrcode.make(upi_link)
    qr_img.save(qr_path)
    
    # SAVE TO DATABASE so it stays there forever
    cursor.execute("""
        INSERT INTO product_qrs (user_id, item_name, item_price, qr_filename) 
        VALUES (%s, %s, %s, %s)
    """, (user['id'], item, price, qr_filename))
    
    conn.commit()
    conn.close()
    
    return redirect(url_for('product_qr'))

#Route for Search page 
@app.route('/search')
def search():
    if 'username' not in session:
        return redirect(url_for('login'))
        
    query = request.args.get('q', '').lower()
    
    # 1. Define all your App Services (The "Global" part)
    all_services = [
        {'name': 'Loan', 'icon': '📄', 'url': '/loan'},
        {'name': 'Product QR', 'icon': '🏪', 'url': '/product_qr'},
        {'name': 'Electricity Bill', 'icon': '💡', 'url': '/electricity'},
        {'name': 'DTH Recharge', 'icon': '📡', 'url': '/dth'},
        {'name': 'Mobile Recharge', 'icon': '📱', 'url': '/mobile_recharge'}
    ]
    
    # Filter services based on search
    matched_services = [s for s in all_services if query in s['name'].lower()] if query else all_services

    # 2. Search Database for Transactions
    matched_transactions = []
    if query:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        search_sql = "SELECT * FROM transactions WHERE user_id = (SELECT id FROM users WHERE username = %s) AND receiver_name LIKE %s"
        cursor.execute(search_sql, (session['username'], f"%{query}%"))
        matched_transactions = cursor.fetchall()
        conn.close()
        
    return render_template('search.html', services=matched_services, transactions=matched_transactions, query=query)

# --- LOGOUT ---
@app.route('/logout')
def logout():
    if 'username' in session:
        username = session['username']
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # This will now work because the column 'last_logout' exists
        cursor.execute("UPDATE users SET last_logout = NOW() WHERE username = %s", (username,))
        conn.commit()
        conn.close()
        
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)