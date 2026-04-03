import streamlit as st
import requests
import json
import time
import os
import html as html_lib

CHATS_DIR = "chats"
os.makedirs(CHATS_DIR, exist_ok=True)


def _chat_path(chat_id):
    return os.path.join(CHATS_DIR, f"{chat_id}.json")


def _save_chat():
    """Save current chat to its own file."""
    chat_id = st.session_state.current_chat
    data = {"id": chat_id, "title": st.session_state.chat_title, "messages": st.session_state.messages}
    with open(_chat_path(chat_id), "w") as f:
        json.dump(data, f)


def _load_chat(chat_id):
    """Load a specific chat by ID."""
    path = _chat_path(chat_id)
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
            return data.get("messages", []), data.get("title", "Untitled")
        except (json.JSONDecodeError, IOError):
            return [], "Untitled"
    return [], "Untitled"


def _list_chats():
    """List all saved chats, newest first."""
    chats = []
    for fname in os.listdir(CHATS_DIR):
        if fname.endswith(".json"):
            path = os.path.join(CHATS_DIR, fname)
            try:
                with open(path, "r") as f:
                    data = json.load(f)
                chats.append({
                    "id": data.get("id", fname[:-5]),
                    "title": data.get("title", "Untitled"),
                    "mtime": os.path.getmtime(path),
                })
            except (json.JSONDecodeError, IOError):
                continue
    chats.sort(key=lambda x: x["mtime"], reverse=True)
    return chats


def _new_chat_id():
    import uuid
    return uuid.uuid4().hex[:10]


def _generate_title(query):
    """Generate a short title from the first user query."""
    title = query.strip()[:40]
    if len(query.strip()) > 40:
        title += "..."
    return title


def _delete_chat(chat_id):
    path = _chat_path(chat_id)
    if os.path.exists(path):
        os.remove(path)


def _escape(text):
    """HTML-escape text for safe rendering inside HTML blocks."""
    return html_lib.escape(str(text))


# ======================== PAGE CONFIG ========================
st.set_page_config(page_title="AI Code Assistant", layout="wide", initial_sidebar_state="expanded")

if "current_chat" not in st.session_state:
    # Check if there's a recent chat to resume
    existing = _list_chats()
    if existing:
        latest = existing[0]
        st.session_state.current_chat = latest["id"]
        msgs, title = _load_chat(latest["id"])
        st.session_state.messages = msgs
        st.session_state.chat_title = title
    else:
        st.session_state.current_chat = _new_chat_id()
        st.session_state.messages = []
        st.session_state.chat_title = "New Chat"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "chat_title" not in st.session_state:
    st.session_state.chat_title = "New Chat"

# ======================== SIDEBAR ========================
with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding:1.5rem 0 1rem;">
        <div style="font-size:2.5rem;">&#9000;&#65039;</div>
        <h2 style="margin:0; font-weight:800;">Code Assistant</h2>
        <p style="opacity:0.5; font-size:0.82rem; margin-top:2px;">Powered by LLaMA 3 &middot; Multi-Agent</p>
    </div>
    """, unsafe_allow_html=True)
    st.divider()

    st.markdown("#### Agent Pipeline")
    st.markdown("""
    <div style="font-size:0.85rem; line-height:2.2;">
        <span style="background:#6366f1;color:white;padding:2px 10px;border-radius:20px;font-weight:600;">1</span>&ensp;Research<br>
        <span style="background:#8b5cf6;color:white;padding:2px 10px;border-radius:20px;font-weight:600;">2</span>&ensp;Code<br>
        <span style="background:#a78bfa;color:white;padding:2px 10px;border-radius:20px;font-weight:600;">3</span>&ensp;Debug<br>
        <span style="background:#c4b5fd;color:#1e1b4b;padding:2px 10px;border-radius:20px;font-weight:600;">4</span>&ensp;Review
    </div>
    """, unsafe_allow_html=True)
    st.divider()

    st.markdown("#### Chats")
    if st.button("+ New Chat", use_container_width=True):
        # Save current chat first if it has messages
        if st.session_state.messages:
            _save_chat()
        st.session_state.current_chat = _new_chat_id()
        st.session_state.messages = []
        st.session_state.chat_title = "New Chat"
        st.rerun()

    # List past chats
    saved_chats = _list_chats()
    if saved_chats:
        for chat in saved_chats[:10]:  # show last 10
            col_title, col_del = st.columns([5, 1])
            is_active = chat["id"] == st.session_state.current_chat
            with col_title:
                label = f"**{chat['title']}**" if is_active else chat["title"]
                if st.button(label, key=f"chat_{chat['id']}", use_container_width=True, type="secondary"):
                    if st.session_state.messages:
                        _save_chat()
                    msgs, title = _load_chat(chat["id"])
                    st.session_state.current_chat = chat["id"]
                    st.session_state.messages = msgs
                    st.session_state.chat_title = title
                    st.rerun()
            with col_del:
                if st.button("x", key=f"del_{chat['id']}"):
                    _delete_chat(chat["id"])
                    if chat["id"] == st.session_state.current_chat:
                        st.session_state.current_chat = _new_chat_id()
                        st.session_state.messages = []
                        st.session_state.chat_title = "New Chat"
                    st.rerun()
    st.divider()
    st.markdown('<p style="text-align:center;opacity:0.3;font-size:0.72rem;">Streamlit + FastAPI + Ollama</p>', unsafe_allow_html=True)

# ======================== THEME COLORS ========================
C = dict(
    bg="#ddd6fe", bg2="#c4b5fd", card="#ede9fe", border="#a78bfa",
    text="#1e1b4b", text2="#3b0764", accent="#7c3aed",
    code_bg="#f5f3ff", code_text="#1e1b4b", code_border="#a78bfa",
    kw="#7c3aed", string="#059669", comment="#6b7280", num="#c026d3", func="#2563eb", builtin="#d97706",
)

# ======================== INJECT CSS ========================
st.markdown(f"""
<style>
    /* --- Root --- */
    html, body, .stApp, [data-testid="stAppViewContainer"],
    [data-testid="stHeader"], .main, .main > div,
    .stMainBlockContainer, [data-testid="stVerticalBlock"],
    [data-testid="stAppViewBlockContainer"] {{
        background: {C['bg']} !important;
        background-color: {C['bg']} !important;
        color: {C['text']} !important;
    }}
    .block-container {{ padding-top: 2rem; max-width: 900px; }}

    /* --- Text --- */
    .stApp *, .stApp p, .stApp span, .stApp label, .stApp div,
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] span {{
        color: {C['text']} !important;
    }}
    .stCaption, .stCaption p {{ color: {C['text2']} !important; }}

    /* --- Sidebar --- */
    section[data-testid="stSidebar"],
    section[data-testid="stSidebar"] > div,
    [data-testid="stSidebarContent"],
    [data-testid="stSidebarUserContent"],
    section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
        background: {C['bg2']} !important;
        background-color: {C['bg2']} !important;
    }}
    section[data-testid="stSidebar"] {{ border-right: 1px solid {C['border']} !important; }}
    section[data-testid="stSidebar"] * {{ color: {C['text']} !important; }}

    /* --- Bottom bar --- */
    [data-testid="stBottomBlockContainer"],
    [data-testid="stBottom"], [data-testid="stBottom"] > div {{
        background: {C['bg']} !important;
        background-color: {C['bg']} !important;
    }}

    /* --- Hero --- */
    .hero-title {{
        font-size: 2.4rem; font-weight: 800; letter-spacing: -1px;
        background: linear-gradient(135deg, #6366f1, #8b5cf6, #d946ef);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }}
    .hero-sub {{
        color: {C['text2']} !important; -webkit-text-fill-color: {C['text2']} !important;
        font-size: 1rem; margin-top: 4px; margin-bottom: 2rem;
    }}

    /* --- Agent card --- */
    .agent-card {{
        background: {C['card']}; border: 1px solid {C['border']};
        border-radius: 14px; padding: 1.2rem 1.4rem; margin-bottom: 0.6rem;
    }}
    .agent-badge {{
        display: inline-block; padding: 3px 12px; border-radius: 20px;
        font-size: 0.75rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px;
    }}
    .b-research {{ background: rgba(99,102,241,0.15); color: #818cf8 !important; -webkit-text-fill-color: #818cf8 !important; }}
    .b-code    {{ background: rgba(139,92,246,0.15); color: #a78bfa !important; -webkit-text-fill-color: #a78bfa !important; }}
    .b-debug   {{ background: rgba(244,114,182,0.15); color: #f472b6 !important; -webkit-text-fill-color: #f472b6 !important; }}
    .b-review  {{ background: rgba(52,211,153,0.15); color: #34d399 !important; -webkit-text-fill-color: #34d399 !important; }}
    .agent-desc {{ color: {C['text2']} !important; -webkit-text-fill-color: {C['text2']} !important; font-size: 0.82rem; }}
    .agent-body, .agent-text {{
        color: {C['text']} !important; -webkit-text-fill-color: {C['text']} !important;
        font-size: 0.92rem; line-height: 1.75; margin-top: 0.6rem;
        white-space: pre-wrap; word-wrap: break-word;
    }}
    /* Inline code (backtick words) — no dark highlight */
    .stApp code, .agent-card code, .agent-body code, .agent-text code,
    [data-testid="stMarkdownContainer"] code {{
        background: {C['card']} !important; background-color: {C['card']} !important;
        color: {C['accent']} !important; -webkit-text-fill-color: {C['accent']} !important;
        padding: 2px 6px !important; border-radius: 4px !important;
        font-size: 0.88em !important; font-family: 'Fira Code', 'Consolas', monospace !important;
        border: 1px solid {C['border']} !important;
    }}
    /* Ensure code-block inside agent-card keeps its own background */
    .agent-card .code-block {{
        background: {C['code_bg']} !important; background-color: {C['code_bg']} !important;
        color: {C['code_text']} !important; -webkit-text-fill-color: {C['code_text']} !important;
        margin: 0.6rem 0 !important;
    }}

    /* --- Custom code block (replaces st.code) --- */
    .code-block {{
        background: {C['code_bg']} !important; background-color: {C['code_bg']} !important;
        color: {C['code_text']} !important; -webkit-text-fill-color: {C['code_text']} !important;
        border: 1px solid {C['code_border']} !important; border-radius: 12px !important;
        padding: 1rem 1.2rem !important; margin: 0.5rem 0 1rem !important;
        font-family: 'Fira Code', 'Cascadia Code', 'JetBrains Mono', 'Consolas', monospace !important;
        font-size: 0.85rem !important; line-height: 1.7 !important;
        overflow-x: auto !important; white-space: pre !important; tab-size: 4 !important;
    }}
    .code-block, .code-block * {{
        color: {C['code_text']} !important; -webkit-text-fill-color: {C['code_text']} !important;
        background: transparent !important;
    }}

    /* --- Chat bubble --- */
    .chat-user {{
        background: linear-gradient(135deg, #7c3aed, #a78bfa);
        padding: 0.85rem 1.2rem; border-radius: 18px 18px 4px 18px;
        margin: 0.8rem 0; max-width: 80%; margin-left: auto;
        font-size: 0.95rem; line-height: 1.6;
    }}
    .chat-user, .chat-user * {{ color: white !important; -webkit-text-fill-color: white !important; }}

    /* --- Chat input — brute force every element --- */
    .stApp textarea {{
        background: {C['card']} !important; background-color: {C['card']} !important;
        color: {C['text']} !important; -webkit-text-fill-color: {C['text']} !important;
        caret-color: {C['accent']} !important;
        border: 2px solid {C['border']} !important;
        border-radius: 14px !important;
        min-height: 52px !important; font-size: 1rem !important;
        padding: 0.75rem 1rem !important;
    }}
    .stApp textarea:focus {{
        border-color: {C['accent']} !important;
        box-shadow: 0 0 0 3px rgba(124,58,237,0.18) !important;
    }}
    .stApp textarea::placeholder {{
        color: {C['text2']} !important; -webkit-text-fill-color: {C['text2']} !important;
        opacity: 0.7 !important;
    }}
    /* Kill wrapper borders so only textarea has the border */
    [data-testid="stChatInput"],
    [data-testid="stChatInput"] > div,
    [data-testid="stChatInput"] > div > div,
    [data-testid="stChatInput"] form,
    [data-testid="stChatInput"] form > div,
    .stChatInput, .stChatInput > div {{
        background: transparent !important; background-color: transparent !important;
        border: none !important; box-shadow: none !important;
        outline: none !important; padding: 0 !important;
    }}
    /* Send button */
    [data-testid="stBottom"] button,
    .stApp [data-testid="stChatInput"] button {{
        background: linear-gradient(135deg, {C['accent']}, #a78bfa) !important;
        color: white !important; border: none !important; border-radius: 10px !important;
    }}
    [data-testid="stBottom"] button svg,
    .stApp [data-testid="stChatInput"] button svg {{
        fill: white !important; stroke: white !important;
    }}

    /* --- Buttons --- */
    .stButton > button {{
        background: linear-gradient(135deg, {C['accent']}, #a78bfa) !important;
        color: white !important; border: none !important; border-radius: 10px !important;
        font-weight: 600 !important; transition: all 0.2s !important;
    }}
    .stButton > button, .stButton > button span {{ color: white !important; -webkit-text-fill-color: white !important; }}
    .stButton > button:hover {{ transform: translateY(-1px) !important; box-shadow: 0 4px 15px rgba(124,58,237,0.3) !important; }}
    .stButton > button[kind="secondary"] {{ background: transparent !important; border: 1px solid {C['border']} !important; }}
    .stButton > button[kind="secondary"], .stButton > button[kind="secondary"] span {{ color: {C['text2']} !important; -webkit-text-fill-color: {C['text2']} !important; }}
    .stDownloadButton > button {{
        background: linear-gradient(135deg, {C['accent']}, #a78bfa) !important;
        color: white !important; border: none !important; border-radius: 10px !important;
    }}
    .stDownloadButton > button, .stDownloadButton > button span {{ color: white !important; -webkit-text-fill-color: white !important; }}

    /* --- Hide Streamlit's st.code blocks if any leak through --- */
    .stCodeBlock, [data-testid="stCodeBlock"] {{ display: none !important; }}

    /* --- Dividers --- */
    hr {{ border-color: {C['border']} !important; opacity: 0.4; }}

    /* --- Scrollbar --- */
    ::-webkit-scrollbar {{ width: 6px; }}
    ::-webkit-scrollbar-thumb {{ background: {C['border']}; border-radius: 3px; }}

    /* --- Welcome --- */
    .welcome-wrap {{ display: flex; flex-direction: column; align-items: center; padding: 4rem 1rem 2rem; text-align: center; }}
    .welcome-icon {{ font-size: 3.5rem; margin-bottom: 1rem; }}
    .welcome-heading {{ font-size: 1.35rem; font-weight: 700; color: {C['text']} !important; -webkit-text-fill-color: {C['text']} !important; }}
    .welcome-text {{ color: {C['text2']} !important; -webkit-text-fill-color: {C['text2']} !important; font-size: 0.95rem; margin-bottom: 2rem; max-width: 450px; }}
    .example-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; max-width: 560px; width: 100%; }}
    .example-card {{
        background: {C['card']}; border: 1px solid {C['border']}; border-radius: 12px;
        padding: 0.9rem 1rem; font-size: 0.85rem; text-align: left; cursor: default; transition: border-color 0.2s;
    }}
    .example-card, .example-card * {{ color: {C['text2']} !important; -webkit-text-fill-color: {C['text2']} !important; }}
    .example-card:hover {{ border-color: {C['accent']}; }}
    .example-label {{ font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 4px; }}
    .example-label, .example-label * {{ color: {C['accent']} !important; -webkit-text-fill-color: {C['accent']} !important; }}

    /* --- Spinner --- */
    .stSpinner > div > div {{ border-top-color: {C['accent']} !important; }}
    .stAlert {{ border-radius: 10px !important; }}

    /* Hide Deploy button */
    [data-testid="stToolbar"] [data-testid="stDeployButton"],
    .stDeployButton {{ display: none !important; }}
</style>
""", unsafe_allow_html=True)


# ======================== HEADER ========================
st.markdown("""
<div>
    <div class="hero-title">AI Code Assistant</div>
    <div class="hero-sub">Describe a Python problem &mdash; 4 agents research, generate, debug, and optimize the code for you.</div>
</div>
""", unsafe_allow_html=True)


# ======================== RENDER HELPERS ========================
def _render_code_block(code_text):
    """Render code as a custom HTML pre block — no st.code()."""
    escaped = _escape(code_text)
    st.markdown(f'<div class="code-block">{escaped}</div>', unsafe_allow_html=True)


def _render_response(data):
    agents = [
        ("research", "Research", "b-research", "Analyzed requirements and context"),
        ("code",     "Code",     "b-code",     "Generated initial implementation"),
        ("debug",    "Debug",    "b-debug",    "Identified and fixed potential bugs"),
        ("final_code","Review",  "b-review",   "Optimized and finalized the code"),
    ]
    for key, label, badge, desc in agents:
        content = data.get(key, "")
        if not content:
            continue

        # Format content: extract ```code``` blocks and render them with code-block styling
        # Everything else rendered as normal text inside the card
        import re
        segments = re.split(r'(```[\w]*\n[\s\S]*?```)', content)

        body_html = ""
        for seg in segments:
            seg = seg.strip()
            if not seg:
                continue
            if seg.startswith("```") and seg.endswith("```"):
                # Extract code between backticks
                code = re.sub(r'^```[\w]*\n?', '', seg)
                code = re.sub(r'```$', '', code).strip()
                body_html += f'<div class="code-block">{_escape(code)}</div>'
            else:
                body_html += f'<div class="agent-text">{_escape(seg)}</div>'

        st.markdown(f"""
        <div class="agent-card">
            <span class="agent-badge {badge}">{label} Agent</span>
            <span class="agent-desc">&ensp;&mdash; {desc}</span>
            {body_html}
        </div>
        """, unsafe_allow_html=True)

    final = data.get("final_code", "")
    if final:
        # Extract code from the final output for execution
        import re as _re
        code_matches = _re.findall(r'```[\w]*\n([\s\S]*?)```', final)
        runnable_code = code_matches[-1].strip() if code_matches else final.strip()

        col_dl, col_run, col_spacer = st.columns([1, 1, 2])
        with col_dl:
            st.download_button("Download Code", data=final, file_name="generated_code.py", mime="text/plain")
        with col_run:
            run_key = f"run_{hash(runnable_code[:50])}"
            if st.button("Run Code", key=run_key):
                with st.spinner("Executing..."):
                    try:
                        exec_res = requests.post(
                            "http://127.0.0.1:8000/execute",
                            json={"code": runnable_code},
                            timeout=15,
                        )
                        result = exec_res.json()
                        if result["returncode"] == 0:
                            st.markdown(f"""
                            <div style="background:#ecfdf5;border:1px solid #10b981;border-radius:10px;padding:1rem;margin-top:0.5rem;">
                                <div style="font-weight:700;color:#047857;margin-bottom:0.4rem;font-size:0.85rem;">Output</div>
                                <pre style="margin:0;color:#1e1b4b;font-size:0.85rem;white-space:pre-wrap;">{_escape(result["stdout"] or "(no output)")}</pre>
                            </div>
                            """, unsafe_allow_html=True)
                        else:
                            st.markdown(f"""
                            <div style="background:#fef2f2;border:1px solid #ef4444;border-radius:10px;padding:1rem;margin-top:0.5rem;">
                                <div style="font-weight:700;color:#dc2626;margin-bottom:0.4rem;font-size:0.85rem;">Error</div>
                                <pre style="margin:0;color:#7f1d1d;font-size:0.85rem;white-space:pre-wrap;">{_escape(result["stderr"])}</pre>
                            </div>
                            """, unsafe_allow_html=True)
                    except Exception as e:
                        st.error(f"Execution failed: {e}")


# ======================== CHAT HISTORY ========================
if st.session_state.messages:
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(f'<div class="chat-user">{_escape(msg["content"])}</div>', unsafe_allow_html=True)
        elif "data" in msg:
            _render_response(msg["data"])
        else:
            st.markdown(msg.get("content", ""))
else:
    st.markdown(f"""
    <div class="welcome-wrap">
        <div class="welcome-icon">&#128640;</div>
        <div class="welcome-heading">What would you like to build?</div>
        <div class="welcome-text">Describe a Python coding task and 4 AI agents will research, generate, debug, and optimize the code for you.</div>
        <div class="example-grid">
            <div class="example-card"><div class="example-label">Generate</div>Write a function to check if a number is prime</div>
            <div class="example-card"><div class="example-label">Debug</div>Fix a sorting function that fails on empty lists</div>
            <div class="example-card"><div class="example-label">Optimize</div>Make this nested loop more efficient</div>
            <div class="example-card"><div class="example-label">Explain</div>How does recursion work in Python?</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ======================== CHAT INPUT ========================
user_input = st.chat_input("Describe what you want to build...")

# When user submits a new message, save it and mark as pending
if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    st.session_state.pending_query = user_input
    if st.session_state.chat_title == "New Chat":
        st.session_state.chat_title = _generate_title(user_input)
    _save_chat()
    st.rerun()

# If there's a pending query, stream the response from all 4 agents
if st.session_state.get("pending_query"):
    query = st.session_state.pending_query

    # Build history for conversation context (last 6 messages)
    history = st.session_state.messages[-6:]

    agent_steps = ["research", "code", "debug", "final_code"]
    agent_labels = {"research": "Research Agent", "code": "Code Agent", "debug": "Debug Agent", "final_code": "Review Agent"}

    # Create UI placeholders for live progress
    progress_placeholder = st.empty()
    agent_placeholders = {key: st.empty() for key in agent_steps}

    def update_progress(completed, timings):
        html = ""
        for i, key in enumerate(agent_steps):
            label = agent_labels[key]
            if key in completed:
                t = timings.get(key, 0)
                status = completed[key]
                if status == "done":
                    html += f'<div style="display:flex;align-items:center;gap:8px;margin:4px 0;font-size:0.88rem;">'
                    html += f'<span style="width:10px;height:10px;border-radius:50%;background:#10b981;display:inline-block;"></span>'
                    html += f' {label} <span style="color:{C["text2"]};font-size:0.78rem;margin-left:4px;">({t}s)</span></div>'
                else:
                    html += f'<div style="display:flex;align-items:center;gap:8px;margin:4px 0;font-size:0.88rem;">'
                    html += f'<span style="width:10px;height:10px;border-radius:50%;background:#ef4444;display:inline-block;"></span>'
                    html += f' {label} <span style="color:#ef4444;font-size:0.78rem;margin-left:4px;">(failed, {t}s)</span></div>'
            elif i == len(completed):
                html += f'<div style="display:flex;align-items:center;gap:8px;margin:4px 0;font-size:0.88rem;">'
                html += f'<span style="width:10px;height:10px;border-radius:50%;background:{C["accent"]};box-shadow:0 0 8px rgba(124,58,237,0.5);display:inline-block;"></span>'
                html += f' {label} <span style="color:{C["text2"]};font-size:0.78rem;margin-left:4px;">working...</span></div>'
            else:
                html += f'<div style="display:flex;align-items:center;gap:8px;margin:4px 0;font-size:0.88rem;">'
                html += f'<span style="width:10px;height:10px;border-radius:50%;background:{C["border"]};display:inline-block;"></span>'
                html += f' {label} <span style="color:{C["text2"]};font-size:0.78rem;margin-left:4px;">waiting</span></div>'
        progress_placeholder.markdown(html, unsafe_allow_html=True)

    completed = {}
    timings = {}
    data = {}
    update_progress(completed, timings)

    try:
        # Stream from the /generate/stream endpoint
        with requests.post(
            "http://127.0.0.1:8000/generate/stream",
            json={"query": query, "history": history},
            stream=True,
            timeout=300,
        ) as res:
            for line in res.iter_lines():
                if not line:
                    continue
                update = json.loads(line)
                key = update["agent"]
                status = update.get("status", "done")
                elapsed = update.get("time", 0)

                completed[key] = status
                timings[key] = elapsed
                data[key] = update.get("result", "")

                update_progress(completed, timings)

        time.sleep(0.3)
        progress_placeholder.empty()
        for p in agent_placeholders.values():
            p.empty()

        # Save response and clear pending
        st.session_state.messages.append({"role": "assistant", "data": data})
        st.session_state.pending_query = None
        _save_chat()
        st.rerun()

    except requests.exceptions.ConnectionError:
        progress_placeholder.empty()
        st.session_state.pending_query = None
        st.error("Cannot connect to backend. Make sure FastAPI is running on port 8000.")
    except requests.exceptions.Timeout:
        progress_placeholder.empty()
        st.session_state.pending_query = None
        st.error("Request timed out. The model may be taking too long.")
    except Exception as e:
        progress_placeholder.empty()
        st.session_state.pending_query = None
        st.error(f"Something went wrong: {e}")
