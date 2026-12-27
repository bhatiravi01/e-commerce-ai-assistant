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
    page_title="Enterprise AI Shopping Platform",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- SESSION DEFAULTS ---
if "theme" not in st.session_state:
    st.session_state.theme = "Dark"  # Default: Obsidian Black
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
    """Injects clean Obsidian Dark or Crisp Light CSS with zero top white bar."""
    if theme == "Dark":
        bg = "#09090b"
        sidebar_bg = "#0e0e11"
        surface = "#131317"
        surface_hover = "#1c1c22"
        border = "rgba(255, 255, 255, 0.10)"
        border_strong = "rgba(99, 102, 241, 0.55)"
        text_primary = "#f4f4f5"
        text_muted = "#a1a1aa"
        accent = "#6366f1"
        accent_grad = "linear-gradient(135deg, #6366f1 0%, #8b5cf6 55%, #ec4899 100%)"
        input_bg = "#0e0e12"
        shadow = "0 10px 34px rgba(0, 0, 0, 0.50)"
        user_msg_bg = "linear-gradient(135deg, rgba(99, 102, 241, 0.16), rgba(139, 92, 246, 0.10))"
        bot_msg_bg = "#121216"
    else:
        bg = "#f8fafc"
        sidebar_bg = "#ffffff"
        surface = "#ffffff"
        surface_hover = "#f1f5f9"
        border = "rgba(15, 23, 42, 0.12)"
        border_strong = "rgba(79, 70, 229, 0.50)"
        text_primary = "#0f172a"
        text_muted = "#475569"
        accent = "#4f46e5"
        accent_grad = "linear-gradient(135deg, #4f46e5 0%, #7c3aed 55%, #db2777 100%)"
        input_bg = "#ffffff"
        shadow = "0 8px 28px rgba(15, 23, 42, 0.07)"
        user_msg_bg = "linear-gradient(135deg, rgba(79, 70, 229, 0.09), rgba(124, 58, 237, 0.05))"
        bot_msg_bg = "#ffffff"

    st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    background-color: {bg} !important;
    color: {text_primary} !important;
}}

/* FIX: Remove white top header bar completely */
header[data-testid="stHeader"] {{
    background-color: {bg} !important;
    border-bottom: none !important;
}}
#MainMenu, footer, [data-testid="stToolbar"] {{
    visibility: hidden !important;
    height: 0px !important;
}}

/* Proper spacing so Dark/Light toggle is NEVER clipped */
.block-container {{
    padding-top: 2.2rem !important;
    padding-bottom: 4rem !important;
    max-width: 1160px !important;
}}

/* Sidebar styling */
[data-testid="stSidebar"] {{
    background-color: {sidebar_bg} !important;
    border-right: 1px solid {border} !important;
}}
[data-testid="stSidebar"] * {{
    color: {text_primary};
}}

/* Theme Segmented Toggle Visibility Fix */
[data-testid="stSegmentedControl"] {{
    background: {surface} !important;
    border: 1px solid {border} !important;
    border-radius: 10px !important;
    padding: 3px !important;
}}
[data-testid="stSegmentedControl"] button {{
    color: {text_primary} !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
    border-radius: 8px !important;
}}
[data-testid="stSegmentedControl"] button[aria-pressed="true"] {{
    background: {accent} !important;
    color: #ffffff !important;
}}

/* Clean Tabs with BIGGER readable labels (no stickers) */
.stTabs [data-baseweb="tab-list"] {{
    gap: 8px;
    background: {surface_hover};
    padding: 6px;
    border-radius: 12px;
    border: 1px solid {border};
    margin-bottom: 18px;
}}
.stTabs [data-baseweb="tab"] {{
    border-radius: 9px !important;
    color: {text_muted} !important;
    font-size: 1.02rem !important;
    font-weight: 700 !important;
    padding: 10px 20px !important;
    letter-spacing: -0.01em !important;
}}
.stTabs [aria-selected="true"] {{
    background: {surface} !important;
    color: {text_primary} !important;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.20) !important;
}}
.stTabs [data-baseweb="tab-highlight"] {{
    display: none !important;
}}

/* Hero / Info Cards */
.hero-card {{
    background: {surface};
    border: 1px solid {border};
    border-radius: 20px;
    padding: 26px 30px;
    margin-bottom: 20px;
    box-shadow: {shadow};
    position: relative;
    overflow: hidden;
}}
.hero-card::before {{
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: {accent_grad};
}}
.hero-title {{
    font-size: 2.05rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    margin: 0;
    line-height: 1.18;
    background: {accent_grad};
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}}
.hero-subtitle {{
    color: {text_muted};
    font-size: 0.96rem;
    margin-top: 10px;
    margin-bottom: 0;
    line-height: 1.55;
}}
.status-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 16px;
}}
.status-pill {{
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font-size: 0.76rem;
    font-weight: 600;
    padding: 5px 12px;
    border-radius: 999px;
    background: {surface_hover};
    border: 1px solid {border};
    color: {text_primary};
}}
.dot-live {{
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #10b981;
    box-shadow: 0 0 8px #10b981;
}}

/* Architecture Highlights on Login Page */
.arch-card {{
    background: {surface};
    border: 1px solid {border};
    border-radius: 16px;
    padding: 18px 20px;
    margin-top: 14px;
}}
.arch-title {{
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: {text_muted};
    margin-bottom: 12px;
}}
.arch-item {{
    padding: 10px 0;
    border-bottom: 1px solid {border};
}}
.arch-item:last-child {{
    border-bottom: none;
    padding-bottom: 0;
}}
.arch-item-head {{
    font-size: 0.92rem;
    font-weight: 700;
    color: {text_primary};
}}
.arch-item-desc {{
    font-size: 0.82rem;
    color: {text_muted};
    margin-top: 2px;
}}

/* Chat Messages */
.stChatMessage {{
    background: {bot_msg_bg} !important;
    border: 1px solid {border} !important;
    border-radius: 16px !important;
    padding: 16px 20px !important;
    margin-bottom: 12px !important;
    box-shadow: {shadow} !important;
}}
.stChatMessage:has([data-testid="chatAvatarIcon-user"]) {{
    background: {user_msg_bg} !important;
    border-color: {border_strong} !important;
}}

/* Buttons */
.stButton > button, .stDownloadButton > button {{
    background: {surface} !important;
    color: {text_primary} !important;
    border: 1px solid {border} !important;
    border-radius: 11px !important;
    font-weight: 600 !important;
    font-size: 0.92rem !important;
    padding: 0.6rem 1rem !important;
    transition: all 0.18s ease !important;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{
    background: {surface_hover} !important;
    border-color: {border_strong} !important;
    transform: translateY(-1px) !important;
}}
.stButton > button[kind="primary"] {{
    background: {accent_grad} !important;
    color: #ffffff !important;
    border: none !important;
    font-weight: 700 !important;
}}
.stButton > button[kind="primary"]:hover {{
    opacity: 0.94 !important;
    box-shadow: 0 8px 24px rgba(99, 102, 241, 0.40) !important;
}}

/* Inputs */
.stTextInput label {{
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    color: {text_primary} !important;
}}
.stTextInput input, .stChatInput textarea {{
    background-color: {input_bg} !important;
    color: {text_primary} !important;
    border: 1px solid {border} !important;
    border-radius: 11px !important;
    padding: 11px 14px !important;
}}
.stTextInput input:focus, .stChatInput textarea:focus {{
    border-color: {accent} !important;
    box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.25) !important;
}}

/* Bottom Chat Input Wrapper */
[data-testid="stBottom"] {{
    background: {bg} !important;
    border-top: 1px solid {border} !important;
}}

/* Metric Cards */
[data-testid="stMetric"] {{
    background: {surface} !important;
    border: 1px solid {border} !important;
    border-radius: 16px !important;
    padding: 18px 20px !important;
    box-shadow: {shadow} !important;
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
.conf-high {{
    background: rgba(16, 185, 129, 0.14);
    color: #10b981;
    border: 1px solid rgba(16, 185, 129, 0.35);
}}
.conf-low {{
    background: rgba(245, 158, 11, 0.14);
    color: #f59e0b;
    border: 1px solid rgba(245, 158, 11, 0.35);
}}
.conf-out {{
    background: rgba(239, 68, 68, 0.14);
    color: #ef4444;
    border: 1px solid rgba(239, 68, 68, 0.35);
}}
.meta-tag {{
    color: {text_muted};
    font-size: 0.74rem;
    margin-left: 8px;
}}

/* Sidebar Profile Card */
.profile-card {{
    background: {surface};
    border: 1px solid {border};
    border-radius: 14px;
    padding: 12px 14px;
    margin-bottom: 10px;
}}
.profile-name {{
    font-weight: 700;
    font-size: 0.92rem;
    color: {text_primary};
}}
.profile-user {{
    font-size: 0.76rem;
    color: {text_muted};
}}

hr {{
    border-color: {border} !important;
}}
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
        css_class = "conf-out"
        icon = "🔴"
        status = "Out of Domain"
    elif "Low Confidence" in content or (conf_num is not None and conf_num < 81.0):
        css_class = "conf-low"
        icon = "🟠"
        status = "Low Confidence"
    else:
        css_class = "conf-high"
        icon = "🟢"
        status = "High Confidence"

    extra = f'<span class="meta-tag">{meta_text}</span>' if meta_text else ""
    st.markdown(
        f'<div class="conf-badge {css_class}">{icon} {label} · {status}</div>{extra}',
        unsafe_allow_html=True
    )


# --- AUTHENTICATION PORTAL (ENTERPRISE SPLIT LAYOUT) ---
if not st.session_state.authenticated:
    top_l, top_r = st.columns([5, 1.3])
    with top_r:
        selected_theme = st.segmented_control(
            "Theme",
            options=["Dark", "Light"],
            default=st.session_state.theme,
            label_visibility="collapsed"
        )
        if selected_theme and selected_theme != st.session_state.theme:
            st.session_state.theme = selected_theme
            st.rerun()

    left_col, gap_col, right_col = st.columns([1.15, 0.12, 1])

    with left_col:
        st.markdown("""
<div class="hero-card" style="margin-top: 10px;">
    <div style="font-size: 0.78rem; font-weight: 700; letter-spacing: 0.1em; color: #818cf8; text-transform: uppercase; margin-bottom: 10px;">
        AGChatbot · Production RAG Platform
    </div>
    <h1 class="hero-title">Enterprise AI Shopping Platform</h1>
    <p class="hero-subtitle">
        A production-grade conversational commerce engine combining semantic vector retrieval,
        adaptive dual-LLM routing, and confidence-gated guardrails.
    </p>
    <div class="status-row">
        <span class="status-pill"><span class="dot-live"></span> AstraDB Vector Store</span>
        <span class="status-pill">BGE-Base-EN v1.5</span>
        <span class="status-pill">Dual Groq LLMs</span>
        <span class="status-pill">JWT + Bcrypt Auth</span>
    </div>
</div>

<div class="arch-card">
    <div class="arch-title">System Architecture</div>
    <div class="arch-item">
        <div class="arch-item-head">Adaptive Query Routing</div>
        <div class="arch-item-desc">Routes simple lookups to GPT-OSS-20B and complex comparisons to GPT-OSS-120B.</div>
    </div>
    <div class="arch-item">
        <div class="arch-item-head">Calibrated Confidence Gate (0.81)</div>
        <div class="arch-item-desc">Prevents hallucinations using cosine similarity scoring with a 3-strike out-of-domain fallback.</div>
    </div>
    <div class="arch-item">
        <div class="arch-item-head">Direct Flipkart Commerce Links</div>
        <div class="arch-item-desc">Every recommendation surfaces clickable Flipkart product links and structured comparisons.</div>
    </div>
    <div class="arch-item">
        <div class="arch-item-head">Persistent Telemetry & Audit Logs</div>
        <div class="arch-item-desc">SQLite session tracking with JWT-protected APIs, rate limiting, and TXT/JSON exports.</div>
    </div>
</div>
""", unsafe_allow_html=True)

    with right_col:
        st.markdown('<div style="height: 10px;"></div>', unsafe_allow_html=True)
        tab_login, tab_reg, tab_reset = st.tabs(["Sign In", "Create Account", "Reset Password"])

        with tab_login:
            st.markdown("### Welcome Back")
            username_in = st.text_input("Username", key="login_user", placeholder="Enter your username")
            password_in = st.text_input("Password", type="password", key="login_pass", placeholder="Enter your password")

            if st.button("Sign In", type="primary", use_container_width=True):
                if username_in.strip() and password_in.strip():
                    success, res, full_name = login_user(username_in, password_in)
                    if success:
                        st.session_state.authenticated = True
                        st.session_state.jwt_token = res
                        st.session_state.username = username_in.strip().lower()
                        st.session_state.full_name = full_name
                        st.session_state.active_session_id = f"session_{str(uuid.uuid4())[:6]}"
                        st.success(f"Welcome back, {full_name}!")
                        st.rerun()
                    else:
                        st.error(res)
                else:
                    st.warning("Please enter both Username and Password.")

        with tab_reg:
            st.markdown("### Create Your Account")
            new_fname = st.text_input("Full Name", key="reg_fname", placeholder="e.g., Ravindra Bhati")
            new_user = st.text_input("Choose Username", key="reg_user", placeholder="Unique username")
            new_email = st.text_input("Email Address", key="reg_email", placeholder="you@example.com")
            new_pass = st.text_input("Password", type="password", key="reg_pass", placeholder="Create a strong password")

            if st.button("Create Account", type="primary", use_container_width=True):
                if new_fname.strip() and new_user.strip() and new_email.strip() and new_pass.strip():
                    success, msg = register_user(new_user, new_fname, new_email, new_pass)
                    if success:
                        st.success(msg)
                    else:
                        st.error(msg)
                else:
                    st.warning("Please fill in all required fields.")

        with tab_reset:
            st.markdown("### Reset Password via OTP")
            reset_email = st.text_input("Registered Email", key="rst_email", placeholder="you@example.com")

            if st.button("Send Verification OTP", use_container_width=True):
                if reset_email.strip():
                    success, msg = send_password_reset_otp(reset_email)
                    if success:
                        st.success(msg)
                    else:
                        st.error(msg)
                else:
                    st.warning("Please enter your registered email ID.")

            st.markdown("---")
            input_otp = st.text_input("Enter 6-Digit OTP", key="rst_otp", placeholder="123456")
            new_password = st.text_input("New Password", type="password", key="rst_newpass")

            if st.button("Update Password", type="primary", use_container_width=True):
                if reset_email.strip() and input_otp.strip() and new_password.strip():
                    success, msg = verify_otp_and_reset_password(reset_email, input_otp, new_password)
                    if success:
                        st.success(msg)
                    else:
                        st.error(msg)
                else:
                    st.warning("Please fill OTP and new password.")

# --- SECURE MAIN DASHBOARD ---
else:
    with st.sidebar:
        st.markdown("""
<div style="padding: 4px 0 10px 0;">
    <div style="font-size: 1.25rem; font-weight: 800; letter-spacing: -0.02em;">AGChatbot Pro</div>
    <div style="font-size: 0.76rem; color: #a1a1aa;">Enterprise RAG Assistant</div>
</div>
""", unsafe_allow_html=True)

        st.caption("APPEARANCE")
        chosen_theme = st.segmented_control(
            "Theme Mode",
            options=["Dark", "Light"],
            default=st.session_state.theme,
            label_visibility="collapsed"
        )
        if chosen_theme and chosen_theme != st.session_state.theme:
            st.session_state.theme = chosen_theme
            st.rerun()

        st.markdown("---")

        is_admin = st.session_state.username in ["admin", "ravindrabhati", "ravindrabhati1007"]
        if is_admin:
            view_mode = st.radio("Workspace", ["Shopping Chat", "System Telemetry (Admin)"])
        else:
            view_mode = "Shopping Chat"

        if view_mode == "Shopping Chat":
            if st.button("+ New Chat", use_container_width=True, type="primary"):
                st.session_state.active_session_id = f"session_{str(uuid.uuid4())[:6]}"
                st.session_state.active_suggestions = []
                st.rerun()

            st.markdown("##### Recent Sessions")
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
        if history and view_mode == "Shopping Chat":
            with st.expander("Export Audit Logs"):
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
<div class="hero-card">
    <h1 class="hero-title">System Telemetry & Analytics</h1>
    <p class="hero-subtitle">Real-time database metrics, security guardrails, and RAG confidence tracking.</p>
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
        c3.metric("RAG Queries", total_queries)
        c4.metric("Confidence Gate", "81.0% Cutoff")

    # --- USER CHAT VIEW ---
    else:
        st.markdown("""
<div class="hero-card">
    <h1 class="hero-title">Enterprise AI Shopping Assistant</h1>
    <p class="hero-subtitle">Ask about smartphones, laptops, earbuds, specs, comparisons, or budget picks.</p>
    <div class="status-row">
        <span class="status-pill"><span class="dot-live"></span> AstraDB Vector RAG</span>
        <span class="status-pill">BGE-Base-EN v1.5</span>
        <span class="status-pill">Guardrail Cutoff: 81%</span>
        <span class="status-pill">Groq GPT-OSS</span>
    </div>
</div>
""", unsafe_allow_html=True)

        history = load_user_chat_history(st.session_state.username, st.session_state.active_session_id)

        if not history:
            st.markdown(f"#### Welcome, {st.session_state.full_name}")
            st.caption("Pick a quick starter below or type your custom question:")

            q1, q2, q3, q4 = st.columns(4)
            if q1.button("5G Smartphones\nUnder ₹20,000", use_container_width=True):
                st.session_state.pending_prompt = "Show top rated 5G smartphones under ₹20,000 with good battery life"
                st.rerun()
            if q2.button("Student Laptops\nUnder ₹50,000", use_container_width=True):
                st.session_state.pending_prompt = "Recommend lightweight laptops for students with 16GB RAM"
                st.rerun()
            if q3.button("Wireless Earbuds\nWith ANC", use_container_width=True):
                st.session_state.pending_prompt = "Show best wireless earbuds with Noise Cancellation under ₹3,000"
                st.rerun()
            if q4.button("Stationeries\n& Notebooks", use_container_width=True):
                st.session_state.pending_prompt = "Show top rated notebooks and pens for university note-taking"
                st.rerun()

            st.markdown("---")

        for msg in history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant":
                    render_confidence_badge(msg["content"], msg.get("confidence"))

        if st.session_state.active_suggestions:
            st.markdown("##### Suggested Follow-ups")
            cols = st.columns(len(st.session_state.active_suggestions))
            for idx, sug in enumerate(st.session_state.active_suggestions):
                clean_sug_text = sug.replace("💡 ", "")
                if cols[idx].button(sug, key=f"sug_{idx}", use_container_width=True):
                    st.session_state.pending_prompt = clean_sug_text
                    st.rerun()

        input_text = st.chat_input("Ask about laptops, earbuds, smartphones, specs, or prices...")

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
            with st.spinner("Searching product catalog & generating answer..."):
                reply, suggestions, confidence = rag_engine.generate_response(
                    user_query=active_user_query,
                    session_id=st.session_state.active_session_id,
                    jwt_token=st.session_state.jwt_token
                )
            elapsed_time = round(time.time() - start_time, 2)

            with st.chat_message("assistant"):
                st.markdown(reply)
                render_confidence_badge(reply, confidence, meta_text=f"{elapsed_time}s · AstraDB RAG")

            st.session_state.active_suggestions = suggestions
            st.rerun()
