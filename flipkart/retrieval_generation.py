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
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableLambda
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory

from flipkart.data_ingestion import get_vector_store
from auto_db import verify_jwt_token, save_chat_message, check_rate_limit

load_dotenv()

CONFIDENCE_THRESHOLD = 0.81  # Calibrated for BAAI/bge-base-en-v1.5 (products ~0.845 vs off-topic ~0.77)

session_memory_store = {}
low_confidence_streak = {}  # Tracks consecutive off-topic / < 0.81 queries per session_id


def get_session_history(session_id: str):
    if session_id not in session_memory_store:
        session_memory_store[session_id] = ChatMessageHistory()
    # Keep only the last 4 messages (2 turns) so follow-ups stay fast and never overflow Groq tokens
    if len(session_memory_store[session_id].messages) > 4:
        session_memory_store[session_id].messages = session_memory_store[session_id].messages[-4:]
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


def route_intent(llm, user_query: str) -> str:
    """Fast LLM Intent Router: GREETING | SHOPPING_QUERY | OFF_TOPIC."""
    try:
        prompt = f"""Classify the user message for an e-commerce shopping assistant.
Message: "{user_query}"

Return ONLY one word from: GREETING, SHOPPING_QUERY, OFF_TOPIC

Rules:
- Coding (python, binary search), weather, recipes, math, sports trivia -> OFF_TOPIC
- ANY product category (phones, laptops, earbuds, shoes, stationery, shirts, pants, nail paints, makeup, fashion, books, home/kitchen) OR Hinglish/English availability questions ("tere paas X hai?", "do you have X?", "suggest top 5") -> SHOPPING_QUERY
- Simple hellos like "hi", "hello", "hey" (without any product ask) -> GREETING"""
        res = llm.invoke(prompt)
        label = res.content.strip().upper()
        for valid in ("GREETING", "OFF_TOPIC", "SHOPPING_QUERY"):
            if valid in label:
                return valid
    except Exception:
        pass
    return "SHOPPING_QUERY"


def is_catalog_match(user_query: str, docs: list) -> bool:
    """Checks keyword overlap between query and AstraDB docs to prevent category mismatch."""
    if not docs:
        return False
    stop_words = {
        "show", "best", "top", "good", "under", "with", "for", "and", "the", "are",
        "recommend", "compare", "list", "give", "want", "buy", "price", "rated", "in"
    }
    query_words = {
        w for w in re.findall(r'[a-z0-9]+', user_query.lower())
        if len(w) > 2 and w not in stop_words
    }
    if not query_words:
        return True
    combined_docs = " ".join(sanitize_text(d.page_content).lower() for d in docs)
    return sum(1 for w in query_words if w in combined_docs) >= 1


def extract_recommended_products(llm, assistant_reply: str) -> list[str]:
    """Extracts up to 5 exact product names via regex (0 API calls, instant speed)."""
    names = []
    # 1. Extract from Markdown table column 2: | 1 | **Realme Narzo 50 Pro 5G** (₹18,999) | ...
    for line in assistant_reply.splitlines():
        if "|" in line and not line.strip().startswith("| #") and "---" not in line:
            parts = [p.strip() for p in line.split("|") if p.strip()]
            if len(parts) >= 2 and parts[0].isdigit():
                raw = re.sub(r'\(.*?\)', '', parts[1])
                raw = re.sub(r'[\*`]', '', raw).strip()
                if len(raw) >= 3 and raw not in names:
                    names.append(raw)
    if names:
        return names[:5]

    # 2. Fallback: extract bolded product names from bullet/verdict lines
    ignore = {
        "quick verdict", "pros", "cons", "pros & cons", "key specs", "best for",
        "low confidence", "out of domain", "customer review highlights", "note", "tip"
    }
    for m in re.findall(r'\*\*([A-Z][A-Za-z0-9\s\+\-]{3,40})\*\*', assistant_reply):
        clean = m.strip()
        if clean.lower() not in ignore and clean not in names:
            names.append(clean)
    return names[:5]


def generate_llm_dynamic_suggestions(llm, user_query: str, product_context: str) -> list:
    """Uses active Groq LLM to dynamically generate 3 context-aware follow-ups for ANY item."""
    try:
        prompt_text = f"""Based on the user query: "{user_query}" and retrieved product context:
"{product_context[:600]}"

Generate exactly 3 short, relevant follow-up questions/prompts that the user might want to ask next about these specific products (e.g., brand comparison, specifications, durability, prices, or budget alternatives).
Return ONLY a valid JSON array of 3 strings. Example format:
["💡 Compare prices with top alternative brands", "💡 Check material quality and specs", "💡 Show budget-friendly options"]"""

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
        "💡 Compare with alternative brands",
        "💡 Check customer review ratings & durability",
        "💡 Show budget-friendly options"
    ]


class ECommerceRAGEngine:
    def __init__(self):
        self.vstore = get_vector_store()
        # High-limit fast model on Groq (prevents 100 RPD rate-limit crashes)
        self.fast_llm = ChatGroq(
            model_name="llama-3.1-8b-instant",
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
        """Returns: (bot_output, suggestions, confidence_score, product_names)"""
        is_valid, token_data = verify_jwt_token(jwt_token)
        if not is_valid:
            return f"❌ 401 Unauthorized Access: {token_data}", [], "N/A", []

        username = token_data["username"]
        user_display_name = token_data.get("full_name", username)

        allowed, limit_msg = check_rate_limit(username)
        if not allowed:
            return limit_msg, [], "Rate-Limited", []

        guard = apply_security_guardrails(user_query)
        if guard["is_threat"]:
            return guard["message"], [], "0%", []

        clean_text = guard["clean_input"]
        low_query = clean_text.lower()

        is_complex_query = (
            len(clean_text.split()) > 10
            or "compare" in low_query
            or "vs" in low_query
            or "best" in low_query
        )
        selected_llm = self.deep_llm if is_complex_query else self.fast_llm
        active_model_name = "GPT-OSS-120B" if is_complex_query else "Llama-3.1-8B"

        # --- Fast LLM Intent Routing ---
        intent = route_intent(self.fast_llm, clean_text)

        greeting_words = ["hi", "hello", "hey", "how are you", "my name is", "who are you"]
        is_general_greeting = (
            intent == "GREETING"
            or (any(low_query == g or low_query.startswith(g + " ") for g in greeting_words) and len(clean_text.split()) < 4)
        )

        product_names = []

        if intent == "OFF_TOPIC":
            streak = low_confidence_streak.get(session_id, 0) + 1
            low_confidence_streak[session_id] = streak

            if streak > 3:
                bot_output = (
                    f"🚫 **Out of Domain ({streak} consecutive off-topic queries):** "
                    "This topic appears to be outside our e-commerce domain.\n\n"
                    "Try asking about **smartphones, laptops, audio gear, home essentials, fashion, or stationery**."
                )
                suggestions = [
                    "💡 Show top-rated smartphones under ₹20,000",
                    "💡 Compare wireless earbuds by battery life",
                    "💡 Recommend bestselling laptops for students"
                ]
            else:
                bot_output = (
                    f"🤔 **Low Confidence (Off-Topic — Attempt {streak}/3):** "
                    "I can only help with **product searches, comparisons, reviews, and buying recommendations**."
                )
                suggestions = [
                    "💡 Specify product type (e.g., phone, laptop, shoes)",
                    "💡 Add a budget range (e.g., under ₹15,000)",
                    "💡 Mention a brand or must-have feature"
                ]

            save_chat_message(username, session_id, "user", user_query)
            save_chat_message(username, session_id, "assistant", bot_output, confidence=20.0)
            return bot_output, suggestions, "20.0% · Off-Topic", []

        if is_general_greeting:
            low_confidence_streak[session_id] = 0
            SYSTEM_PROMPT = f"""You are the Enterprise AI Shopping Assistant. 
YOUR NAME IS NOT {user_display_name}. {user_display_name} IS THE USER/CUSTOMER.
Always greet the customer as "Hi {user_display_name}!" 
Be warm and ask how you can help them find smartphones, stationeries, notebooks, laptops, clothing, or any product specs today."""

            prompt = ChatPromptTemplate.from_messages([
                ("system", SYSTEM_PROMPT),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{input}")
            ])

            chain = prompt | self.fast_llm
            chain_with_history = RunnableWithMessageHistory(
                chain,
                get_session_history,
                input_messages_key="input",
                history_messages_key="chat_history"
            )

            try:
                response = chain_with_history.invoke(
                    {"input": clean_text},
                    config={"configurable": {"session_id": session_id}}
                )
                bot_output = response.content
            except Exception as e:
                if "rate_limit" in str(e).lower() or "429" in str(e):
                    return (
                        "⏳ **Groq API rate limit hit.** Please wait 15–30 seconds and try again.",
                        ["💡 Retry this query", "💡 Try a shorter question"],
                        "Rate-Limited",
                        []
                    )
                raise e

            suggestions = [
                "💡 Show trending deals today",
                "💡 Recommend stationeries & office supplies",
                "💡 Show best value budget products"
            ]
            confidence_pct = 100.0
            confidence_score = f"100% Match ({active_model_name})"
        else:
            docs_and_scores = self.vstore.similarity_search_with_score(clean_text, k=5)
            docs = [doc for doc, score in docs_and_scores]

            if docs_and_scores:
                avg_score = sum(float(score) for _, score in docs_and_scores) / len(docs_and_scores)
                confidence_pct = round(max(0.0, min(100.0, avg_score * 100)), 1)
            else:
                avg_score = 0.0
                confidence_pct = 0.0

            low_confidence_streak[session_id] = 0
            catalog_hit = is_catalog_match(clean_text, docs)
            badge_mode = "Catalog-Verified" if catalog_hit else "General Picks"
            confidence_score = f"{confidence_pct}% · {badge_mode} ({active_model_name})"

            SYSTEM_PROMPT = f"""You are the Enterprise AI Shopping Assistant serving the user "{user_display_name}".
Guidelines:
1. NEVER claim your name is {user_display_name}. Greet them naturally if needed ("Hi {user_display_name}!").
2. Understand common Indian English / Hinglish typos automatically (e.g., "naipents" -> nail polish/nail paint, "paints" -> pants/trousers, "shirst" -> shirts).
3. Dynamic Recommendation Rule: Tailor product specs and recommendations EXACTLY to what the user asks for. Ignore unrelated items from earlier chat history (e.g., notebooks/pens when the user switched to shirts, pants, or nail paints).
4. HYBRID RAG MODE: {badge_mode}
   - If "Catalog-Verified", use exact specs & include a short **Customer Review Highlights** section from the CONTEXT below.
   - If "General Picks", recommend the best current real products in India (available on Flipkart) using general e-commerce knowledge. NEVER say "our catalog only includes...", "aren't part of our inventory", or refuse a shopping request!
5. NEVER generate fake image links or external URLs (the app attaches real product photos and Flipkart links automatically).
6. BUYER-FOCUSED FORMATTING:
   - Start with a crisp 1-line summary.
   - Add a clean Markdown comparison table with columns: `# | Product (Approx. Price) | Key Specs | Battery / Feature | Best For` (NO `<br>` or raw HTML tags).
   - Follow with a short **Pros & Cons** breakdown for the top picks so the buyer can easily decide.
   - End with a clear **Quick Verdict** telling the user which one to buy based on their priority.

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
                if docs and catalog_hit:
                    cleaned_docs = [f"Product Spec: {sanitize_text(d.page_content)}" for d in docs]
                    context_str = "\n\n".join(cleaned_docs)
                else:
                    context_str = "NO_CONTEXT_AVAILABLE"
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

            try:
                response = chain_with_history.invoke(
                    {"input": clean_text},
                    config={"configurable": {"session_id": session_id}}
                )
            except Exception as e:
                if "rate_limit" in str(e).lower() or "429" in str(e):
                    fallback_chain = RunnableLambda(format_context) | prompt | self.fast_llm
                    fallback_with_history = RunnableWithMessageHistory(
                        fallback_chain,
                        get_session_history,
                        input_messages_key="input",
                        history_messages_key="chat_history"
                    )
                    try:
                        response = fallback_with_history.invoke(
                            {"input": clean_text},
                            config={"configurable": {"session_id": session_id}}
                        )
                        active_model_name = "Llama-3.1-8B (Fallback)"
                        confidence_score = f"{confidence_pct}% · {badge_mode} ({active_model_name})"
                    except Exception:
                        return (
                            "⏳ **Groq API rate limit hit.** Please wait 15–30 seconds and try again.",
                            ["💡 Retry this query", "💡 Try a shorter question"],
                            "Rate-Limited",
                            []
                        )
                else:
                    raise e

            bot_output = sanitize_text(response.content)
            product_names = extract_recommended_products(self.fast_llm, bot_output)
            suggestions = generate_llm_dynamic_suggestions(self.fast_llm, clean_text, context_str)

        save_chat_message(username, session_id, "user", user_query)
        save_chat_message(username, session_id, "assistant", bot_output, confidence=confidence_pct)

        return bot_output, suggestions, confidence_score, product_names
