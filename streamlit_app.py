# import streamlit as st
# from flipkart.data_ingestion import data_ingestion
# from flipkart.retrieval_generation import build_chain

# # Page configuration
# st.set_page_config(
#     page_title="Flipkart Chatbot",
#     page_icon="🛒",
#     layout="centered"
# )

# st.title("🛒 Flipkart Product Chatbot")

# # Load chain once (cached)
# @st.cache_resource
# def load_chain():
#     vstore = data_ingestion("done")
#     return build_chain(vstore)

# chain = load_chain()

# # Initialize session state
# if "messages" not in st.session_state:
#     st.session_state.messages = []

# if "session_id" not in st.session_state:
#     st.session_state.session_id = "streamlit_user"

# # Display chat history
# for msg in st.session_state.messages:
#     with st.chat_message(msg["role"]):
#         st.markdown(msg["content"])

# # User input
# prompt = st.chat_input("Type your message...")

# if prompt:
#     # Store user message
#     st.session_state.messages.append({
#         "role": "user",
#         "content": prompt
#     })

#     with st.chat_message("user"):
#         st.markdown(prompt)

#     # Get bot response
#     try:
#         response = chain.invoke(
#             {"input": prompt},
#             config={
#                 "configurable": {
#                     "session_id": st.session_state.session_id
#                 }
#             }
#         )
        
#         # Handle response from our guardrail chain
#         # Our chain returns AIMessage objects with content attribute
#         if hasattr(response, 'content'):
#             answer = response.content
#         elif isinstance(response, dict):
#             answer = response.get("output", str(response))
#         else:
#             answer = str(response)

#     except Exception as e:
#         # Log error for debugging (can be removed in production)
#         print(f"Debug - Error details: {str(e)}")
#         # User-friendly error message
#         answer = "I encountered an issue. Please try asking in a different way."

#     # Store assistant response
#     st.session_state.messages.append({
#         "role": "assistant",
#         "content": answer
#     })

#     with st.chat_message("assistant"):
#         st.markdown(answer)

# # Optional: Add a clear chat button in sidebar
# with st.sidebar:
#     st.markdown("### Chat Controls")
#     if st.button("Clear Chat History"):
#         st.session_state.messages = []
#         # Also clear the session history in the chain
#         if "session_id" in st.session_state:
#             # You might want to add a function to clear history from store
#             pass
#         st.rerun()
    
#     st.markdown("---")
#     st.markdown("### About")
#     st.markdown("This chatbot helps you find products on Flipkart. Ask about:")
#     st.markdown("- Product recommendations")
#     st.markdown("- Product features")
#     st.markdown("- Comparisons")

# import streamlit as st
# from flipkart.data_ingestion import data_ingestion
# from flipkart.retrieval_generation import build_chain

# # Page configuration
# st.set_page_config(
#     page_title="Flipkart Chatbot", page_icon="🛒", layout="centered"
# )

# st.title("🛒 Flipkart Product Chatbot")


# # Load chain once (cached)
# @st.cache_resource
# def load_chain():
#   vstore = data_ingestion("done")
#   return build_chain(vstore)


# chain = load_chain()

# # Initialize session state
# if "messages" not in st.session_state:
#   st.session_state.messages = []

# if "session_id" not in st.session_state:
#   st.session_state.session_id = "streamlit_user"

# # Display chat history
# for msg in st.session_state.messages:
#   with st.chat_message(msg["role"]):
#     st.markdown(msg["content"], unsafe_allow_html=True)

# # User input
# prompt = st.chat_input("Type your message...")

# if prompt:
#   # Store user message
#   st.session_state.messages.append({"role": "user", "content": prompt})

#   with st.chat_message("user"):
#     st.markdown(prompt)

#   # Get bot response
#   try:
#     response = chain.invoke(
#         {"input": prompt},
#         config={"configurable": {"session_id": st.session_state.session_id}},
#     )

#     # Handle response from our guardrail chain
#     # Our chain returns AIMessage objects with content attribute
#     if hasattr(response, "content"):
#       answer = response.content
#     elif isinstance(response, dict):
#       answer = response.get("output", str(response))
#     else:
#       answer = str(response)

#   except Exception as e:
#     # Log error for debugging (can be removed in production)
#     print(f"Debug - Error details: {str(e)}")
#     # User-friendly error message
#     answer = "I encountered an issue. Please try asking in a different way."

#   # Store assistant response
#   st.session_state.messages.append({"role": "assistant", "content": answer})

#   with st.chat_message("assistant"):
#     st.markdown(answer, unsafe_allow_html=True)

# # Optional: Add a clear chat button in sidebar
# with st.sidebar:
#   st.markdown("### Chat Controls")
#   if st.button("Clear Chat History"):
#     st.session_state.messages = []
#     # Also clear the session history in the chain
#     if "session_id" in st.session_state:
#       # You might want to add a function to clear history from store
#       pass
#     st.rerun()

#   st.markdown("---")
#   st.markdown("### About")
#   st.markdown("This chatbot helps you find products on Flipkart. Ask about:")
#   st.markdown("- Product recommendations")
#   st.markdown("- Product features")

import streamlit as st
import uuid
import time
import json
import sqlite3
from flipkart.retrieval_generation import ECommerceRAGEngine
from auto_db import (
    register_user,
    login_user,
    send_password_reset_otp,
    verify_otp_and_reset_password,
    load_user_chat_history,
    get_user_sessions
)

st.set_page_config(
    page_title="AGChatbot — Smart Shopping Assistant",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- SESSION DEFAULTS ---
if "theme" not in st.session_state:
    st.session_state.theme = "Light"  # Default: Crisp ShopMax Light
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "jwt_token" not in st.session_state:
    st.session_state.jwt_token = None
if "username" not in st.session_state:
    st.session_state.username = None
if "full_name" not in st.session_state:
    st.session_state.full_name = None
if "active_session_id" not in st.session_state:
    st.session_state.active_session_id = str(uuid.uuid4())[:8]
if "active_suggestions" not in st.session_state:
    st.session_state.active_suggestions = []
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None


def inject_theme_css(theme: str):
    """ShopMax-inspired Royal Purple & Clean White (Light) / Obsidian (Dark) theme."""
    if theme == "Light":
        bg = "#F8F7FC"
        sidebar_bg = "#FFFFFF"
        surface = "#FFFFFF"
        surface_soft = "#F3F0FF"
        border = "#E7E2F7"
        text_primary = "#171429"
        text_muted = "#645F7A"
        accent = "#6D28D9"
        accent_hover = "#5B21B6"
        hero_grad = "linear-gradient(135deg, #EDE9FE 0%, #F5F3FF 55%, #DDD6FE 100%)"
        input_bg = "#FFFFFF"
        shadow = "0 10px 30px rgba(109, 40, 217, 0.08)"
    else:
        bg = "#0C0B14"
        sidebar_bg = "#12101D"
        surface = "#181526"
        surface_soft = "#231E3A"
        border = "rgba(167, 139, 250, 0.18)"
        text_primary = "#F5F3FF"
        text_muted = "#A6A0C0"
        accent = "#7C3AED"
        accent_hover = "#6D28D9"
        hero_grad = "linear-gradient(135deg, #2E1065 0%, #1E1B4B 60%, #181526 100%)"
        input_bg = "#12101D"
        shadow = "0 12px 34px rgba(0, 0, 0, 0.45)"

    st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    background-color: {bg} !important;
    color: {text_primary} !important;
}}

header[data-testid="stHeader"] {{
    background-color: {bg} !important;
    border-bottom: none !important;
}}
#MainMenu, footer, [data-testid="stToolbar"] {{
    visibility: hidden !important;
    height: 0px !important;
}}

.block-container {{
    padding-top: 1.8rem !important;
    padding-bottom: 4.5rem !important;
    max-width: 1180px !important;
}}

/* Sidebar */
[data-testid="stSidebar"] {{
    background-color: {sidebar_bg} !important;
    border-right: 1px solid {border} !important;
}}
[data-testid="stSidebar"] * {{
    color: {text_primary};
}}

/* Segmented Toggle (Light / Dark) */
div[data-testid="stSegmentedControl"] {{
    background: {surface} !important;
    border: 1px solid {border} !important;
    border-radius: 999px !important;
    padding: 3px !important;
}}
div[data-testid="stSegmentedControl"] button {{
    background: transparent !important;
    color: {text_muted} !important;
    border: none !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
    font-size: 0.82rem !important;
    padding: 4px 12px !important;
}}
div[data-testid="stSegmentedControl"] button[aria-checked="true"],
div[data-testid="stSegmentedControl"] button[aria-pressed="true"] {{
    background: {accent} !important;
    color: #FFFFFF !important;
}}

/* Login Left Promotional Panel (ShopMax style) */
.auth-brand-panel {{
    background: {hero_grad};
    border: 1px solid {border};
    border-radius: 24px;
    padding: 40px 36px;
    min-height: 490px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: {shadow};
}}
.brand-logo {{
    font-size: 1.45rem;
    font-weight: 800;
    color: {accent};
    letter-spacing: -0.02em;
}}
.brand-logo span {{
    color: {text_primary};
}}
.auth-hero-title {{
    font-size: 2.5rem;
    font-weight: 800;
    line-height: 1.12;
    letter-spacing: -0.03em;
    color: {text_primary};
    margin: 22px 0 12px 0;
}}
.auth-hero-title span {{
    color: {accent};
}}
.auth-hero-sub {{
    font-size: 1rem;
    color: {text_muted};
    line-height: 1.55;
    max-width: 380px;
}}
.trust-grid {{
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 12px;
    margin-top: 28px;
}}
.trust-card {{
    background: {surface};
    border: 1px solid {border};
    border-radius: 14px;
    padding: 12px 14px;
    font-size: 0.85rem;
    font-weight: 600;
    color: {text_primary};
    box-shadow: 0 4px 12px rgba(0,0,0,0.03);
}}
.trust-sub {{
    font-size: 0.74rem;
    font-weight: 400;
    color: {text_muted};
    margin-top: 2px;
}}

/* Auth Right Card */
div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: {surface} !important;
    border: 1px solid {border} !important;
    border-radius: 24px !important;
    padding: 28px 28px 22px 28px !important;
    box-shadow: {shadow} !important;
}}

/* Clean Tabs */
.stTabs [data-baseweb="tab-list"] {{
    display: flex !important;
    gap: 6px !important;
    background: {surface_soft} !important;
    padding: 5px !important;
    border-radius: 12px !important;
    margin-bottom: 18px !important;
}}
.stTabs [data-baseweb="tab"] {{
    flex: 1 !important;
    justify-content: center !important;
    border-radius: 9px !important;
    color: {text_muted} !important;
    font-size: 0.92rem !important;
    font-weight: 600 !important;
    padding: 9px 10px !important;
}}
.stTabs [aria-selected="true"] {{
    background: {surface} !important;
    color: {accent} !important;
    font-weight: 700 !important;
    box-shadow: 0 2px 8px rgba(109, 40, 217, 0.12) !important;
}}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {{
    display: none !important;
}}

/* Text Inputs (fixes white eye button in dark mode) */
.stTextInput div[data-baseweb="input"] {{
    background-color: {input_bg} !important;
    border: 1px solid {border} !important;
    border-radius: 12px !important;
}}
.stTextInput div[data-baseweb="input"]:focus-within {{
    border-color: {accent} !important;
    box-shadow: 0 0 0 2px rgba(109, 40, 217, 0.18) !important;
}}
.stTextInput input {{
    background-color: transparent !important;
    color: {text_primary} !important;
    border: none !important;
    padding: 11px 14px !important;
}}
.stTextInput button {{
    background-color: transparent !important;
    color: {text_muted} !important;
    border: none !important;
}}
.stTextInput label {{
    font-size: 0.85rem !important;
    font-weight: 600 !important;
    color: {text_primary} !important;
}}

/* Storefront Hero Banner (Inside App) */
.store-hero {{
    background: {hero_grad};
    border: 1px solid {border};
    border-radius: 22px;
    padding: 28px 34px;
    margin-bottom: 18px;
    box-shadow: {shadow};
}}
.store-badge {{
    display: inline-block;
    background: {surface};
    color: {accent};
    border: 1px solid {border};
    font-size: 0.76rem;
    font-weight: 700;
    padding: 4px 12px;
    border-radius: 999px;
    margin-bottom: 10px;
}}
.store-title {{
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: {text_primary};
    margin: 0;
    line-height: 1.15;
}}
.store-title span {{
    color: {accent};
}}
.store-sub {{
    color: {text_muted};
    font-size: 0.95rem;
    margin-top: 6px;
    margin-bottom: 0;
}}

/* Buttons */
.stButton > button, .stDownloadButton > button {{
    background: {surface} !important;
    color: {text_primary} !important;
    border: 1px solid {border} !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    padding: 0.6rem 1rem !important;
    transition: all 0.18s ease !important;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{
    border-color: {accent} !important;
    color: {accent} !important;
    transform: translateY(-1px) !important;
}}
.stButton > button[kind="primary"] {{
    background: {accent} !important;
    color: #FFFFFF !important;
    border: none !important;
    font-weight: 700 !important;
}}
.stButton > button[kind="primary"]:hover {{
    background: {accent_hover} !important;
    color: #FFFFFF !important;
    box-shadow: 0 8px 20px rgba(109, 40, 217, 0.30) !important;
}}

/* Chat Messages */
.stChatMessage {{
    background: {surface} !important;
    border: 1px solid {border} !important;
    border-radius: 16px !important;
    padding: 16px 20px !important;
    margin-bottom: 12px !important;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04) !important;
}}
.stChatMessage:has([data-testid="chatAvatarIcon-user"]) {{
    background: {surface_soft} !important;
    border-color: {border} !important;
}}

/* Bottom Chat Bar */
[data-testid="stBottom"] {{
    background: {bg} !important;
    border-top: 1px solid {border} !important;
}}
.stChatInput textarea {{
    background-color: {input_bg} !important;
    color: {text_primary} !important;
    border: 1px solid {border} !important;
    border-radius: 12px !important;
}}

/* Metric Cards */
[data-testid="stMetric"] {{
    background: {surface} !important;
    border: 1px solid {border} !important;
    border-radius: 16px !important;
    padding: 18px 20px !important;
}}

/* Confidence Pill Badges */
.conf-badge {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    margin-top: 10px;
}}
.conf-high {{ background: rgba(16, 185, 129, 0.14); color: #059669; border: 1px solid rgba(16, 185, 129, 0.35); }}
.conf-low  {{ background: rgba(245, 158, 11, 0.14); color: #D97706; border: 1px solid rgba(245, 158, 11, 0.35); }}
.conf-out  {{ background: rgba(239, 68, 68, 0.14);  color: #DC2626; border: 1px solid rgba(239, 68, 68, 0.35); }}
.meta-tag  {{ color: {text_muted}; font-size: 0.74rem; margin-left: 8px; }}

/* Sidebar Profile */
.profile-card {{
    background: {surface_soft};
    border: 1px solid {border};
    border-radius: 14px;
    padding: 12px 14px;
    margin-bottom: 10px;
}}
.profile-name {{ font-weight: 700; font-size: 0.92rem; color: {text_primary}; }}
.profile-user {{ font-size: 0.76rem; color: {text_muted}; }}
hr {{ border-color: {border} !important; }}
</style>
""", unsafe_allow_html=True)


inject_theme_css(st.session_state.theme)


@st.cache_resource
def load_engine():
    return ECommerceRAGEngine()


rag_engine = load_engine()


def logout():
    st.session_state.authenticated = False
    st.session_state.jwt_token = None
    st.session_state.username = None
    st.session_state.full_name = None
    st.session_state.active_suggestions = []
    st.session_state.pending_prompt = None
    st.session_state.active_session_id = str(uuid.uuid4())[:8]
    st.rerun()


def render_confidence_badge(content: str, conf_value, meta_text: str = ""):
    if conf_value is None:
        return
    try:
        conf_num = float(conf_value)
        label = f"{conf_num:.1f}%"
    except (ValueError, TypeError):
        conf_num = None
        label = str(conf_value)

    if "Out of Domain" in content:
        css_class, icon, status = "conf-out", "🔴", "Out of Domain"
    elif "Low Confidence" in content or (conf_num is not None and conf_num < 81.0):
        css_class, icon, status = "conf-low", "🟠", "Low Confidence"
    else:
        css_class, icon, status = "conf-high", "🟢", "High Confidence"

    extra = f'<span class="meta-tag">{meta_text}</span>' if meta_text else ""
    st.markdown(
        f'<div class="conf-badge {css_class}">{icon} {label} · {status}</div>{extra}',
        unsafe_allow_html=True
    )


# --- AUTHENTICATION PORTAL (SHOPMAX-INSPIRED SPLIT LAYOUT) ---
if not st.session_state.authenticated:
    _, toggle_col = st.columns([6, 1.3])
    with toggle_col:
        selected_theme = st.segmented_control(
            "Theme",
            options=["Light", "Dark"],
            default=st.session_state.theme,
            label_visibility="collapsed"
        )
        if selected_theme and selected_theme != st.session_state.theme:
            st.session_state.theme = selected_theme
            st.rerun()

    left_col, right_col = st.columns([1.15, 1], gap="large")

    with left_col:
        st.markdown("""
<div class="auth-brand-panel">
    <div>
        <div class="brand-logo">AG<span>Chatbot</span></div>
        <h1 class="auth-hero-title">Welcome <span>Back!</span></h1>
        <p class="auth-hero-sub">
            Sign in to continue your smart shopping journey. Compare products, read quick reviews, and jump straight to Flipkart deals.
        </p>
    </div>
    <div class="trust-grid">
        <div class="trust-card">Smart Picks<div class="trust-sub">Tailored to your budget</div></div>
        <div class="trust-card">Fast Compare<div class="trust-sub">Specs side by side</div></div>
        <div class="trust-card">Direct Links<div class="trust-sub">One-click Flipkart buy</div></div>
        <div class="trust-card">Chat History<div class="trust-sub">Saved & searchable</div></div>
    </div>
</div>
""", unsafe_allow_html=True)

    with right_col:
        with st.container(border=True):
            tab_login, tab_reg, tab_reset = st.tabs(["Login", "Sign Up", "Reset"])

            with tab_login:
                st.markdown("### Login to Your Account")
                st.caption("Enter your details to access your account.")
                username_in = st.text_input("Username", key="login_user", placeholder="Enter your username")
                password_in = st.text_input("Password", type="password", key="login_pass", placeholder="Enter your password")

                if st.button("Sign In →", type="primary", use_container_width=True):
                    if username_in.strip() and password_in.strip():
                        success, res, full_name = login_user(username_in, password_in)
                        if success:
                            st.session_state.authenticated = True
                            st.session_state.jwt_token = res
                            st.session_state.username = username_in.strip().lower()
                            st.session_state.full_name = full_name
                            st.session_state.active_session_id = f"session_{str(uuid.uuid4())[:6]}"
                            st.rerun()
                        else:
                            st.error(res)
                    else:
                        st.warning("Please enter both Username and Password.")

            with tab_reg:
                st.markdown("### Create Account")
                st.caption("Join AGChatbot for faster product discovery.")
                new_fname = st.text_input("Full Name", key="reg_fname", placeholder="Enter your full name")
                new_user = st.text_input("Username", key="reg_user", placeholder="Choose a username")
                new_email = st.text_input("Email Address", key="reg_email", placeholder="you@example.com")
                new_pass = st.text_input("Password", type="password", key="reg_pass", placeholder="Create a password")

                if st.button("Create Account →", type="primary", use_container_width=True):
                    if new_fname.strip() and new_user.strip() and new_email.strip() and new_pass.strip():
                        success, msg = register_user(new_user, new_fname, new_email, new_pass)
                        if success:
                            st.success(msg)
                        else:
                            st.error(msg)
                    else:
                        st.warning("Please fill in all required fields.")

            with tab_reset:
                st.markdown("### Forgot Password?")
                st.caption("Verify your email with a 6-digit OTP.")
                reset_email = st.text_input("Registered Email", key="rst_email", placeholder="you@example.com")
                if st.button("Send OTP", use_container_width=True):
                    if reset_email.strip():
                        success, msg = send_password_reset_otp(reset_email)
                        if success:
                            st.success(msg)
                        else:
                            st.error(msg)
                    else:
                        st.warning("Please enter your registered email.")

                input_otp = st.text_input("6-Digit OTP", key="rst_otp", placeholder="Enter OTP")
                new_password = st.text_input("New Password", type="password", key="rst_newpass", placeholder="Enter new password")

                if st.button("Update Password", type="primary", use_container_width=True):
                    if reset_email.strip() and input_otp.strip() and new_password.strip():
                        success, msg = verify_otp_and_reset_password(reset_email, input_otp, new_password)
                        if success:
                            st.success(msg)
                        else:
                            st.error(msg)
                    else:
                        st.warning("Please fill OTP and new password.")

# --- MAIN STOREFRONT + CHAT DASHBOARD ---
else:
    with st.sidebar:
        st.markdown(f'<div class="brand-logo" style="margin-bottom: 12px;">AG<span>Chatbot</span></div>', unsafe_allow_html=True)

        st.caption("THEME")
        chosen_theme = st.segmented_control(
            "Theme Mode",
            options=["Light", "Dark"],
            default=st.session_state.theme,
            label_visibility="collapsed"
        )
        if chosen_theme and chosen_theme != st.session_state.theme:
            st.session_state.theme = chosen_theme
            st.rerun()

        st.markdown("---")

        is_admin = st.session_state.username in ["admin", "ravindrabhati", "ravindrabhati1007"]
        if is_admin:
            view_mode = st.radio("Workspace", ["Shopping Assistant", "System Telemetry (Admin)"])
        else:
            view_mode = "Shopping Assistant"

        if view_mode == "Shopping Assistant":
            if st.button("+ New Chat", use_container_width=True, type="primary"):
                st.session_state.active_session_id = f"session_{str(uuid.uuid4())[:6]}"
                st.session_state.active_suggestions = []
                st.rerun()

            st.markdown("##### Recent Chats")
            user_sessions = get_user_sessions(st.session_state.username)
            if not user_sessions:
                st.caption("No past chats yet.")
            else:
                for s in user_sessions:
                    s_id = s["session_id"]
                    raw_title = s["title"].replace("Hi", "").replace("hi", "").strip()
                    display_title = raw_title if len(raw_title) > 3 else "Product Inquiry"
                    short_title = f"{display_title[:20]}..." if len(display_title) > 20 else display_title
                    prefix = "● " if s_id == st.session_state.active_session_id else ""
                    if st.button(f"{prefix}{short_title}", key=s_id, use_container_width=True):
                        st.session_state.active_session_id = s_id
                        st.session_state.active_suggestions = []
                        st.rerun()

        st.markdown("---")
        st.markdown(f"""
<div class="profile-card">
    <div class="profile-name">{st.session_state.full_name}</div>
    <div class="profile-user">@{st.session_state.username}</div>
</div>
""", unsafe_allow_html=True)

        history = load_user_chat_history(st.session_state.username, st.session_state.active_session_id)
        if history and view_mode == "Shopping Assistant":
            with st.expander("Export Chat"):
                export_text = f"--- CHAT TRANSCRIPT: {st.session_state.active_session_id} ---\n\n"
                for m in history:
                    export_text += f"[{m['role'].upper()}]: {m['content']}\n\n"

                st.download_button(
                    label="Transcript (TXT)",
                    data=export_text,
                    file_name=f"{st.session_state.active_session_id}_transcript.txt",
                    mime="text/plain",
                    use_container_width=True
                )

                json_export = json.dumps({
                    "session_id": st.session_state.active_session_id,
                    "username": st.session_state.username,
                    "messages": history
                }, indent=2)

                st.download_button(
                    label="Audit Log (JSON)",
                    data=json_export,
                    file_name=f"{st.session_state.active_session_id}_audit.json",
                    mime="application/json",
                    use_container_width=True
                )

        if st.button("Log Out", use_container_width=True):
            logout()

    # --- ADMIN TELEMETRY VIEW ---
    if view_mode == "System Telemetry (Admin)":
        st.markdown("""
<div class="store-hero">
    <div class="store-badge">Admin Dashboard</div>
    <h1 class="store-title">System <span>Telemetry</span></h1>
    <p class="store-sub">Live users, sessions, and query analytics.</p>
</div>
""", unsafe_allow_html=True)

        conn = sqlite3.connect("app_database.db")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        total_users = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(DISTINCT session_id) FROM chat_history")
        total_sessions = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM chat_history WHERE role = 'user'")
        total_queries = cursor.fetchone()[0]
        conn.close()

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Registered Users", total_users, delta="Live")
        c2.metric("Chat Sessions", total_sessions)
        c3.metric("Total Queries", total_queries)
        c4.metric("Confidence Gate", "81.0% Cutoff")

    # --- USER SHOPPING ASSISTANT VIEW ---
    else:
        st.markdown(f"""
<div class="store-hero">
    <div class="store-badge">Smart AI Shopping</div>
    <h1 class="store-title">Shop Smarter, <span>Buy Better</span></h1>
    <p class="store-sub">Hi {st.session_state.full_name} — ask about phones, laptops, earbuds, or stationery and get instant Flipkart links.</p>
</div>
""", unsafe_allow_html=True)

        history = load_user_chat_history(st.session_state.username, st.session_state.active_session_id)

        if not history:
            st.markdown("##### Browse Popular Categories")
            q1, q2, q3, q4 = st.columns(4)
            if q1.button("Smartphones\nUnder ₹20,000", use_container_width=True):
                st.session_state.pending_prompt = "Show top rated 5G smartphones under ₹20,000 with good battery life"
                st.rerun()
            if q2.button("Laptops\nFor Students", use_container_width=True):
                st.session_state.pending_prompt = "Recommend lightweight laptops for students with 16GB RAM"
                st.rerun()
            if q3.button("Earbuds\nWith ANC", use_container_width=True):
                st.session_state.pending_prompt = "Show best wireless earbuds with Noise Cancellation under ₹3,000"
                st.rerun()
            if q4.button("Stationery\n& Notebooks", use_container_width=True):
                st.session_state.pending_prompt = "Show top rated notebooks and pens for university note-taking"
                st.rerun()

            st.markdown("---")

        for msg in history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant":
                    render_confidence_badge(msg["content"], msg.get("confidence"))

        if st.session_state.active_suggestions:
            st.markdown("##### Suggested Next Questions")
            cols = st.columns(len(st.session_state.active_suggestions))
            for idx, sug in enumerate(st.session_state.active_suggestions):
                clean_sug_text = sug.replace("💡 ", "")
                if cols[idx].button(sug, key=f"sug_{idx}", use_container_width=True):
                    st.session_state.pending_prompt = clean_sug_text
                    st.rerun()

        input_text = st.chat_input("Search products... (e.g., best earbuds under ₹2,000)")

        active_user_query = None
        if st.session_state.pending_prompt:
            active_user_query = st.session_state.pending_prompt
            st.session_state.pending_prompt = None
        elif input_text:
            active_user_query = input_text

        if active_user_query:
            with st.chat_message("user"):
                st.markdown(active_user_query)

            start_time = time.time()
            with st.spinner("Searching products..."):
                reply, suggestions, confidence = rag_engine.generate_response(
                    user_query=active_user_query,
                    session_id=st.session_state.active_session_id,
                    jwt_token=st.session_state.jwt_token
                )
            elapsed_time = round(time.time() - start_time, 2)

            with st.chat_message("assistant"):
                st.markdown(reply)
                render_confidence_badge(reply, confidence, meta_text=f"{elapsed_time}s")

            st.session_state.active_suggestions = suggestions
            st.rerun()
