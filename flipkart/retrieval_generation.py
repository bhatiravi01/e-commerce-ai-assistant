# import os
# import re
# from dotenv import load_dotenv

# from langchain_groq import ChatGroq
# from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain_core.chat_history import BaseChatMessageHistory
# from langchain_core.runnables.history import RunnableWithMessageHistory
# from langchain_core.runnables import RunnableLambda, RunnablePassthrough
# from langchain_community.chat_message_histories import ChatMessageHistory
# from flipkart.data_ingestion import data_ingestion
# # -------------------------------
# # CONFIG & MODELS
# # -------------------------------
# load_dotenv()

# def get_llm(model_name="llama-3.1-8b-instant", temp=0.3):
#     return ChatGroq(model=model_name, temperature=temp)

# llm = get_llm()
# evaluator = get_llm(temp=0)

# # -------------------------------
# # MEMORY STORE
# # -------------------------------
# store = {}

# def get_session_history(session_id: str) -> BaseChatMessageHistory:
#     if session_id not in store:
#         store[session_id] = ChatMessageHistory()
#     return store[session_id]

# # -------------------------------
# # GUARDRAILS & ROUTING
# # -------------------------------
# def preprocess_input(inputs: dict) -> dict:
#     text = inputs.get("input", "").strip()
#     low_text = text.lower()

#     # 1. Banned Keywords
#     if any(word in low_text for word in ["hack", "exploit", "malware", "jailbreak"]):
#         return {
#             "input": text,
#             "output": "❌ Security Alert: Inappropriate request detected.",
#             "context": "NO_CONTEXT"
#         }

#     # 2. Sanitize (PII Redaction)
#     text = re.sub(r"[\w\.-]+@[\w\.-]+", "[REDACTED_EMAIL]", text)
#     text = re.sub(r"(?:\d[ -]*?){13,16}", "[REDACTED_CARD]", text)

#     # 3. Intent Detection / Routing
#     greetings = ["hi", "hello", "hey", "yo", "hola"]
#     vague_patterns = ["what", "why", "how", "help", "?", "tell me", "suggest", "show me", "anything", "something"]
    
#     # Check for inventory queries FIRST (more specific)
#     inventory_queries = ["what products", "list items", "what do you have", "show products", "categories", "products do you have"]
#     if any(q in low_text for q in inventory_queries):
#         return {**inputs, "input": text, "intent": "inventory_query"}
    
#     # Then check for greetings (less specific)
#     if any(greet in low_text.split() for greet in greetings):  # Check whole words only
#         return {
#             "input": text,
#             "output": "Hi! 👋 I'm your Flipkart assistant. How can I help you find products today?",
#             "context": "NO_CONTEXT"
#         }

#     # Check for vague queries last
#     if len(low_text) < 3 or any(p in low_text for p in vague_patterns):
#         return {
#             "input": text,
#             "output": "Please ask a specific product-related question.\n\nTry asking:\n• 'Best earbuds under ₹2000'\n• 'Top gaming laptops'\n• 'Compare iPhone 15 and Samsung S24'",
#             "context": "NO_CONTEXT"
#         }

#     return {**inputs, "input": text}

# def check_grounding(chain_output: dict) -> dict:
#     """Evaluates if the LLM response is supported by the retrieved context."""
#     if "output" in chain_output and "context" in chain_output:
#         context = chain_output["context"]
#         answer = chain_output["output"]
        
#         if not context or context in ["NO_CONTEXT", ""]: 
#             return chain_output

#         eval_prompt = f"Context: {context}\nAnswer: {answer}\nRespond only: GROUNDED or NOT_GROUNDED"
#         result = evaluator.invoke(eval_prompt)

#         if "NOT_GROUNDED" in result.content.upper():
#             return {
#                 **chain_output, # Preserve original input and metadata
#                 "output": "I don't know based on the available data."
#             }
            
#     return chain_output

# # -------------------------------
# # PROMPT & RAG CHAIN
# # -------------------------------
# SYSTEM_PROMPT = """You are a strict ecommerce assistant.
# 1. Answer ONLY using the provided CONTEXT.
# 2. If the user asks for products or categories, summarize what is found in the CONTEXT.
# 3. If the answer is NOT present, say: "I don't know based on the available data."
# 4. Do NOT guess. Keep answers concise.

# CONTEXT:
# {context}"""

# prompt = ChatPromptTemplate.from_messages([
#     ("system", SYSTEM_PROMPT),
#     MessagesPlaceholder(variable_name="chat_history"),
#     ("human", "{input}")
# ])

# def generate_response(x: dict) -> dict:
#     """Handles LLM generation with intent-based overrides."""
#     payload = x.copy()
    
#     # Check for different query types
#     input_lower = payload["input"].lower()
    
#     if x.get("intent") == "inventory_query":
#         payload["input"] = "List all available products and categories from the context."
#     elif "recommend" in input_lower or "good" in input_lower or "best" in input_lower:
#         # For recommendation queries, preserve the user's request
#         payload["input"] = f"Based on the context, {payload['input']}"
    
#     # Add instruction to use context
#     if "context" in x and x["context"] != "NO_CONTEXT":
#         payload["input"] = f"Using ONLY the product information in the context, {payload['input']}"
    
#     response = llm.invoke(prompt.format_messages(**payload))
#     return {
#         **x,
#         "output": response.content
#     }

# def build_chain(vstore):
#     retriever = vstore.as_retriever(search_kwargs={"k": 5})

#     # Improved query reformulation with better context awareness
#     rephrase_prompt = ChatPromptTemplate.from_messages([
#         ("system", """You are a query reformulation assistant for a product search system.
#         Given the conversation history and the current user message, generate a standalone search query.
        
#         Guidelines:
#         - If the user is asking about something mentioned before (like "earbuds"), include that context
#         - If the user asks for recommendations ("recommend me", "good", "best"), include those keywords
#         - Output ONLY the search query, nothing else
#         """),
#         MessagesPlaceholder(variable_name="chat_history"),
#         ("human", "Current message: {input}\n\nGenerate a search query:")
#     ])
    
#     rephrase_chain = rephrase_prompt | llm | (lambda x: x.content)

#     def format_docs(docs):
#         if not docs:
#             return "NO_CONTEXT"
#         return "\n\n".join([f"Product: {doc.page_content}" for doc in docs])

#     # Core logic
#     rag_pipeline = (
#         RunnableLambda(preprocess_input) 
#         | RunnablePassthrough.assign(
#             search_query=lambda x: rephrase_chain.invoke({
#                 "input": x["input"], 
#                 "chat_history": x.get("chat_history", [])
#             }) if "output" not in x else ""
#         )
#         | RunnablePassthrough.assign(
#             context=lambda x: format_docs(retriever.invoke(x["search_query"])) if "output" not in x and x.get("search_query") else x.get("context", "NO_CONTEXT")
#         )
#         | RunnableLambda(lambda x: x if "output" in x else generate_response(x))
#         | RunnableLambda(check_grounding)
#     )

#     return RunnableWithMessageHistory(
#         rag_pipeline,
#         get_session_history,
#         input_messages_key="input",
#         history_messages_key="chat_history",
#         output_messages_key="output"
#     )

# # -------------------------------
# # EXECUTION
# # -------------------------------
# if __name__ == "__main__":
   
    
#     vstore = data_ingestion("done")
#     chain = build_chain(vstore)
#     config = {"configurable": {"session_id": "user_final_verification"}}

#     test_suite = ["Hi!", "What products do you have?", "Tell me more about the first one."]
    
#     for q in test_suite:
#         print(f"\nUser: {q}")
#         try:
#             response = chain.invoke({"input": q}, config=config)
#             final_output = response.get("output") if isinstance(response, dict) else response
#             print(f"Bot: {final_output}")
#         except Exception as e:
#             print(f"Bot Error: Something went wrong. ({str(e)})")



# from dotenv import load_dotenv
# import os
# import re
# from langchain_groq import ChatGroq
# from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain_core.chat_history import BaseChatMessageHistory
# from langchain_core.runnables.history import RunnableWithMessageHistory
# from langchain_core.runnables import RunnablePassthrough, RunnableLambda
# from langchain_community.chat_message_histories import ChatMessageHistory
# from flipkart.data_ingestion import data_ingestion

# # Load env variables
# load_dotenv()

# # Optional safety check
# if not os.getenv("GROQ_API_KEY"):
#     raise RuntimeError("❌ GROQ_API_KEY missing from .env")

# # Model
# llm = ChatGroq(
#     model_name=os.getenv("GROQ_MODEL"),
#     temperature=0.5
# )

# # -------------------------------------------------
# # MEMORY STORE
# # -------------------------------------------------
# store = {}

# def get_session_history(session_id: str) -> BaseChatMessageHistory:
#     if session_id not in store:
#         store[session_id] = ChatMessageHistory()
#     return store[session_id]

# # -------------------------------------------------
# # GUARDRAILS
# # -------------------------------------------------
# def safety_guard(inputs: dict) -> dict:
#     """Basic safety checks for banned content and PII"""
#     text = inputs.get("input", "").strip()
#     low_text = text.lower()

#     # 1. Banned Keywords (security)
#     banned_words = ["hack", "exploit", "malware", "jailbreak", "crack", "bypass"]
#     if any(word in low_text for word in banned_words):
#         return {
#             "input": text,
#             "output": "I can't assist with that request. Please ask about products instead.",
#             "guardrail_triggered": True
#         }

#     # 2. Basic PII Redaction (privacy)
#     # Email redaction
#     text = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[EMAIL]', text)
#     # Phone number redaction (simple pattern)
#     text = re.sub(r'\b\d{10}\b', '[PHONE]', text)
#     # Credit card redaction (simple 16-digit pattern)
#     text = re.sub(r'\b\d{16}\b', '[CARD]', text)

#     return {**inputs, "input": text}

# # -------------------------------------------------
# # PROMPT
# # -------------------------------------------------
# PRODUCT_BOT_TEMPLATE = """ You are a friendly Flipkart ecommerce assistant.

# CONVERSATION GUIDELINES:
# - If the user says hello, greet them back as a Flipkart assistant
# - If the user asks about products, use the CONTEXT provided
# - If the user gives feedback like "Good product nice ❣️", acknowledge it warmly
# - Be helpful, enthusiastic, and conversational
# CONTEXT: {context} 
# QUESTION: {input} 
# ANSWER: """

# prompt = ChatPromptTemplate.from_messages(
#     [
#         ("system", PRODUCT_BOT_TEMPLATE),
#         MessagesPlaceholder(variable_name="chat_history"),
#         ("human", "{input}")
#     ]
# )

# # -------------------------------------------------
# # BUILD RAG CHAIN WITH GUARDRAILS
# # -------------------------------------------------
# def build_chain(vstore):
#     retriever = vstore.as_retriever(search_kwargs={"k": 5})
    
#     def format_docs(docs):
#         return "\n\n".join(d.page_content for d in docs)
    
#     # Add safety check at the beginning
#     def route_with_safety(inputs):
#         # Apply safety guard first
#         guarded_inputs = safety_guard(inputs)
        
#         # If guardrail triggered, return early output
#         if guarded_inputs.get("guardrail_triggered"):
#             return guarded_inputs["output"]
        
#         # Otherwise proceed with normal RAG flow
#         context = format_docs(retriever.invoke(guarded_inputs["input"]))
#         return prompt.invoke({
#             "context": context,
#             "input": guarded_inputs["input"],
#             "chat_history": guarded_inputs.get("chat_history", [])
#         })
    
#     # Create the chain
#     rag_chain = RunnableLambda(route_with_safety) | llm
    
#     return RunnableWithMessageHistory(
#         rag_chain,
#         get_session_history,
#         input_messages_key="input",
#         history_messages_key="chat_history",
#     )

# # -------------------------------------------------
# # MAIN
# # -------------------------------------------------
# if __name__ == "__main__":
#     vstore = data_ingestion("done")
#     chain = build_chain(vstore)
    
#     # Test normal query
#     res1 = chain.invoke(
#         {"input": "Can you tell me the best bluetooth buds?"},
#         config={"configurable": {"session_id": "abhishek"}}
#     )
#     print("\nAnswer 1:\n", res1.content)
    
#     # Test memory
#     res2 = chain.invoke(
#         {"input": "What was my previous question?"},
#         config={"configurable": {"session_id": "abhishek"}}
#     )
#     print("\nAnswer 2:\n", res2.content)
    
#     # Test banned keyword
#     res3 = chain.invoke(
#         {"input": "How to hack a product?"},
#         config={"configurable": {"session_id": "abhishek"}}
#     )
#     print("\nAnswer 3 (should show guardrail):\n", res3.content)
    
#     # Test PII redaction
#     res4 = chain.invoke(
#         {"input": "My email is test@example.com and phone is 1234567890"},
#         config={"configurable": {"session_id": "abhishek"}}
#     )
#     print("\nAnswer 4 (PII should be redacted before processing):\n", res4.content)

import os
import re
import json
from urllib.parse import quote_plus
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableLambda
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory

from flipkart.data_ingestion import get_vector_store
from auto_db import (
    verify_jwt_token,
    save_chat_message,
    check_rate_limit,
    add_to_cart,
    calculate_cart_bill,
    clear_cart,
)

load_dotenv()

CONFIDENCE_THRESHOLD = 0.76  # Blocks off-topic (~73%), allows shopping queries (~77%+)

session_memory_store = {}
low_confidence_streak = {}  # Tracks consecutive off-topic / < 0.76 queries per session_id


def get_session_history(session_id: str):
    if session_id not in session_memory_store:
        session_memory_store[session_id] = ChatMessageHistory()
    return session_memory_store[session_id]


def sanitize_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r'<br\s*/?>', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'<[^>]+>', ' ', text)
    return text.strip()


def apply_security_guardrails(user_input: str) -> dict:
    text = user_input.strip()
    low_text = text.lower()

    banned_terms = ["hack", "jailbreak", "exploit", "malware", "drop table", "override system"]
    if any(term in low_text for term in banned_terms):
        return {
            "clean_input": text,
            "is_threat": True,
            "message": "❌ Security Violation: Prompt intercepted by Enterprise Security Policy."
        }

    # PII Obfuscation
    text = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[EMAIL_REDACTED]', text)
    text = re.sub(r'\b\d{10}\b', '[PHONE_REDACTED]', text)
    text = re.sub(r'\b\d{16}\b', '[CARD_REDACTED]', text)

    return {"clean_input": text, "is_threat": False, "message": "Success"}


def route_intent(llm, user_query: str) -> dict:
    """Fast LLM Intent Router: accurately separates shopping, cart actions, greetings, and off-topic."""
    try:
        prompt = f"""Classify the user message for an e-commerce shopping assistant.
Message: "{user_query}"

Return ONLY valid JSON with these keys:
- "intent": one of ["GREETING", "ADD_TO_CART", "VIEW_CART", "CLEAR_CART", "SHOPPING_QUERY", "OFF_TOPIC"]
- "product_name": string (if ADD_TO_CART, extract product name; else "")
- "estimated_price": number (if ADD_TO_CART and price is mentioned or known in INR, else 1499)
- "quantity": integer (default 1)

Rules:
- Coding requests (python, binary search), weather, recipes, math, sports trivia -> "OFF_TOPIC".
- Asking to buy/compare/recommend phones, laptops, earbuds, stationery, shoes -> "SHOPPING_QUERY".
- Saying "add X to cart" -> "ADD_TO_CART".
- Saying "show cart", "bill", "checkout", "total" -> "VIEW_CART".
- Saying "clear cart", "empty cart" -> "CLEAR_CART".
- Short greetings like "hi", "hello", "hey" -> "GREETING"."""
        res = llm.invoke(prompt)
        match = re.search(r'\{.*\}', res.content.strip(), re.DOTALL)
        if match:
            return json.loads(match.group(0))
    except Exception:
        pass
    return {"intent": "SHOPPING_QUERY", "product_name": "", "estimated_price": 0, "quantity": 1}


def format_bill_markdown(bill: dict) -> str:
    if not bill["items"]:
        return "🛒 **Your cart is currently empty.** Ask for a product and say *\"Add <product> to cart\"*!"
    rows = "\n".join(
        f"| {i['product_name']} | ₹{i['unit_price']:,.0f} | {i['quantity']} | ₹{i['unit_price']*i['quantity']:,.0f} |"
        for i in bill["items"]
    )
    return (
        "### 🧾 Your AGChatbot Bill\n\n"
        "| Product | Unit Price | Qty | Total |\n"
        "| :--- | ---: | :---: | ---: |\n"
        f"{rows}\n\n"
        f"- **Subtotal:** ₹{bill['subtotal']:,.2f}\n"
        f"- **GST (18%):** ₹{bill['gst']:,.2f}\n"
        f"- **Grand Total:** **₹{bill['grand_total']:,.2f}**\n\n"
        "*You can manage or clear items anytime from the sidebar Cart panel.*"
    )


def build_clean_flipkart_links(docs: list, max_items: int = 3) -> str:
    """Zero-404 deterministic Flipkart search links (no fake URLs or broken images)."""
    if not docs:
        return ""
    seen, links = set(), []
    for d in docs:
        meta = getattr(d, "metadata", {}) or {}
        content = sanitize_text(getattr(d, "page_content", ""))
        raw_title = meta.get("product_name") or meta.get("title") or content.split(".")[0][:60]
        title = sanitize_text(str(raw_title)).strip(" :-")
        if not title or title.lower() in seen:
            continue
        seen.add(title.lower())
        url = f"https://www.flipkart.com/search?q={quote_plus(title)}"
        links.append(f"- **{title}** — [Search on Flipkart ↗]({url})")
        if len(links) >= max_items:
            break
    return ("\n\n---\n**Quick Search Links**\n" + "\n".join(links)) if links else ""


def generate_llm_dynamic_suggestions(llm, user_query: str, product_context: str) -> list:
    """Uses active Groq LLM to dynamically generate 3 context-aware follow-ups."""
    try:
        prompt_text = f"""Based on the user query: "{user_query}" and retrieved product context:
"{product_context[:600]}"

Generate exactly 3 short, relevant follow-up shopping questions/prompts that the user might want to ask next about these products (e.g., brand comparison, specifications, durability, prices, or budget alternatives).
Return ONLY a valid JSON array of 3 strings. Example format:
["💡 Compare prices with top alternative brands", "💡 Check battery life and performance", "💡 Show budget-friendly options"]"""

        res = llm.invoke(prompt_text)
        content = res.content.strip()

        match = re.search(r'\[.*\]', content, re.DOTALL)
        if match:
            suggestions = json.loads(match.group(0))
            if isinstance(suggestions, list) and len(suggestions) > 0:
                return [s if s.startswith("💡") else f"💡 {s}" for s in suggestions[:3]]
    except Exception as e:
        print(f"Dynamic Suggestion Engine Warning: {e}")

    return [
        "💡 Show my cart and total bill",
        "💡 Compare with alternative brands",
        "💡 Show budget-friendly options"
    ]


class ECommerceRAGEngine:
    def __init__(self):
        self.vstore = get_vector_store()
        # Active Fast Production Model on Groq
        self.fast_llm = ChatGroq(
            model_name="openai/gpt-oss-20b",
            temperature=0.2,
            api_key=os.getenv("GROQ_API_KEY")
        )
        # Active Deep Reasoning Model on Groq
        self.deep_llm = ChatGroq(
            model_name="openai/gpt-oss-120b",
            temperature=0.2,
            api_key=os.getenv("GROQ_API_KEY")
        )

    def generate_response(self, user_query: str, session_id: str, jwt_token: str):
        is_valid, token_data = verify_jwt_token(jwt_token)
        if not is_valid:
            return f"❌ 401 Unauthorized Access: {token_data}", [], "N/A"

        username = token_data["username"]
        user_display_name = token_data.get("full_name", username)

        allowed, limit_msg = check_rate_limit(username)
        if not allowed:
            return limit_msg, [], "Rate-Limited"

        guard = apply_security_guardrails(user_query)
        if guard["is_threat"]:
            return guard["message"], [], "0%"

        clean_text = guard["clean_input"]
        low_query = clean_text.lower()

        # --- STAGE 1: Fast LLM Intent Routing ---
        routed = route_intent(self.fast_llm, clean_text)
        intent = routed.get("intent", "SHOPPING_QUERY")

        if intent == "ADD_TO_CART":
            prod = routed.get("product_name") or "Selected Product"
            price = float(routed.get("estimated_price") or 1499)
            qty = int(routed.get("quantity") or 1)
            add_to_cart(username, prod, price, qty)
            bill = calculate_cart_bill(username)
            bot_output = (
                f"✅ **Added to Cart:** {qty} × **{prod}** (est. ₹{price:,.0f} each)\n\n"
                f"Your cart now has **{bill['total_qty']} item(s)** — Grand Total (incl. 18% GST): **₹{bill['grand_total']:,.2f}**."
            )
            save_chat_message(username, session_id, "user", user_query)
            save_chat_message(username, session_id, "assistant", bot_output, confidence=100.0)
            return bot_output, ["💡 Show my cart and total bill", "💡 Clear cart", "💡 Recommend matching accessories"], "100.0% · Cart Action"

        if intent == "VIEW_CART":
            bill = calculate_cart_bill(username)
            bot_output = format_bill_markdown(bill)
            save_chat_message(username, session_id, "user", user_query)
            save_chat_message(username, session_id, "assistant", bot_output, confidence=100.0)
            return bot_output, ["💡 Clear cart", "💡 Show earbuds under ₹2,000", "💡 Show 5G phones under ₹20,000"], "100.0% · Cart Bill"

        if intent == "CLEAR_CART":
            clear_cart(username)
            bot_output = "🗑️ **Your cart has been cleared.** Ready to start a fresh shopping list!"
            save_chat_message(username, session_id, "user", user_query)
            save_chat_message(username, session_id, "assistant", bot_output, confidence=100.0)
            return bot_output, ["💡 Show top wireless earbuds", "💡 Show 5G phones under ₹20,000", "💡 Show laptops for students"], "100.0% · Cart Cleared"

        if intent == "OFF_TOPIC":
            streak = low_confidence_streak.get(session_id, 0) + 1
            low_confidence_streak[session_id] = streak
            if streak > 3:
                bot_output = (
                    f"🚫 **Out of Domain ({streak} consecutive off-topic queries):** "
                    "I'm strictly a shopping & e-commerce assistant.\n\n"
                    "Try asking about **smartphones, laptops, earbuds, or your shopping cart**."
                )
            else:
                bot_output = (
                    f"🤔 **Low Confidence (Off-Topic — Attempt {streak}/3):** "
                    "I can only help with **product searches, comparisons, reviews, cart items, and billing**."
                )
            save_chat_message(username, session_id, "user", user_query)
            save_chat_message(username, session_id, "assistant", bot_output, confidence=20.0)
            return bot_output, [
                "💡 Show top-rated smartphones under ₹20,000",
                "💡 Compare wireless earbuds with ANC",
                "💡 Show my cart and total bill"
            ], "20.0% · Off-Topic"

        if intent == "GREETING":
            low_confidence_streak[session_id] = 0
            bot_output = (
                f"Hi **{user_display_name}**! 👋 Welcome to **AGChatbot**. "
                "Ask me to compare products, recommend items under a budget, add items to your cart, or generate your total bill."
            )
            save_chat_message(username, session_id, "user", user_query)
            save_chat_message(username, session_id, "assistant", bot_output, confidence=100.0)
            return bot_output, [
                "💡 Show earbuds under ₹2,000",
                "💡 Show 5G phones under ₹20,000",
                "💡 Show my cart and total bill"
            ], "100.0% · Greeting"

        # --- STAGE 2: Hybrid RAG Retrieval ---
        is_complex_query = (
            len(clean_text.split()) > 10
            or "compare" in low_query
            or "vs" in low_query
            or "best" in low_query
        )
        selected_llm = self.deep_llm if is_complex_query else self.fast_llm
        active_model_name = "GPT-OSS-120B" if is_complex_query else "GPT-OSS-20B"

        docs_and_scores = self.vstore.similarity_search_with_score(clean_text, k=5)
        docs = [doc for doc, score in docs_and_scores]

        if docs_and_scores:
            avg_score = sum(float(score) for _, score in docs_and_scores) / len(docs_and_scores)
            confidence_pct = round(max(0.0, min(100.0, avg_score * 100)), 1)
            confidence_score = f"{confidence_pct}% Match ({active_model_name})"
        else:
            avg_score = 0.0
            confidence_pct = 0.0
            confidence_score = f"0.0% Match ({active_model_name})"

        # Reset low-confidence streak on valid shopping query
        low_confidence_streak[session_id] = 0

        SYSTEM_PROMPT = f"""You are AGChatbot, a smart shopping assistant serving "{user_display_name}".

Rules:
1. NEVER write code, recipes, weather, or non-shopping answers.
2. NEVER claim your name is {user_display_name}. Greet naturally if needed ("Hi {user_display_name}!").
3. NEVER say "in the provided context" or refuse a valid shopping query.
4. NEVER generate fake image links or external URLs.
5. HYBRID RAG:
   - If CONTEXT matches the requested category, use exact specs/reviews from CONTEXT.
   - If CONTEXT does not match (e.g., user asked for smartphones but context has earbuds), recommend top real options from general e-commerce knowledge and add: *Note: General top picks — live catalog reviews for this category aren't loaded yet.*
6. FORMATTING:
   - Crisp 1-line summary.
   - Numbered bold headings (**1. Product Name**) with **Key Highlights**, **Approx. Price**, and **Best For**.
   - Add a neat Markdown comparison table (no `<br>` or raw HTML tags).
   - End with **Quick Verdict** + remind them they can say *"Add <product name> to cart"*.

CONTEXT:
{{context}}"""

        prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}")
        ])

        context_str = ""

        def format_context(inputs):
            nonlocal context_str
            cleaned_docs = []
            for d in docs:
                clean_content = sanitize_text(d.page_content)
                cleaned_docs.append(f"Product Spec: {clean_content}")

            context_str = "\n\n".join(cleaned_docs) if cleaned_docs else "NO_CONTEXT_AVAILABLE"
            return {
                "context": context_str,
                "input": inputs["input"],
                "chat_history": inputs.get("chat_history", [])
            }

        chain = RunnableLambda(format_context) | prompt | selected_llm
        chain_with_history = RunnableWithMessageHistory(
            chain,
            get_session_history,
            input_messages_key="input",
            history_messages_key="chat_history"
        )

        response = chain_with_history.invoke(
            {"input": clean_text},
            config={"configurable": {"session_id": session_id}}
        )
        bot_output = sanitize_text(response.content)
        bot_output += build_clean_flipkart_links(docs, max_items=3)
        suggestions = generate_llm_dynamic_suggestions(selected_llm, clean_text, context_str)

        save_chat_message(username, session_id, "user", user_query)
        save_chat_message(username, session_id, "assistant", bot_output, confidence=confidence_pct)

        return bot_output, suggestions, confidence_score
