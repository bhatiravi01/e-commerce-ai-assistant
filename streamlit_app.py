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
    page_title="Enterprise AI Assistant",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* Modern font & clean chat bubbles */
    .stChatMessage {
        border-radius: 16px;
        padding: 14px 18px;
        margin-bottom: 10px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        background: rgba(255, 255, 255, 0.02);
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.12);
    }

    /* Sleek buttons with smooth lift */
    .stButton>button {
        border-radius: 10px;
        font-weight: 500;
        border: 1px solid rgba(255, 255, 255, 0.12);
        transition: all 0.2s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(59, 130, 246, 0.28);
        border-color: rgba(59, 130, 246, 0.6);
    }

    /* Confidence Pill Badges */
    .conf-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-top: 6px;
        letter-spacing: 0.02em;
    }
    .conf-high {
        background: rgba(16, 185, 129, 0.15);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.35);
    }
    .conf-low {
        background: rgba(245, 158, 11, 0.15);
        color: #fbbf24;
        border: 1px solid rgba(245, 158, 11, 0.35);
    }
    .conf-out {
        background: rgba(239, 68, 68, 0.15);
        color: #f87171;
        border: 1px solid rgba(239, 68, 68, 0.35);
    }
    .meta-tag {
        color: #9ca3af;
        font-size: 0.75rem;
        margin-left: 8px;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def load_engine():
    return ECommerceRAGEngine()

rag_engine = load_engine()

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
    """Displays a rich color-coded confidence pill badge (threshold: 81%)."""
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

# --- AUTHENTICATION PORTAL ---
if not st.session_state.authenticated:
    st.markdown("<h2 style='text-align: center;'>🛍️ Enterprise AI Shopping Platform</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: gray;'>AI Shopping Assistant & Dynamic Recommendations Engine</p>", unsafe_allow_html=True)
    st.markdown("---")

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        tab_login, tab_reg, tab_reset = st.tabs(["🔑 Sign In", "📝 Register", "🔐 Forgot Password (OTP)"])

        with tab_login:
            st.subheader("Welcome Back")
            username_in = st.text_input("Username", key="login_user")
            password_in = st.text_input("Password", type="password", key="login_pass")
            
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
            st.subheader("Create Account")
            new_fname = st.text_input("Full Name", key="reg_fname")
            new_user = st.text_input("Choose Username", key="reg_user")
            new_email = st.text_input("Email Address", key="reg_email")
            new_pass = st.text_input("Password", type="password", key="reg_pass")
            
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
            st.subheader("Reset Password via Email OTP")
            reset_email = st.text_input("Registered Email", key="rst_email")
            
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
            input_otp = st.text_input("Enter 6-Digit OTP", key="rst_otp")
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
        st.title("🛍️ Shopping Assistant")
        
        is_admin = st.session_state.username in ["admin", "ravindrabhati", "ravindrabhati1007"]
        
        if is_admin:
            view_mode = st.radio("Dashboard View Mode:", ["💬 Shopping Chat", "📊 System Telemetry (Admin)"])
        else:
            view_mode = "💬 Shopping Chat"

        st.markdown("---")

        if view_mode == "💬 Shopping Chat":
            if st.button("➕ New Chat", use_container_width=True, type="primary"):
                st.session_state.active_session_id = f"session_{str(uuid.uuid4())[:6]}"
                st.session_state.active_suggestions = []
                st.rerun()

            st.subheader("📜 Recent History")
            user_sessions = get_user_sessions(st.session_state.username)
            
            if not user_sessions:
                st.caption("No past chats found.")
            else:
                for s in user_sessions:
                    s_id = s["session_id"]
                    raw_title = s['title'].replace("Hi", "").replace("hi", "").strip()
                    display_title = raw_title if len(raw_title) > 3 else "Product Inquiry"
                    
                    title_text = f"💬 {display_title[:18]}..." if len(display_title) > 18 else f"💬 {display_title}"
                    if s_id == st.session_state.active_session_id:
                        title_text = f"👉 **{display_title[:18]}**"

                    if st.button(title_text, key=s_id, use_container_width=True):
                        st.session_state.active_session_id = s_id
                        st.session_state.active_suggestions = []
                        st.rerun()

        st.markdown("---")
        st.markdown("### 👤 Account Profile")
        st.write(f"Name: **{st.session_state.full_name}**")
        st.write(f"Username: `{st.session_state.username}`")

        history = load_user_chat_history(st.session_state.username, st.session_state.active_session_id)
        if history and view_mode == "💬 Shopping Chat":
            st.markdown("### 📥 Export Audit Logs")
            
            export_text = f"--- CHAT TRANSCRIPT: {st.session_state.active_session_id} ---\n\n"
            for m in history:
                export_text += f"[{m['role'].upper()}]: {m['content']}\n\n"
            
            st.download_button(
                label="📄 Export Transcript (TXT)",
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
                label="📊 Export Audit Log (JSON)",
                data=json_export,
                file_name=f"{st.session_state.active_session_id}_audit.json",
                mime="application/json",
                use_container_width=True
            )
        
        st.markdown("---")
        if st.button("🚪 Log Out", type="secondary", use_container_width=True):
            logout()

    # --- ADMIN VIEW ---
    if view_mode == "📊 System Telemetry (Admin)":
        st.title("📊 Platform System Telemetry & Analytics")
        st.caption("Real-time database statistics, security guardrails, and RAG telemetry metrics.")
        st.markdown("---")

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
        c1.metric("Registered Users", total_users, delta="+1 Active")
        c2.metric("Total Chat Sessions", total_sessions)
        c3.metric("RAG Queries Handled", total_queries)
        c4.metric("Rate-Limiting Policy", "10 req/min (Active)")

    # --- USER CHAT VIEW ---
    else:
        st.title("🛍️ Enterprise AI Shopping Assistant")
        st.caption("Ask questions about smartphones, stationeries, notebooks, laptops, specs, or prices.")
        st.markdown("---")

        history = load_user_chat_history(st.session_state.username, st.session_state.active_session_id)

        if not history:
            st.markdown(f"### 👋 Welcome, {st.session_state.full_name}!")
            st.caption("Select a quick category card or type your custom shopping query below:")
            
            q1, q2, q3, q4 = st.columns(4)
            if q1.button("📱 5G Smartphones\nUnder ₹20,000", use_container_width=True):
                st.session_state.pending_prompt = "Show top rated 5G smartphones under ₹20,000 with good battery life"
                st.rerun()
            if q2.button("💻 Student Laptops\nUnder ₹50,000", use_container_width=True):
                st.session_state.pending_prompt = "Recommend lightweight laptops for students with 16GB RAM"
                st.rerun()
            if q3.button("🎧 Wireless Earbuds\nWith ANC", use_container_width=True):
                st.session_state.pending_prompt = "Show best wireless earbuds with Noise Cancellation under ₹3,000"
                st.rerun()
            if q4.button("✏️ Premium Stationeries\n& Notebooks", use_container_width=True):
                st.session_state.pending_prompt = "Show top rated notebooks and pens for university note-taking"
                st.rerun()

            st.markdown("---")

        for msg in history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant":
                    render_confidence_badge(msg["content"], msg.get("confidence"))

        if st.session_state.active_suggestions:
            st.markdown("#### 💡 Suggested Next Questions")
            cols = st.columns(len(st.session_state.active_suggestions))
            for idx, sug in enumerate(st.session_state.active_suggestions):
                clean_sug_text = sug.replace("💡 ", "")
                if cols[idx].button(sug, key=f"sug_{idx}", use_container_width=True):
                    st.session_state.pending_prompt = clean_sug_text
                    st.rerun()

        input_text = st.chat_input("Ask about laptops, stationeries, specs, or prices...")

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
            with st.spinner("Processing RAG query..."):
                reply, suggestions, confidence = rag_engine.generate_response(
                    user_query=active_user_query,
                    session_id=st.session_state.active_session_id,
                    jwt_token=st.session_state.jwt_token
                )
            elapsed_time = round(time.time() - start_time, 2)

            with st.chat_message("assistant"):
                st.markdown(reply)
                render_confidence_badge(reply, confidence, meta_text=f"⚡ {elapsed_time}s · AstraDB RAG")

            st.session_state.active_suggestions = suggestions
            st.rerun()
