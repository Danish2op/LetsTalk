import streamlit as st
import time
import uuid
import secrets
from firebase_config import (
    create_room,
    check_room_valid,
    join_room,
    send_message,
    get_messages,
    kill_room,
    is_room_active
)

# Page configuration
st.set_page_config(
    page_title="JustNotOnHinge Chat",
    page_icon="🔒",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom premium CSS & JS injections
# 1. Dark Mode, Glassmorphism, Google Fonts, Chat bubbles layout
# 2. Print prevention CSS
# 3. Screenshot/Blur-on-unfocus and copy-paste block JS
CUSTOM_STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=Space+Grotesk:wght@500;700&display=swap');

/* Apply font to entire app */
html, body, [class*="css"], .stApp {
    font-family: 'Outfit', sans-serif !important;
    background-color: #050508 !important;
    color: #f1f5f9 !important;
}

/* Background violet/blue glowing radial gradients */
.stApp::before {
    content: "";
    position: absolute;
    top: -10%;
    left: -10%;
    width: 60%;
    height: 60%;
    background: radial-gradient(circle, rgba(139, 92, 246, 0.12) 0%, rgba(0,0,0,0) 70%);
    z-index: 0;
    pointer-events: none;
}
.stApp::after {
    content: "";
    position: absolute;
    bottom: -10%;
    right: -10%;
    width: 60%;
    height: 60%;
    background: radial-gradient(circle, rgba(59, 130, 246, 0.08) 0%, rgba(0,0,0,0) 70%);
    z-index: 0;
    pointer-events: none;
}

/* Hide Streamlit headers and footers */
header {visibility: hidden !important;}
footer {visibility: hidden !important;}
#MainMenu {visibility: hidden !important;}

/* Center and style the main Streamlit container as the glass bento card */
.block-container {
    max-width: 620px !important;
    padding: 3rem 2.5rem !important;
    background: rgba(10, 10, 15, 0.7) !important;
    backdrop-filter: blur(20px) !important;
    -webkit-backdrop-filter: blur(20px) !important;
    border: 1px solid rgba(255, 255, 255, 0.06) !important;
    border-radius: 24px !important;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5) !important;
    margin-top: 3.5rem !important;
    margin-bottom: 3.5rem !important;
}

/* Vertically center all columns */
div[data-testid="stHorizontalBlock"] {
    align-items: center !important;
    gap: 1rem !important;
}

/* Title Styling */
.gradient-title {
    background: linear-gradient(135deg, #a78bfa 0%, #60a5fa 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 800;
    font-size: 2.5rem;
    text-align: center;
    margin-bottom: 0.5rem;
    letter-spacing: -0.05em;
}

.subtitle {
    color: #64748b;
    text-align: center;
    font-size: 0.95rem;
    margin-bottom: 2rem;
    font-weight: 300;
}

/* Custom styled inputs */
div[data-baseweb="input"] {
    background-color: rgba(255, 255, 255, 0.04) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 12px !important;
    color: #f1f5f9 !important;
    transition: all 0.3s ease;
}
div[data-baseweb="input"]:focus-within {
    border-color: #8b5cf6 !important;
    box-shadow: 0 0 0 2px rgba(139, 92, 246, 0.15) !important;
}

/* Button Premium styling */
div.stButton > button {
    background: linear-gradient(135deg, #8b5cf6 0%, #4f46e5 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 0.75rem 2rem !important;
    font-weight: 600 !important;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
    box-shadow: 0 4px 12px rgba(139, 92, 246, 0.2) !important;
    width: 100%;
}
div.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 18px rgba(139, 92, 246, 0.35) !important;
}

/* Leave Chat Button (Low-profile glass styling) */
div.leave-btn > div.stButton > button {
    background: rgba(255, 255, 255, 0.05) !important;
    color: #94a3b8 !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    box-shadow: none !important;
}
div.leave-btn > div.stButton > button:hover {
    background: rgba(255, 255, 255, 0.08) !important;
    color: #f1f5f9 !important;
    box-shadow: none !important;
    border-color: rgba(255, 255, 255, 0.15) !important;
}

/* Kill Button (Red accent) */
div.kill-btn > div.stButton > button {
    background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%) !important;
    box-shadow: 0 4px 12px rgba(239, 68, 68, 0.2) !important;
}
div.kill-btn > div.stButton > button:hover {
    box-shadow: 0 6px 18px rgba(239, 68, 68, 0.35) !important;
}

/* Pulsing secure live indicator */
.sync-status {
    font-size: 0.65rem !important;
    font-weight: 800 !important;
    letter-spacing: 0.08em !important;
    color: #10b981 !important;
    background: rgba(16, 185, 129, 0.08) !important;
    padding: 4px 10px !important;
    border-radius: 20px !important;
    border: 1px solid rgba(16, 185, 129, 0.2) !important;
    margin-left: 12px !important;
    display: inline-flex !important;
    align-items: center !important;
    vertical-align: middle !important;
    animation: pulse 2s infinite !important;
}

@keyframes pulse {
    0% {
        box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.3);
    }
    70% {
        box-shadow: 0 0 0 6px rgba(16, 185, 129, 0);
    }
    100% {
        box-shadow: 0 0 0 0 rgba(16, 185, 129, 0);
    }
}

/* Chat box container */
.chat-container {
    height: 400px;
    overflow-y: auto;
    padding: 1.25rem !important;
    border-radius: 16px !important;
    background: rgba(5, 5, 8, 0.5) !important;
    border: 1px solid rgba(255, 255, 255, 0.04) !important;
    margin-bottom: 1.5rem !important;
    display: flex !important;
    flex-direction: column !important;
    gap: 1rem !important;
    scrollbar-width: thin !important;
    scrollbar-color: rgba(139, 92, 246, 0.25) transparent !important;
}
.chat-container::-webkit-scrollbar {
    width: 5px !important;
}
.chat-container::-webkit-scrollbar-track {
    background: transparent !important;
}
.chat-container::-webkit-scrollbar-thumb {
    background-color: rgba(139, 92, 246, 0.25) !important;
    border-radius: 20px !important;
}

/* Glassmorphic bubble styles */
.chat-bubble-self {
    align-self: flex-end !important;
    background: linear-gradient(135deg, rgba(139, 92, 246, 0.25) 0%, rgba(79, 70, 229, 0.2) 100%) !important;
    border: 1px solid rgba(139, 92, 246, 0.4) !important;
    color: #f5f3ff !important;
    padding: 0.75rem 1.15rem !important;
    border-radius: 16px 16px 4px 16px !important;
    max-width: 70% !important;
    font-size: 0.95rem !important;
    box-shadow: 0 4px 16px rgba(139, 92, 246, 0.1) !important;
    word-wrap: break-word !important;
}
.chat-bubble-other {
    align-self: flex-start !important;
    background: rgba(255, 255, 255, 0.04) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    color: #e2e8f0 !important;
    padding: 0.75rem 1.15rem !important;
    border-radius: 16px 16px 16px 4px !important;
    max-width: 70% !important;
    font-size: 0.95rem !important;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2) !important;
    word-wrap: break-word !important;
}

.sender-meta {
    font-size: 0.75rem !important;
    color: #475569 !important;
    margin-bottom: 0.25rem !important;
    font-weight: 600 !important;
}
.sender-meta-self {
    text-align: right !important;
    color: #a78bfa !important;
}

/* Screenshot/print guard */
@media print {
    body, html, .stApp {
        display: none !important;
    }
}
body {
    user-select: none !important;
    -webkit-user-select: none !important;
}

/* Protected overlay when tab loses focus */
#protected-overlay {
    display: none;
    position: fixed;
    top: 0; left: 0; width: 100vw; height: 100vh;
    background: rgba(5, 5, 8, 0.96);
    backdrop-filter: blur(25px);
    z-index: 999999;
    justify-content: center;
    align-items: center;
    flex-direction: column;
    color: #ef4444;
    font-size: 1.5rem;
    font-weight: bold;
}
</style>
<div id="protected-overlay">
    <span style="font-size: 3rem; margin-bottom: 1rem;">🔒</span>
    <span>Security Guard: Screen Protection Active</span>
    <span style="font-size: 0.9rem; color: #475569; margin-top: 0.5rem;">Please refocus the tab to view content</span>
</div>
"""

CUSTOM_JS = """
<script>
// Prevent right click / context menu
document.addEventListener('contextmenu', event => event.preventDefault());

// Prevent copy, cut, paste
document.addEventListener('copy', event => event.preventDefault());
document.addEventListener('cut', event => event.preventDefault());
document.addEventListener('paste', event => event.preventDefault());

// Screen blur and protection on tab blur (losing focus)
const overlay = document.getElementById('protected-overlay');
window.addEventListener('blur', () => {
    overlay.style.display = 'flex';
    document.title = "🔒 Protected Mode";
});
window.addEventListener('focus', () => {
    overlay.style.display = 'none';
    document.title = "JustNotOnHinge Chat";
});

// Block typical screenshot hotkeys (MacOS & Windows)
document.addEventListener('keydown', (e) => {
    // PrintScreen
    if (e.key === "PrintScreen") {
        navigator.clipboard.writeText("");
        alert("Screenshots are strictly prohibited.");
        e.preventDefault();
    }
    // Command/Ctrl + Shift + 3, 4, 5
    if ((e.metaKey || e.ctrlKey) && e.shiftKey && (e.key === '3' || e.key === '4' || e.key === '5')) {
        e.preventDefault();
    }
});
</script>
"""

# Inject custom visual and protection styles
st.html(CUSTOM_STYLE)
st.html(CUSTOM_JS)


# Admin password (for simplicity and demonstration; can be configured via secrets)
try:
    ADMIN_PASSWORD = st.secrets.get("ADMIN_PASSWORD", "letjusttalk")
except Exception:
    ADMIN_PASSWORD = "letjusttalk"


# Initialize session state keys
if "room_code" not in st.session_state:
    st.session_state.room_code = None
if "username" not in st.session_state:
    st.session_state.username = None

# Query param view routing
params = st.query_params
view = params.get("view", "user")

# --- VIEWS ---

# VIEW: EXPIRED (Redirect state when room is killed)
if st.session_state.get("view") == "expired":
    st.markdown('<h1 class="gradient-title">Room Expired</h1>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">This chat has been securely terminated and all messages have been deleted forever.</p>', unsafe_allow_html=True)
    if st.button("Back to Home"):
        st.session_state.view = None
        st.query_params.clear()
        st.rerun()


# VIEW: ADMIN
elif view == "admin":
    st.markdown('<h1 class="gradient-title">Admin Console</h1>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Generate or Terminate secure ephemeral chat rooms</p>', unsafe_allow_html=True)
    
    passcode = st.text_input("Enter Admin Passcode", type="password")
    
    if passcode == ADMIN_PASSWORD:
        st.success("Authenticated")
        
        # Room Creation Column
        st.write("### Create Secure Match Room")
        if st.button("Generate Secure Room"):
            # Generate 6-character unique uppercase code
            code = secrets.token_hex(3).upper()
            try:
                if create_room(code):
                    st.session_state.new_room_code = code
                    st.balloons()
            except Exception as e:
                st.error(f"Firebase Error: {e}")
            
        if "new_room_code" in st.session_state:
            st.code(st.session_state.new_room_code, language="text")
            st.info(f"Send this Room Code to your match. Join Link: {st.context.headers.get('Host', 'localhost:8501')}?code={st.session_state.new_room_code}")
            
        st.write("---")
        
        # Room Termination Column
        st.write("### Terminate Active Room")
        kill_code = st.text_input("Enter Room Code to Kill").strip().upper()
        st.markdown('<div class="kill-btn">', unsafe_allow_html=True)
        if st.button("Kill & Wipe Room"):
            if kill_code:
                try:
                    if kill_room(kill_code):
                        st.success(f"Room {kill_code} terminated. All message history wiped!")
                        if "new_room_code" in st.session_state and st.session_state.new_room_code == kill_code:
                            del st.session_state.new_room_code
                    else:
                        st.error("Failed to terminate room. Verify the code.")
                except Exception as e:
                    st.error(f"Firebase Error: {e}")
            else:
                st.warning("Please enter a room code.")
        st.markdown('</div>', unsafe_allow_html=True)
    elif passcode:
        st.error("Invalid passcode.")


# VIEW: USER (Join or Chat)
else:
    # If not currently in a room, show the Join Form
    if not st.session_state.room_code:
        st.markdown('<h1 class="gradient-title">JustNotOnHinge</h1>', unsafe_allow_html=True)
        st.markdown('<p class="subtitle">Secure, ephemeral chat. No history kept after room closure.</p>', unsafe_allow_html=True)
        
        # Pre-fill code from URL if present (e.g. ?code=ABCDEF)
        url_code = params.get("code", "").strip().upper()
        
        join_name = st.text_input("Your Name", max_chars=15).strip()
        join_code = st.text_input("Room Code", value=url_code, max_chars=10).strip().upper()
        
        if st.button("Join Secure Chat"):
            if not join_name or not join_code:
                st.error("Both Name and Room Code are required.")
            else:
                try:
                    # Validate room
                    if not check_room_valid(join_code):
                        st.error("Room Code is invalid, expired, or inactive.")
                    else:
                        # Attempt to join (check duplicates / capacity)
                        if join_room(join_code, join_name):
                            st.session_state.room_code = join_code
                            st.session_state.username = join_name
                            st.success("Joined Room!")
                            st.rerun()
                        else:
                            st.error("Unable to join. Room is either full (max 2 participants) or a user with your name is already active.")
                except Exception as e:
                    st.error(f"Firebase Error: {e}")


    # VIEW: CHAT ROOM (Active chat session)
    else:
        room_code = st.session_state.room_code
        username = st.session_state.username
        
        col1, col2 = st.columns([3, 1], vertical_alignment="center")
        with col1:
            st.markdown(f'<h2 style="margin: 0; display: inline-flex; align-items: center;"><span class="room-code-text">Room: {room_code}</span><span class="sync-status">● LIVE SECURE</span></h2>', unsafe_allow_html=True)
            st.markdown(f'<p style="color: #64748b; font-size: 0.85rem; margin-top: 0.25rem; margin-bottom: 0;">Logged in as: <b>{username}</b></p>', unsafe_allow_html=True)
        with col2:
            st.markdown('<div class="leave-btn">', unsafe_allow_html=True)
            if st.button("Leave Chat"):
                st.session_state.room_code = None
                st.session_state.username = None
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)


        # st.fragment to fetch messages and handle active status checks every 1.5s
        @st.fragment(run_every=1.5)
        def show_chat_stream():
            # Real-time check if room was killed
            if not is_room_active(room_code):
                st.session_state.room_code = None
                st.session_state.username = None
                st.session_state.view = "expired"
                st.rerun()
                
            messages = get_messages(room_code)
            
            # Message container
            msg_html = '<div class="chat-container">'
            for m in messages:
                is_self = m.get('sender') == username
                bubble_class = "chat-bubble-self" if is_self else "chat-bubble-other"
                meta_class = "sender-meta-self" if is_self else ""
                
                t_val = m.get('timestamp', time.time())
                time_str = time.strftime('%H:%M', time.localtime(t_val))
                
                msg_html += f'<div style="display: flex; flex-direction: column; width: 100%; margin-bottom: 0.5rem;"><div class="sender-meta {meta_class}">{m.get("sender")} • {time_str}</div><div class="{bubble_class}">{m.get("text")}</div></div>'
            msg_html += '</div>'
            
            # Append automatic scroll script
            msg_html += '<script>var chatBox = document.querySelector(".chat-container") || window.parent.document.querySelector(".chat-container"); if (chatBox) { chatBox.scrollTop = chatBox.scrollHeight; }</script>'
            
            st.html(msg_html)


        show_chat_stream()

        # Message sending form (outside fragment to avoid resetting input cursor/focus issues during poll)
        with st.form("send_form", clear_on_submit=True):
            input_text = st.text_input("Type a message...", placeholder="Keep it ephemeral...")
            submit_btn = st.form_submit_button("Send")
            if submit_btn and input_text.strip():
                send_message(room_code, username, input_text.strip())
                st.rerun()

