import sqlite3
import bcrypt
import jwt
import datetime
import smtplib
import random
import os
import time
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

DB_NAME = "app_database.db"
JWT_SECRET = "super_secret_iitp_jwt_key_2026"
JWT_ALGORITHM = "HS256"

SENDER_EMAIL = os.getenv("SENDER_EMAIL", "")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD", "")

USER_RATE_LIMITS = {}
RATE_LIMIT_MAX = 10
RATE_LIMIT_WINDOW = 60

def check_rate_limit(username: str) -> tuple[bool, str]:
    now = time.time()
    user_requests = USER_RATE_LIMITS.get(username, [])
    user_requests = [req_time for req_time in user_requests if now - req_time < RATE_LIMIT_WINDOW]
    
    if len(user_requests) >= RATE_LIMIT_MAX:
        USER_RATE_LIMITS[username] = user_requests
        return False, f"HTTP 429: Rate limit exceeded ({RATE_LIMIT_MAX} req/min). Please wait."
    
    user_requests.append(now)
    USER_RATE_LIMITS[username] = user_requests
    return True, "Allowed"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user'
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS otp_verification (
            email TEXT PRIMARY KEY,
            otp TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

init_db()

def _send_email_thread(to_email, subject, body_html):
    clean_pass = SENDER_PASSWORD.replace(" ", "").strip()
    clean_sender = SENDER_EMAIL.strip()
    
    if not clean_sender or not clean_pass:
        print("⚠️ [SMTP Warning] SENDER_EMAIL or SENDER_PASSWORD missing in .env file.")
        return
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"Enterprise AI Assistant <{clean_sender}>"
        msg["To"] = to_email
        msg.attach(MIMEText(body_html, "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as server:
            server.login(clean_sender, clean_pass)
            server.sendmail(clean_sender, to_email, msg.as_string())
        print(f"✅ Email delivered asynchronously to: {to_email}")
    except Exception as e:
        print(f"❌ SMTP Error: {e}")

def dispatch_async_email(to_email, subject, body_html):
    worker = threading.Thread(target=_send_email_thread, args=(to_email, subject, body_html), daemon=True)
    worker.start()

def register_user(username, full_name, email, password):
    u_clean = username.strip().lower()
    e_clean = email.strip().lower()
    
    if not u_clean or not e_clean or not password.strip():
        return False, "All fields are required!"

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    try:
        cursor.execute(
            "INSERT INTO users (username, full_name, email, password_hash) VALUES (?, ?, ?, ?)", 
            (u_clean, full_name.strip(), e_clean, hashed)
        )
        conn.commit()
        conn.close()

        welcome_html = f"""
        <div style="font-family: Arial, sans-serif; padding: 20px; border: 1px solid #e0e0e0; border-radius: 8px;">
            <h2 style="color: #1a73e8;">Welcome to Enterprise AI Assistant! 🛍️</h2>
            <p>Hi <b>{full_name}</b>,</p>
            <p>Your account has been registered with username: <code>{u_clean}</code>.</p>
        </div>
        """
        dispatch_async_email(e_clean, "Welcome to Enterprise AI Platform!", welcome_html)
        return True, "Account registered successfully! Welcome email sent."
    except sqlite3.IntegrityError as e:
        conn.close()
        err_msg = str(e)
        if "email" in err_msg:
            return False, "This Email ID is already registered!"
        return False, "Username already taken! Choose another."

def send_password_reset_otp(email):
    e_clean = email.strip().lower()
    if not e_clean:
        return False, "Email address is required!"

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT full_name FROM users WHERE email = ?", (e_clean,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        return False, "No account registered with this Email ID!"
    
    otp = str(random.randint(100000, 999999))
    cursor.execute("REPLACE INTO otp_verification (email, otp) VALUES (?, ?)", (e_clean, otp))
    conn.commit()
    conn.close()

    otp_html = f"""
    <div style="font-family: Arial, sans-serif; padding: 20px; border: 1px solid #e0e0e0; border-radius: 8px;">
        <h2 style="color: #d93025;">Password Reset Verification Code</h2>
        <p>Hi <b>{user[0]}</b>,</p>
        <p>Your 6-digit OTP code is: <b style="font-size: 20px; color: #1a73e8;">{otp}</b></p>
    </div>
    """
    dispatch_async_email(e_clean, "Your Password Reset OTP Code", otp_html)
    print(f"\n🔑 RESET OTP FOR {e_clean}: {otp}\n")
    return True, f"Verification OTP code sent to {e_clean}!"

def verify_otp_and_reset_password(email, otp, new_password):
    e_clean = email.strip().lower()
    if not e_clean or not otp.strip() or not new_password.strip():
        return False, "All fields are required!"

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT otp FROM otp_verification WHERE email = ?", (e_clean,))
    record = cursor.fetchone()
    
    if not record or record[0] != otp.strip():
        conn.close()
        return False, "Invalid or expired OTP code!"

    hashed = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    cursor.execute("UPDATE users SET password_hash = ? WHERE email = ?", (hashed, e_clean))
    cursor.execute("DELETE FROM otp_verification WHERE email = ?", (e_clean,))
    conn.commit()
    conn.close()
    return True, "Password updated successfully! Please login."

def login_user(username, password):
    u_clean = username.strip().lower()
    if not u_clean or not password:
        return False, "Username and password cannot be empty!", None

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash, role, email, full_name FROM users WHERE username = ?", (u_clean,))
    user = cursor.fetchone()
    conn.close()
    
    if not user:
        return False, "Account does not exist! Please register first.", None
    
    if bcrypt.checkpw(password.encode('utf-8'), user[0].encode('utf-8')):
        payload = {
            "username": u_clean,
            "full_name": user[3],
            "email": user[2],
            "role": user[1],
            "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24)
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
        return True, token, user[3]
    
    return False, "Incorrect password! Check credentials.", None

def verify_jwt_token(token):
    if not token:
        return False, "Token missing!"
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return True, payload
    except jwt.ExpiredSignatureError:
        return False, "Session expired!"
    except jwt.InvalidTokenError:
        return False, "Invalid session token!"

def save_chat_message(username, session_id, role, content):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO chat_history (username, session_id, role, content) VALUES (?, ?, ?, ?)",
        (username.lower(), session_id, role, content)
    )
    conn.commit()
    conn.close()

def get_user_sessions(username):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT session_id, content FROM chat_history WHERE username = ? AND role = 'user' GROUP BY session_id ORDER BY id DESC",
        (username.lower(),)
    )
    rows = cursor.fetchall()
    conn.close()
    return [{"session_id": r[0], "title": r[1][:22] + "..." if len(r[1]) > 22 else r[1]} for r in rows]

def load_user_chat_history(username, session_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT role, content FROM chat_history WHERE username = ? AND session_id = ? ORDER BY id ASC",
        (username.lower(), session_id)
    )
    rows = cursor.fetchall()
    conn.close()
    return [{"role": row[0], "content": row[1]} for row in rows] 