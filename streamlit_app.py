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

import os
import re
import warnings
import streamlit as st
import uuid
import time
import json
import sqlite3
import requests
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote_plus
from ddgs import DDGS
from langchain_core._api.deprecation import LangChainDeprecationWarning

warnings.filterwarnings("ignore", category=LangChainDeprecationWarning)

from auto_db import (
    login_user,
    send_signup_otp,
    verify_signup_otp_and_register,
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
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "auth_mode" not in st.session_state:
    st.session_state.auth_mode = "Login"  # Login | Sign Up | Reset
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
if "last_products" not in st.session_state:
    st.session_state.last_products = []


BAD_URL_WORDS = (
    "placeholder", "no-image", "noimage", "default", "missing", "blank",
    "spacer", "printer", "laserjet", "meme", "boredpanda", "reddit",
    "red-carpet", "carpet", "vma", "grammy", "celebrity", "actor", "actress",
    "wallpaper", "stock", "vecteezy", "shutterstock", "istock", "cat"
)


def _download_image(url: str, headers: dict):
    try:
        resp = requests.get(url, timeout=2.5, headers=headers)
        if resp.status_code == 200 and "image" in resp.headers.get("Content-Type", "") and len(resp.content) > 4000:
            return resp.content
    except Exception:
        return None
    return None


def get_requested_image_count(user_text: str, default: int = 5) -> int:
    low = (user_text or "").lower()
    m = re.search(r'(\d+)\s*(?:images?|photos?|pics?|pictures?)', low)
    if m:
        return min(max(int(m.group(1)), 1), 10)
    if any(w in low for w in ("more image", "more photo", "more pic", "aur image", "aur photo", "jyada photo", "jyada image")):
        return 8
    return default


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_product_media(product_name: str, max_images: int = 5) -> dict:
    """
    Uses Serper.dev (Google Images) when SERPER_API_KEY is set for accurate
    Flipkart-verified photos & links, downloading in parallel. Falls back to strict ddgs matching.
    """
    images = []
    flipkart_url = f"https://www.flipkart.com/search?q={quote_plus(product_name)}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
    }

    serper_key = os.getenv("SERPER_API_KEY", "").strip()
    if not serper_key:
        try:
            serper_key = str(st.secrets.get("SERPER_API_KEY", "")).strip()
        except Exception:
            serper_key = ""

    if serper_key:
        try:
            res = requests.post(
                "https://google.serper.dev/images",
                headers={"X-API-KEY": serper_key, "Content-Type": "application/json"},
                json={"q": f"{product_name} flipkart", "gl": "in", "num": max(10, max_images + 4)},
                timeout=5
            )
            data = res.json() if res.status_code == 200 else {}
            candidate_urls = []
            for item in data.get("images", []):
                img_url = item.get("imageUrl") or ""
                link = item.get("link") or ""
                title = (item.get("title") or "").lower()
                if "flipkart.com" in link and "flipkart.com/search" not in link:
                    flipkart_url = link
                if img_url.startswith("http") and not any(bad in f"{title} {img_url.lower()}" for bad in BAD_URL_WORDS):
                    candidate_urls.append(img_url)

            if candidate_urls:
                with ThreadPoolExecutor(max_workers=5) as ex:
                    for img_bytes in ex.map(lambda u: _download_image(u, headers), candidate_urls):
                        if img_bytes:
                            images.append(img_bytes)
                        if len(images) >= max_images:
                            break
            if images:
                return {"images": images, "flipkart_url": flipkart_url}
        except Exception:
            pass

    stop = {
        "the", "and", "for", "with", "edition", "pocket", "reader", "textbook",
        "class", "5g", "4g", "pro", "plus", "max", "galaxy", "redmi", "note", "ultra"
    }
    clean_name = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in product_name.lower())
    all_tokens = [t for t in clean_name.split() if len(t) >= 2 and t not in stop]
    brand = all_tokens[0] if all_tokens else ""
    model_tokens = all_tokens[1:] if len(all_tokens) > 1 else all_tokens

    try:
        with DDGS() as ddgs:
            img_results = list(ddgs.images(f"{product_name} flipkart", max_results=max(15, max_images + 6)))
            img_results.sort(
                key=lambda r: 0 if ("flixcart.com" in (r.get("image") or "").lower() or "flipkart.com" in (r.get("url") or "").lower()) else 1
            )

            candidate_urls = []
            for r in img_results:
                title = (r.get("title") or "").lower()
                img_url = r.get("image") or ""
                thumb_url = r.get("thumbnail") or ""
                page_url = (r.get("url") or "").lower()
                combined = f"{title} {img_url.lower()} {page_url}"

                if any(bad in combined for bad in BAD_URL_WORDS):
                    continue
                if brand and brand not in combined:
                    continue
                if model_tokens and not all(mt in combined for mt in model_tokens):
                    continue

                if thumb_url.startswith("http"):
                    candidate_urls.append(thumb_url)
                elif img_url.startswith("http"):
                    candidate_urls.append(img_url)

            if candidate_urls:
                with ThreadPoolExecutor(max_workers=5) as ex:
                    for img_bytes in ex.map(lambda u: _download_image(u, headers), candidate_urls):
                        if img_bytes:
                            images.append(img_bytes)
                        if len(images) >= max_images:
                            break
    except Exception:
        pass

    return {"images": images, "flipkart_url": flipkart_url}


def render_product_gallery(product_names: list[str], max_images: int = 5):
    if not product_names:
        return
    st.markdown("##### 📸 Verified Product Photos & Flipkart Links")
    for idx, pname in enumerate(product_names, start=1):
        media = fetch_product_media(pname, max_images=max_images)
        with st.container(border=True):
            h_col, l_col = st.columns([3, 1])
            h_col.markdown(f"**{idx}. {pname}**")
            l_col.link_button("View on Flipkart ↗", media["flipkart_url"], width="stretch")
            if media["images"]:
                imgs = media["images"]
                for i in range(0, len(imgs), 5):
                    chunk = imgs[i:i + 5]
                    cols = st.columns(len(chunk))
                    for c, img_bytes in zip(cols, chunk):
                        try:
                            c.image(img_bytes, width="stretch")
                        except Exception:
                            pass
            else:
                st.caption("Exact product photos couldn't be verified — you can view live images directly on Flipkart using the button above.")


# --- PERMANENT CLEAN SHOPMAX-STYLE LIGHT THEME ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    background-color: #F7F5FC !important;
    color: #171429 !important;
}

header[data-testid="stHeader"] {
    background-color: transparent !important;
    border-bottom: none !important;
}
#MainMenu, footer {
    visibility: hidden !important;
}
[data-testid="stExpandSidebarButton"], [data-testid="collapsedControl"] {
    visibility: visible !important;
    display: flex !important;
    background: #FFFFFF !important;
    border: 1.5px solid #E5E0F5 !important;
    border-radius: 10px !important;
    color: #6D28D9 !important;
    box-shadow: 0 4px 12px rgba(109, 40, 217, 0.14) !important;
}

.block-container {
    padding-top: 2.2rem !important;
    padding-bottom: 4.5rem !important;
    max-width: 1140px !important;
}

[data-testid="stSidebar"] {
    background-color: #FFFFFF !important;
    border-right: 1px solid #E7E2F7 !important;
}
[data-testid="stSidebar"] * {
    color: #171429;
}

.auth-brand-panel {
    background: linear-gradient(145deg, #EDE9FE 0%, #F5F3FF 55%, #DDD6FE 100%);
    border: 1px solid #E3DCFA;
    border-radius: 26px;
    padding: 36px 34px;
    box-shadow: 0 14px 36px rgba(109, 40, 217, 0.09);
}
.brand-logo {
    font-size: 1.5rem;
    font-weight: 800;
    color: #6D28D9;
    letter-spacing: -0.02em;
}
.brand-logo span {
    color: #171429;
}
.auth-hero-title {
    font-size: 2.4rem;
    font-weight: 800;
    line-height: 1.12;
    letter-spacing: -0.03em;
    color: #171429;
    margin: 18px 0 10px 0;
}
.auth-hero-title span {
    color: #6D28D9;
}
.auth-hero-sub {
    font-size: 0.96rem;
    color: #5B5572;
    line-height: 1.55;
    margin-bottom: 20px;
}
.auth-hero-img {
    width: 100%;
    height: 230px;
    object-fit: cover;
    border-radius: 18px;
    border: 1px solid rgba(255, 255, 255, 0.8);
    box-shadow: 0 10px 26px rgba(109, 40, 217, 0.14);
    margin-bottom: 18px;
}
.trust-strip {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    background: #FFFFFF;
    border: 1px solid #E7E2F7;
    border-radius: 14px;
    padding: 12px 10px;
    text-align: center;
    font-size: 0.74rem;
    font-weight: 700;
    color: #2D264B;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF !important;
    border: 1px solid #E7E2F7 !important;
    border-radius: 26px !important;
    padding: 30px 30px 24px 30px !important;
    box-shadow: 0 14px 36px rgba(109, 40, 217, 0.08) !important;
}

.stTextInput div[data-baseweb="input"] {
    background-color: #FAF9FF !important;
    border: 1.5px solid #E5E0F5 !important;
    border-radius: 12px !important;
}
.stTextInput div[data-baseweb="input"]:focus-within {
    border-color: #6D28D9 !important;
    background-color: #FFFFFF !important;
    box-shadow: 0 0 0 3px rgba(109, 40, 217, 0.14) !important;
}
.stTextInput input {
    background-color: transparent !important;
    color: #171429 !important;
    border: none !important;
    padding: 11px 14px !important;
    font-size: 0.94rem !important;
}
.stTextInput label {
    font-size: 0.85rem !important;
    font-weight: 600 !important;
    color: #2D264B !important;
}

.stButton > button, .stDownloadButton > button {
    background: #FFFFFF !important;
    color: #2D264B !important;
    border: 1.5px solid #E5E0F5 !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    font-size: 0.92rem !important;
    padding: 0.62rem 1rem !important;
    transition: all 0.18s ease !important;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color: #6D28D9 !important;
    color: #6D28D9 !important;
    background: #F5F3FF !important;
}
.stButton > button[kind="primary"] {
    background: #6D28D9 !important;
    color: #FFFFFF !important;
    border: none !important;
    font-weight: 700 !important;
    box-shadow: 0 6px 18px rgba(109, 40, 217, 0.28) !important;
}
.stButton > button[kind="primary"]:hover {
    background: #5B21B6 !important;
    color: #FFFFFF !important;
    transform: translateY(-1px) !important;
}

.store-hero {
    background: linear-gradient(135deg, #EDE9FE 0%, #F5F3FF 55%, #DDD6FE 100%);
    border: 1px solid #E3DCFA;
    border-radius: 22px;
    padding: 28px 34px;
    margin-bottom: 18px;
    box-shadow: 0 10px 28px rgba(109, 40, 217, 0.08);
}
.store-badge {
    display: inline-block;
    background: #FFFFFF;
    color: #6D28D9;
    border: 1px solid #E3DCFA;
    font-size: 0.76rem;
    font-weight: 700;
    padding: 4px 12px;
    border-radius: 999px;
    margin-bottom: 10px;
}
.store-title {
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: #171429;
    margin: 0;
}
.store-title span {
    color: #6D28D9;
}
.store-sub {
    color: #5B5572;
    font-size: 0.95rem;
    margin-top: 6px;
    margin-bottom: 0;
}

.stChatMessage {
    background: #FFFFFF !important;
    border: 1px solid #E7E2F7 !important;
    border-radius: 16px !important;
    padding: 16px 20px !important;
    margin-bottom: 12px !important;
    box-shadow: 0 4px 14px rgba(109, 40, 217, 0.04) !important;
}
.stChatMessage:has([data-testid="chatAvatarIcon-user"]) {
    background: #F3F0FF !important;
    border-color: #DDD6FE !important;
}

[data-testid="stBottom"] {
    background: linear-gradient(180deg, rgba(247,245,252,0) 0%, #F7F5FC 35%) !important;
    border-top: none !important;
    padding-bottom: 18px !important;
}
[data-testid="stBottom"] > div {
    background: transparent !important;
}
[data-testid="stChatInput"] {
    background: #FFFFFF !important;
    border: 1.5px solid #E5E0F5 !important;
    border-radius: 28px !important;
    padding: 6px 10px 6px 18px !important;
    box-shadow: 0 8px 28px rgba(109, 40, 217, 0.10) !important;
    transition: all 0.2s ease !important;
}
[data-testid="stChatInput"]:focus-within {
    border-color: #6D28D9 !important;
    box-shadow: 0 10px 32px rgba(109, 40, 217, 0.18) !important;
}
[data-testid="stChatInput"] > div,
.stChatInput [data-baseweb="textarea"],
.stChatInput [data-baseweb="base-input"] {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}
.stChatInput textarea {
    background: transparent !important;
    color: #171429 !important;
    border: none !important;
    box-shadow: none !important;
    font-size: 0.96rem !important;
    padding: 10px 4px !important;
}
[data-testid="stChatInputSubmitButton"] {
    background: #6D28D9 !important;
    color: #FFFFFF !important;
    border-radius: 50% !important;
    width: 38px !important;
    height: 38px !important;
    margin-right: 4px !important;
    border: none !important;
    transition: transform 0.15s ease, background 0.15s ease !important;
}
[data-testid="stChatInputSubmitButton"]:hover {
    background: #5B21B6 !important;
    transform: scale(1.05) !important;
}

[data-testid="stMetric"] {
    background: #FFFFFF !important;
    border: 1px solid #E7E2F7 !important;
    border-radius: 16px !important;
    padding: 18px 20px !important;
}

.conf-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    margin-top: 10px;
}
.conf-high { background: rgba(16, 185, 129, 0.12); color: #059669; border: 1px solid rgba(16, 185, 129, 0.35); }
.conf-gen  { background: rgba(245, 158, 11, 0.14); color: #B45309; border: 1px solid rgba(245, 158, 11, 0.35); }
.conf-low  { background: rgba(245, 158, 11, 0.12); color: #D97706; border: 1px solid rgba(245, 158, 11, 0.35); }
.conf-out  { background: rgba(239, 68, 68, 0.12);  color: #DC2626; border: 1px solid rgba(239, 68, 68, 0.35); }
.meta-tag  { color: #645F7A; font-size: 0.74rem; margin-left: 8px; }

.profile-card {
    background: #F3F0FF;
    border: 1px solid #E7E2F7;
    border-radius: 14px;
    padding: 12px 14px;
    margin-bottom: 10px;
}
.profile-name { font-weight: 700; font-size: 0.92rem; color: #171429; }
.profile-user { font-size: 0.76rem; color: #645F7A; }
hr { border-color: #E7E2F7 !important; }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_engine():
    import importlib
    rag_mod = importlib.import_module("flipkart.retrieval_generation")
    return rag_mod.ECommerceRAGEngine(), rag_mod.extract_recommended_products


rag_engine, extract_recommended_products = load_engine()


@st.cache_data(ttl=3600, show_spinner=False)
def cached_extract_products(assistant_text: str) -> list[str]:
    if not assistant_text or "rate limit" in assistant_text.lower():
        return []
    return extract_recommended_products(rag_engine.fast_llm, assistant_text)


def logout():
    st.session_state.authenticated = False
    st.session_state.jwt_token = None
    st.session_state.username = None
    st.session_state.full_name = None
    st.session_state.auth_mode = "Login"
    st.session_state.active_suggestions = []
    st.session_state.pending_prompt = None
    st.session_state.last_products = []
    st.session_state.active_session_id = str(uuid.uuid4())[:8]
    st.rerun()


def render_confidence_badge(content: str, conf_value, meta_text: str = ""):
    if conf_value is None:
        return
    conf_str = str(conf_value)
    try:
        conf_num = float(conf_value)
        label = f"{conf_num:.1f}%"
    except (ValueError, TypeError):
        conf_num = None
        label = conf_str

    if "Out of Domain" in content:
        css_class, icon, status = "conf-out", "🔴", "Out of Domain"
    elif "Rate-Limited" in conf_str or "rate limit" in content.lower():
        css_class, icon, status = "conf-low", "⏳", "Rate-Limited"
    elif "Off-Topic" in conf_str or "Low Confidence" in content or (conf_num is not None and conf_num < 81.0):
        css_class, icon, status = "conf-low", "🟠", "Low Confidence"
    elif "General Picks" in conf_str or "General top picks" in content:
        css_class, icon, status = "conf-gen", "🟡", "General Picks"
    else:
        css_class, icon, status = "conf-high", "🟢", "High Confidence"

    extra = f'<span class="meta-tag">{meta_text}</span>' if meta_text else ""
    st.markdown(
        f'<div class="conf-badge {css_class}">{icon} {label} · {status}</div>{extra}',
        unsafe_allow_html=True
    )


# --- AUTHENTICATION PORTAL ---
if not st.session_state.authenticated:
    st.markdown('<div style="height: 18px;"></div>', unsafe_allow_html=True)

    left_col, right_col = st.columns([1.15, 1], gap="large")

    with left_col:
        st.markdown("""
<div class="auth-brand-panel">
    <div class="brand-logo">AG<span>Chatbot</span></div>
    <h1 class="auth-hero-title">Welcome <span>Back!</span></h1>
    <p class="auth-hero-sub">
        Sign in to continue your smart shopping journey. Compare products, read quick reviews, and jump straight to Flipkart deals.
    </p>
    <img class="auth-hero-img"
         src="https://images.unsplash.com/photo-1607082348824-0a96f2a4b9da?auto=format&fit=crop&w=900&q=80"
         alt="Shopping Showcase" />
    <div class="trust-strip">
        <div>Smart Picks</div>
        <div>Fast Compare</div>
        <div>Flipkart Links</div>
        <div>Saved Chats</div>
    </div>
</div>
""", unsafe_allow_html=True)

    with right_col:
        with st.container(border=True):
            m1, m2 = st.columns(2)
            with m1:
                if st.button(
                    "Login",
                    type="primary" if st.session_state.auth_mode == "Login" else "secondary",
                    width="stretch"
                ):
                    st.session_state.auth_mode = "Login"
                    st.rerun()
            with m2:
                if st.button(
                    "Sign Up",
                    type="primary" if st.session_state.auth_mode == "Sign Up" else "secondary",
                    width="stretch"
                ):
                    st.session_state.auth_mode = "Sign Up"
                    st.rerun()

            st.markdown('<div style="height: 10px;"></div>', unsafe_allow_html=True)

            if st.session_state.auth_mode == "Login":
                st.markdown("### Login to Your Account")
                st.caption("Enter your username and password to continue.")
                username_in = st.text_input("Username", key="login_user", placeholder="Enter your username")
                password_in = st.text_input("Password", type="password", key="login_pass", placeholder="Enter your password")

                if st.button("Sign In →", type="primary", width="stretch"):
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

                st.markdown('<div style="height: 6px;"></div>', unsafe_allow_html=True)
                if st.button("Forgot Password?", width="stretch"):
                    st.session_state.auth_mode = "Reset"
                    st.rerun()

            elif st.session_state.auth_mode == "Sign Up":
                st.markdown("### Create Your Account")
                st.caption("Verify your email with a 6-digit OTP to join AGChatbot.")
                new_fname = st.text_input("Full Name", key="reg_fname", placeholder="Enter your full name")
                new_user = st.text_input("Username", key="reg_user", placeholder="Choose a username")
                new_email = st.text_input("Email Address", key="reg_email", placeholder="you@gmail.com")
                new_pass = st.text_input("Password", type="password", key="reg_pass", placeholder="Create a password")

                if st.button("Send Verification OTP", width="stretch"):
                    if new_user.strip() and new_email.strip():
                        ok, msg = send_signup_otp(new_user, new_email)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)
                    else:
                        st.warning("Please enter Username and Email first.")

                signup_otp = st.text_input("Enter 6-Digit OTP", key="reg_otp", placeholder="123456")

                if st.button("Verify & Create Account →", type="primary", width="stretch"):
                    if all(x.strip() for x in (new_fname, new_user, new_email, new_pass, signup_otp)):
                        ok, msg = verify_signup_otp_and_register(new_user, new_fname, new_email, new_pass, signup_otp)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)
                    else:
                        st.warning("Please fill in all fields including the OTP.")

            else:
                st.markdown("### Forgot Password?")
                st.caption("Verify your registered email with a 6-digit OTP.")
                reset_email = st.text_input("Registered Email", key="rst_email", placeholder="you@example.com")
                if st.button("Send OTP", width="stretch"):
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

                if st.button("Update Password", type="primary", width="stretch"):
                    if reset_email.strip() and input_otp.strip() and new_password.strip():
                        success, msg = verify_otp_and_reset_password(reset_email, input_otp, new_password)
                        if success:
                            st.success(msg)
                        else:
                            st.error(msg)
                    else:
                        st.warning("Please fill OTP and new password.")

                if st.button("← Back to Login", width="stretch"):
                    st.session_state.auth_mode = "Login"
                    st.rerun()

# --- MAIN STOREFRONT + CHAT DASHBOARD ---
else:
    with st.sidebar:
        st.markdown('<div class="brand-logo" style="margin-bottom: 14px;">AG<span>Chatbot</span></div>', unsafe_allow_html=True)

        is_admin = st.session_state.username in ["admin", "ravindrabhati", "ravindrabhati1007"]
        if is_admin:
            view_mode = st.radio("Workspace", ["Shopping Assistant", "System Telemetry (Admin)"])
        else:
            view_mode = "Shopping Assistant"

        if view_mode == "Shopping Assistant":
            if st.button("+ New Chat", width="stretch", type="primary"):
                st.session_state.active_session_id = f"session_{str(uuid.uuid4())[:6]}"
                st.session_state.active_suggestions = []
                st.session_state.last_products = []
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
                    if st.button(f"{prefix}{short_title}", key=s_id, width="stretch"):
                        st.session_state.active_session_id = s_id
                        st.session_state.active_suggestions = []
                        st.session_state.last_products = []
                        sess_hist = load_user_chat_history(st.session_state.username, s_id)
                        last_asst = next((m["content"] for m in reversed(sess_hist) if m["role"] == "assistant"), "")
                        if last_asst and "Out of Domain" not in last_asst and "rate limit" not in last_asst.lower():
                            st.session_state.last_products = cached_extract_products(last_asst)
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
                    width="stretch"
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
                    width="stretch"
                )

        if st.button("Log Out", width="stretch"):
            logout()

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
            if q1.button("Smartphones\nUnder ₹20,000", width="stretch"):
                st.session_state.pending_prompt = "Show top rated 5G smartphones under ₹20,000 with good battery life"
                st.rerun()
            if q2.button("Laptops\nFor Students", width="stretch"):
                st.session_state.pending_prompt = "Recommend lightweight laptops for students with 16GB RAM"
                st.rerun()
            if q3.button("Earbuds\nWith ANC", width="stretch"):
                st.session_state.pending_prompt = "Show best wireless earbuds with Noise Cancellation under ₹3,000"
                st.rerun()
            if q4.button("Stationery\n& Notebooks", width="stretch"):
                st.session_state.pending_prompt = "Show top rated notebooks and pens for university note-taking"
                st.rerun()

            st.markdown("---")

        for msg in history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant":
                    render_confidence_badge(msg["content"], msg.get("confidence"))

        input_text = st.chat_input("Search products... (e.g., best earbuds under ₹2,000)")

        active_user_query = None
        if st.session_state.pending_prompt:
            active_user_query = st.session_state.pending_prompt
            st.session_state.pending_prompt = None
        elif input_text:
            active_user_query = input_text

        if active_user_query:
            st.session_state.last_products = []
            with st.chat_message("user"):
                st.markdown(active_user_query)

            start_time = time.time()
            with st.spinner("Searching products & fetching photos..."):
                try:
                    reply, suggestions, confidence, product_names = rag_engine.generate_response(
                        user_query=active_user_query,
                        session_id=st.session_state.active_session_id,
                        jwt_token=st.session_state.jwt_token
                    )
                    elapsed_time = round(time.time() - start_time, 2)
                    is_rate_limited = "rate limit" in reply.lower() or confidence == "Rate-Limited"
                    st.session_state.active_suggestions = suggestions
                    st.session_state.last_products = [] if is_rate_limited else product_names

                    with st.chat_message("assistant"):
                        st.markdown(reply)
                        render_confidence_badge(reply, confidence, meta_text=f"{elapsed_time}s")

                    img_limit = get_requested_image_count(active_user_query, default=5)
                    if st.session_state.last_products:
                        render_product_gallery(st.session_state.last_products, max_images=img_limit)
                except Exception as e:
                    st.error(f"Error generating response: {type(e).__name__}: {e}")
        else:
            if not st.session_state.last_products and history:
                last_asst_msg = next((m["content"] for m in reversed(history) if m["role"] == "assistant"), "")
                if last_asst_msg and "Low Confidence" not in last_asst_msg and "Out of Domain" not in last_asst_msg and "rate limit" not in last_asst_msg.lower():
                    st.session_state.last_products = cached_extract_products(last_asst_msg)

            last_user_msg = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
            img_limit = get_requested_image_count(last_user_msg, default=5)
            if st.session_state.last_products:
                render_product_gallery(st.session_state.last_products, max_images=img_limit)

        if st.session_state.active_suggestions:
            st.markdown("##### Suggested Next Questions")
            cols = st.columns(len(st.session_state.active_suggestions))
            for idx, sug in enumerate(st.session_state.active_suggestions):
                clean_sug_text = sug.replace("💡 ", "").strip()
                if cols[idx].button(sug, key=f"sug_{len(history)}_{idx}", width="stretch"):
                    st.session_state.pending_prompt = clean_sug_text
                    st.session_state.active_suggestions = []
                    st.rerun()
