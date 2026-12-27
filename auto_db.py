import sqlite3
import bcrypt
import jwt
import datetime
import smtplib
import random
import re
import os
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

DB_NAME = "app_database.db"
JWT_SECRET = os.getenv("JWT_SECRET", "super_secret_iitp_jwt_key_2026_secure")
JWT_ALGORITHM = "HS256"

USER_RATE_LIMITS = {}
RATE_LIMIT_MAX = 10
RATE_LIMIT_WINDOW = 60


def _get_secret(key: str, default: str = "") -> str:
    val = os.getenv(key, "").strip()
    if not val:
        try:
            import streamlit as st
            val = str(st.secrets.get(key, "")).strip()
        except Exception:
            pass
    return val or default


def is_valid_email(email: str) -> bool:
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email.strip()))


def check_rate_limit(username: str) -> tuple[bool, str]:
    now = time.time()
    user_requests = USER_RATE_LIMITS.get(username, [])
    user_requests = [t for t in user_requests if now - t < RATE_LIMIT_WINDOW]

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
            confidence REAL DEFAULT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Safe migration if chat_history already exists without confidence column
    try:
        cursor.execute("ALTER TABLE chat_history ADD COLUMN confidence REAL DEFAULT NULL")
    except sqlite3.OperationalError:
        pass

    # Persistent Cart Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            product_name TEXT NOT NULL,
            unit_price REAL NOT NULL,
            quantity INTEGER DEFAULT 1,
            added_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()


init_db()


def _send_email_sync(to_email: str, subject: str, body_html: str) -> tuple[bool, str]:
    sender = _get_secret("SENDER_EMAIL")
    password = _get_secret("SENDER_PASSWORD").replace(" ", "")

    if not sender or not password:
        print("⚠️ [SMTP Warning] SENDER_EMAIL or SENDER_PASSWORD missing.", flush=True)
        return False, "Email credentials missing on server."

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"AGChatbot <{sender}>"
        msg["To"] = to_email
        msg.attach(MIMEText(body_html, "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
            server.login(sender, password)
            server.sendmail(sender, to_email, msg.as_string())

        print(f"✅ Email delivered to: {to_email}", flush=True)
        return True, "Delivered"
    except Exception as e:
        print(f"❌ SMTP Error: {e}", flush=True)
        return False, str(e)


def dispatch_async_email(to_email: str, subject: str, body_html: str) -> tuple[bool, str]:
    return _send_email_sync(to_email, subject, body_html)


def send_signup_otp(username: str, email: str) -> tuple[bool, str]:
    """Validates email format, checks duplicates, saves OTP in SQLite, and emails it."""
    u_clean = username.strip().lower()
    e_clean = email.strip().lower()

    if not u_clean or not e_clean:
        return False, "Username and Email address are required!"

    if not is_valid_email(e_clean):
        return False, "Please enter a valid email address (e.g., name@gmail.com)."

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT username, email FROM users WHERE lower(username) = ? OR lower(email) = ?",
        (u_clean, e_clean)
    )
    existing = cursor.fetchone()
    if existing:
        conn.close()
        if existing[1].lower() == e_clean:
            return False, "This Email ID is already registered! Please login."
        return False, "Username already taken! Choose another."

    otp = str(random.randint(100000, 999999))
    cursor.execute("REPLACE INTO otp_verification (email, otp) VALUES (?, ?)", (e_clean, otp))
    conn.commit()
    conn.close()

    otp_html = f"""
    <div style="font-family: Arial, sans-serif; padding: 20px; border: 1px solid #e7e2f7; border-radius: 10px;">
        <h2 style="color: #6D28D9;">Verify Your Email — AGChatbot</h2>
        <p>Hi <b>{u_clean}</b>,</p>
        <p>Your 6-digit verification OTP to complete sign-up is:</p>
        <p style="font-size: 26px; font-weight: bold; color: #6D28D9; letter-spacing: 4px;">{otp}</p>
        <p style="color: #645F7A; font-size: 13px;">If you did not request this, you can safely ignore this email.</p>
    </div>
    """
    ok, err = dispatch_async_email(e_clean, "AGChatbot — Verify Your Email (OTP)", otp_html)
    print(f"🔑 SIGNUP OTP FOR {e_clean}: {otp}", flush=True)
    if ok:
        return True, f"Verification OTP sent to {e_clean}! Check your inbox or spam folder."
    return False, f"Could not send OTP email ({err}). Check server logs."


def register_user(username, full_name, email, password):
    u_clean = username.strip().lower()
    e_clean = email.strip().lower()

    if not u_clean or not e_clean or not password.strip():
        return False, "All fields are required!"

    if not is_valid_email(e_clean):
        return False, "Please enter a valid email address."

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    try:
        cursor.execute(
            "INSERT INTO users (username, full_name, email, password_hash) VALUES (?, ?, ?, ?)",
            (u_clean, full_name.strip(), e_clean, hashed),
        )
        conn.commit()
        conn.close()

        welcome_html = f"""
        <div style="font-family: Arial, sans-serif; padding: 20px; border: 1px solid #e7e2f7; border-radius: 10px;">
            <h2 style="color: #6D28D9;">Welcome to AGChatbot! 🛍️</h2>
            <p>Hi <b>{full_name.strip()}</b>,</p>
            <p>Your email has been verified and your account is now active with username: <code>{u_clean}</code>.</p>
            <p>You can now log in to compare products, read reviews, and jump straight to Flipkart deals.</p>
        </div>
        """
        ok, _ = dispatch_async_email(e_clean, "Welcome to AGChatbot!", welcome_html)
        if ok:
            return True, "Account verified & registered! Welcome email sent."
        return True, "Account verified & registered! You can log in now."
    except sqlite3.IntegrityError as e:
        conn.close()
        err_msg = str(e)
        if "email" in err_msg:
            return False, "This Email ID is already registered!"
        return False, "Username already taken! Choose another."


def verify_signup_otp_and_register(username, full_name, email, password, otp):
    """Verifies signup OTP from SQLite, registers the user, clears OTP, and sends welcome email."""
    e_clean = email.strip().lower()
    if not username.strip() or not full_name.strip() or not e_clean or not password.strip() or not otp.strip():
        return False, "All fields including OTP are required!"

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT otp FROM otp_verification WHERE email = ?", (e_clean,))
    record = cursor.fetchone()
    conn.close()

    if not record:
        return False, "Please click 'Send Verification OTP' first!"
    if record[0] != otp.strip():
        return False, "Invalid OTP code! Please check and try again."

    success, msg = register_user(username, full_name, e_clean, password)
    if success:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM otp_verification WHERE email = ?", (e_clean,))
        conn.commit()
        conn.close()
    return success, msg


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
        <p>Your 6-digit OTP code is: <b style="font-size: 20px; color: #6D28D9;">{otp}</b></p>
    </div>
    """
    ok, err = dispatch_async_email(e_clean, "Your Password Reset OTP Code", otp_html)
    print(f"🔑 RESET OTP FOR {e_clean}: {otp}", flush=True)
    if ok:
        return True, f"Verification OTP code sent to {e_clean}!"
    return False, f"Could not send OTP email ({err}). Check server logs."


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

    hashed = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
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

    if bcrypt.checkpw(password.encode("utf-8"), user[0].encode("utf-8")):
        payload = {
            "username": u_clean,
            "full_name": user[3],
            "email": user[2],
            "role": user[1],
            "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24),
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


def save_chat_message(username, session_id, role, content, confidence=None):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO chat_history (username, session_id, role, content, confidence) VALUES (?, ?, ?, ?, ?)",
        (username.lower(), session_id, role, content, confidence),
    )
    conn.commit()
    conn.close()


def get_user_sessions(username):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT session_id, content FROM chat_history WHERE username = ? AND role = 'user' GROUP BY session_id ORDER BY id DESC",
        (username.lower(),),
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {"session_id": r[0], "title": r[1][:22] + "..." if len(r[1]) > 22 else r[1]}
        for r in rows
    ]


def load_user_chat_history(username, session_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT role, content, confidence FROM chat_history WHERE username = ? AND session_id = ? ORDER BY id ASC",
        (username.lower(), session_id),
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {"role": row[0], "content": row[1], "confidence": row[2]}
        for row in rows
    ]


# --- PERSISTENT CART & DETERMINISTIC BILLING FUNCTIONS ---

def add_to_cart(username: str, product_name: str, unit_price: float = 0.0, quantity: int = 1):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    u_clean = username.lower()
    p_clean = product_name.strip()
    cursor.execute(
        "SELECT id, quantity FROM cart_items WHERE username = ? AND LOWER(product_name) = LOWER(?)",
        (u_clean, p_clean)
    )
    row = cursor.fetchone()
    if row:
        cursor.execute("UPDATE cart_items SET quantity = ? WHERE id = ?", (row[1] + int(quantity), row[0]))
    else:
        cursor.execute(
            "INSERT INTO cart_items (username, product_name, unit_price, quantity) VALUES (?, ?, ?, ?)",
            (u_clean, p_clean, float(unit_price), int(quantity))
        )
    conn.commit()
    conn.close()


def get_cart_items(username: str):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, product_name, unit_price, quantity FROM cart_items WHERE username = ? ORDER BY added_at DESC",
        (username.lower(),)
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {"id": r[0], "product_name": r[1], "unit_price": r[2], "quantity": r[3]}
        for r in rows
    ]


def remove_cart_item(username: str, item_id: int):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM cart_items WHERE id = ? AND username = ?", (item_id, username.lower()))
    conn.commit()
    conn.close()


def clear_cart(username: str):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM cart_items WHERE username = ?", (username.lower(),))
    conn.commit()
    conn.close()


def calculate_cart_bill(username: str) -> dict:
    items = get_cart_items(username)
    subtotal = sum(item["unit_price"] * item["quantity"] for item in items)
    gst = round(subtotal * 0.18, 2)
    grand_total = round(subtotal + gst, 2)
    return {
        "items": items,
        "subtotal": round(subtotal, 2),
        "gst": gst,
        "grand_total": grand_total,
        "total_qty": sum(item["quantity"] for item in items)
    }
