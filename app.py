import re
import base64
import io
import json
import html
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import quote_plus

import streamlit as st
from pypdf import PdfReader
from google import genai
from google.genai import errors
import requests
from pymongo import MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError, PyMongoError

st.set_page_config(page_title="CVMatch AI", page_icon="📄", layout="wide")

# =========================================================
# 1. DESIGN (CSS)
# =========================================================
st.markdown("""
<style>
/* Design idea: a resume on the recruiter's desk. Deep "ink" indigo, ruled paper,
   and a yellow highlighter that marks what matters: matched skills, the open tab, keyboard focus. */
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=Figtree:wght@400;500;600;700&display=swap');

:root {
  --ink: #1F1B4D; --indigo: #4F46E5; --indigo-soft: #EEF0FF; --marker: #FACC15; --marker-soft: #FEF08A;
  --paper: #F6F7FB; --line: #E4E6F0; --muted: #5B6178; --coral: #E11D48; --mint: #047857;
}
[data-testid="stToolbar"] {display: none;}
header[data-testid="stHeader"] {background: transparent;}
/* Background: soft colour clouds that drift slowly, with faint graph paper on top (like a modern landing page) */
.stApp {color: var(--ink); background: #F4F5FF;}
.stApp::before {
  content: ""; position: fixed; inset: -12%; z-index: 0; pointer-events: none; filter: blur(40px);
  background:
    radial-gradient(38vw 38vw at 10% 12%, rgba(99, 102, 241, 0.45), transparent 62%),
    radial-gradient(30vw 30vw at 88% 14%, rgba(236, 72, 153, 0.28), transparent 62%),
    radial-gradient(42vw 42vw at 86% 92%, rgba(250, 204, 21, 0.40), transparent 62%),
    radial-gradient(34vw 34vw at 8% 88%, rgba(20, 184, 166, 0.25), transparent 62%);
  animation: drift 26s ease-in-out infinite alternate;
}
.stApp::after {
  content: ""; position: fixed; inset: 0; z-index: 0; pointer-events: none;
  background:
    linear-gradient(rgba(31, 27, 77, 0.055) 1px, transparent 1px) 0 0 / 32px 32px,
    linear-gradient(90deg, rgba(31, 27, 77, 0.055) 1px, transparent 1px) 0 0 / 32px 32px;
  -webkit-mask-image: radial-gradient(ellipse at 50% 30%, #000 30%, transparent 85%);
          mask-image: radial-gradient(ellipse at 50% 30%, #000 30%, transparent 85%);
}
@keyframes drift {from {transform: translate3d(0, 0, 0) scale(1);} to {transform: translate3d(-4%, 3%, 0) scale(1.1);}}
[data-testid="stAppViewContainer"] {position: relative; z-index: 1; background: transparent;}
.block-container {padding-top: 2.2rem !important;}

/* Site header: logo, menu and account in one frosted-glass bar */
.st-key-site_header {background: rgba(255, 255, 255, 0.72);
  -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); border: 1px solid rgba(255, 255, 255, 0.9);
  border-radius: 20px; padding: 0.7rem 1.1rem 0.4rem; margin-bottom: 1.2rem;
  box-shadow: 0 10px 30px rgba(31, 27, 77, 0.10);}
.brand {font-family: 'Bricolage Grotesque', 'Figtree', sans-serif; font-weight: 800; font-size: 1.5rem; color: var(--ink);
        letter-spacing: -0.02em; white-space: nowrap;}
.brand span {background: linear-gradient(transparent 70%, var(--marker) 70%, var(--marker) 90%, transparent 90%);}
.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button, .stApp td {
  font-family: 'Figtree', system-ui, sans-serif;}
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .site-title, .welcome-title, .gauge-score, .history-score,
.q-text, .week-focus, .job-title, .history-title, [data-testid="stMetricValue"] {
  font-family: 'Bricolage Grotesque', 'Figtree', sans-serif; letter-spacing: -0.015em; color: var(--ink);}
*:focus-visible {outline: 3px solid var(--marker) !important; outline-offset: 2px;}
@media (prefers-reduced-motion: reduce) {* {transition: none !important;} .stApp::before {animation: none;}}

/* ---------- Ruled paper: the one bold surface (login panel + welcome banner) ---------- */
.st-key-welcome_side, .welcome {
  background:
    linear-gradient(90deg, transparent 2.1rem, rgba(251, 113, 133, 0.55) 2.1rem,
                    rgba(251, 113, 133, 0.55) calc(2.1rem + 2px), transparent calc(2.1rem + 2px)),
    repeating-linear-gradient(180deg, transparent 0 29px, rgba(255, 255, 255, 0.07) 29px 30px),
    linear-gradient(140deg, #1F1B4D 0%, #2E2A78 55%, #4338CA 100%);
}
.welcome-title, .welcome h2 {
  display: inline; color: #FFFFFF !important; padding: 0 0.15em;
  background: linear-gradient(transparent 74%, var(--marker) 74%, var(--marker) 90%, transparent 90%);
}

/* ---------- Login page ---------- */
.site-title {text-align: center; font-size: 2.6rem; font-weight: 800; margin: 0.5rem 0 0.1rem;}
.site-sub {text-align: center; color: var(--muted); font-size: 1.05rem; margin-bottom: 1.8rem;}
.st-key-auth_card {background: #FFFFFF; border-radius: 22px; padding: 0.6rem; border: 1px solid var(--line);
                   box-shadow: 0 30px 70px rgba(31, 27, 77, 0.12);}
.st-key-form_side {padding: 1.5rem 1.8rem;}
.st-key-welcome_side {min-height: 520px; border-radius: 16px; padding: 2rem 2rem 2rem 3.4rem;
                      display: flex; flex-direction: column; justify-content: center;}
.welcome-title {font-size: 2.3rem; font-weight: 800;}
.welcome-text {color: #E0E7FF; font-size: 1.05rem; margin-top: 1.1rem; line-height: 1.6; max-width: 34ch;}
.welcome-points {color: #FFFFFF; font-weight: 600; margin-top: 1.4rem; line-height: 2.1;}

/* ---------- Inputs ---------- */
[data-testid="stForm"] {border: none; padding: 0;}
[data-testid="stWidgetLabel"] p {font-size: 0.9rem; font-weight: 700; color: var(--ink);}
[data-baseweb="input"], [data-baseweb="textarea"] {border-radius: 12px !important; background: #FFFFFF !important;
                       border: 1px solid var(--line) !important;}
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea {background: transparent !important;}
[data-testid="stFileUploaderDropzone"] {background: var(--indigo-soft); border: 2px dashed #A5B4FC; border-radius: 14px;}

/* ---------- Buttons: a solid key that presses down ---------- */
.stButton button, [data-testid="stFormSubmitButton"] button {
  width: 100%; border: none; border-radius: 12px; padding: 0.7rem 1.1rem; font-weight: 700; color: #FFFFFF;
  background: var(--indigo); box-shadow: 0 3px 0 #312E81; transition: transform 0.08s, box-shadow 0.08s, background 0.15s;
}
.stButton button:hover, [data-testid="stFormSubmitButton"] button:hover {color: #FFFFFF; background: #4338CA;}
.stButton button:active, [data-testid="stFormSubmitButton"] button:active {transform: translateY(2px); box-shadow: 0 1px 0 #312E81;}
.st-key-google_btn button {background: #FFFFFF !important; color: var(--ink) !important;
                           border: 1px solid #CBD5E1 !important; box-shadow: none !important;}
.st-key-demo_btn button {background: var(--marker-soft) !important; color: var(--ink) !important; font-weight: 700 !important;
                         border: 1px solid var(--marker) !important; box-shadow: 0 3px 0 #CA8A04 !important; margin-top: 0.6rem;}
.st-key-forget_resume button {background: #FFFFFF !important; color: var(--muted) !important; box-shadow: none !important;
                              border: 1px solid #CBD5E1 !important; padding: 0.2rem 0.9rem !important; font-size: 0.85rem !important;}
.st-key-logout_btn button {white-space: nowrap;}
.st-key-logout_btn button, .st-key-view_history_btn button, .st-key-add_tracker_btn button {
  background: #FFFFFF !important; color: var(--indigo) !important; border: 1px solid #C7D2FE !important; box-shadow: none !important;}
.divider {text-align: center; color: #94A3B8; font-size: 0.85rem; margin: 0.8rem 0;}
.small-note {text-align: center; color: #94A3B8; font-size: 0.85rem; margin-top: 1rem;}
.small-note a {color: var(--indigo);}
.st-key-cookie_js {display: none;}

/* ---------- Menu and tabs ---------- */
[data-testid="stButtonGroup"] button {border-radius: 999px !important; border: 1px solid var(--line) !important;
                                      background: #FFFFFF !important; margin: 0 0.25rem 0.35rem 0 !important; box-shadow: none !important;}
[data-testid="stButtonGroup"] button[kind$="Active"], [data-testid="stButtonGroup"] button[aria-checked="true"] {
  background: var(--ink) !important; border-color: var(--ink) !important;}
[data-testid="stButtonGroup"] button[kind$="Active"] p, [data-testid="stButtonGroup"] button[aria-checked="true"] p {color: #FFFFFF !important;}
.stTabs [data-baseweb="tab"] p {font-size: 1.05rem; font-weight: 700;}
.stTabs [aria-selected="true"] p {color: var(--ink) !important;}
.stTabs [data-baseweb="tab-highlight"] {background-color: var(--marker) !important; height: 4px !important; border-radius: 4px;}

/* ---------- Welcome banner and top bar ---------- */
.welcome {padding: 1.9rem 2rem 1.9rem 3.4rem; border-radius: 18px; margin-bottom: 1.5rem;}
.welcome h2 {margin: 0; font-size: 2.1rem; font-weight: 800;}
.welcome p {color: #E0E7FF; margin: 0.9rem 0 0 0;}
.avatar, .avatar-sm {border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 800;
                     color: var(--marker); background: var(--ink); flex-shrink: 0;}
.avatar {width: 60px; height: 60px; font-size: 1.6rem; margin-bottom: 0.6rem;}
.avatar-sm {width: 38px; height: 38px; box-shadow: 0 0 0 3px var(--marker-soft);}
.avatar-img {object-fit: cover; background: #FFFFFF;}
.avatar-pick {width: 64px; height: 64px; border-radius: 50%; display: block; margin: 0.2rem auto 0.35rem; background: var(--indigo-soft);
              box-shadow: 0 0 0 3px #FFFFFF, 0 4px 12px rgba(31, 27, 77, 0.12);}
[class*="st-key-pick_"] button {width: 100% !important; padding: 0.15rem 0.4rem !important; font-size: 0.8rem !important; background: #FFFFFF !important;
                                color: var(--indigo) !important; border: 1px solid #C7D2FE !important; box-shadow: none !important;}
.st-key-more_avatars button, .st-key-reset_avatar button {background: #FFFFFF !important; color: var(--indigo) !important;
                                border: 1px solid #C7D2FE !important; box-shadow: none !important;}
.avatar-emoji {background: var(--marker-soft) !important; color: var(--ink) !important; font-weight: 400;}
.avatar-sm.avatar-emoji {font-size: 1.25rem;}
.avatar.avatar-emoji {font-size: 2rem;}
.profile-head {display: flex; flex-direction: column; align-items: center; text-align: center; margin-bottom: 0.4rem;}
.profile-head .avatar {width: 76px; height: 76px; font-size: 2rem; margin-bottom: 0.5rem; box-shadow: 0 0 0 4px var(--marker-soft);}
.profile-head small {color: var(--muted);}
[data-testid="stPopover"] button {background: #FFFFFF; color: var(--indigo); border: 1px solid #C7D2FE; border-radius: 12px;
                                  font-weight: 700; white-space: nowrap;}
.user-chip {display: flex; align-items: center; gap: 0.6rem; justify-content: flex-end; font-size: 0.9rem; line-height: 1.25;}
.user-chip small {color: var(--muted);}

/* ---------- Cards ---------- */
.report-card, .history-card, .job-card, .week-card {background: #FFFFFF; border: 1px solid var(--line);
  box-shadow: 0 1px 2px rgba(31, 27, 77, 0.04), 0 10px 24px rgba(31, 27, 77, 0.05);}
.report-card {border-radius: 16px; padding: 1.2rem 1.4rem; margin-bottom: 1rem;}
.report-card h4 {margin: 0 0 0.7rem 0; font-size: 1.1rem;}
[data-testid="stMetric"] {background: #FFFFFF; border: 1px solid var(--line); border-radius: 14px; padding: 0.8rem 1rem;}
[data-testid="stMetricValue"] {font-weight: 800;}
[data-testid="stExpander"] details {background: #FFFFFF; border: 1px solid var(--line) !important; border-radius: 12px;}
[data-testid="stChatMessage"] {background: #FFFFFF; border: 1px solid var(--line); border-radius: 14px;}

/* ---------- AI report ---------- */
.gauge {width: 176px; height: 176px; border-radius: 50%; margin: 0 auto; display: flex; align-items: center; justify-content: center;}
.gauge-inner {width: 134px; height: 134px; border-radius: 50%; background: #FFFFFF; box-shadow: inset 0 0 0 1px var(--line);
              display: flex; flex-direction: column; align-items: center; justify-content: center;}
.gauge-score {font-size: 2.7rem; font-weight: 800; line-height: 1;}
.gauge-label {font-size: 0.85rem; color: var(--muted); margin-top: 0.3rem;}
.verdict {text-align: center; font-weight: 700; margin-top: 0.8rem; font-size: 1.1rem;}
.chip {display: inline-block; padding: 0.3rem 0.7rem; margin: 0.2rem; font-size: 0.88rem; font-weight: 600;}
.chip-have {color: var(--ink); border-radius: 3px;
            background: linear-gradient(100deg, transparent 2%, var(--marker-soft) 4%, var(--marker) 96%, transparent 98%);}
.chip-miss {color: var(--coral); background: #FFFFFF; border: 1px dashed #FB7185; border-radius: 999px;}
.point-tip {padding: 0.6rem 0.8rem; border-left: 4px solid var(--indigo); background: var(--indigo-soft);
            border-radius: 8px; margin-bottom: 0.5rem; color: var(--ink);}
.point-good {padding: 0.6rem 0.8rem; border-left: 4px solid #10B981; background: #ECFDF5;
             border-radius: 8px; margin-bottom: 0.5rem; color: var(--ink);}

/* ---------- Interview prep ---------- */
.q-badge {display: inline-block; color: #FFFFFF; font-size: 0.75rem; font-weight: 700;
          padding: 0.2rem 0.7rem; border-radius: 999px; margin-bottom: 0.5rem;}
.q-text {font-weight: 700; font-size: 1.1rem; margin-bottom: 0.3rem;}
.q-why {color: var(--muted); font-size: 0.9rem; margin-bottom: 0.6rem;}
.st-key-start_mock button, .st-key-end_mock button {padding: 0.5rem 1rem;}
.st-key-end_mock button {background: #FFFFFF !important; color: var(--coral) !important;
                         border: 1px solid #FECDD3 !important; box-shadow: none !important;}

/* ---------- Job tracker ---------- */
.job-card {border-radius: 14px; padding: 0.9rem 1.2rem; margin-top: 0.8rem; border-left: 6px solid var(--indigo);}
.job-top {display: flex; justify-content: space-between; align-items: center; gap: 0.6rem; flex-wrap: wrap;}
.job-title {font-weight: 700; font-size: 1.1rem;}
.job-company {color: var(--muted);}
.job-status {color: #FFFFFF; font-size: 0.78rem; font-weight: 700; padding: 0.2rem 0.7rem; border-radius: 999px;}
.job-meta {color: var(--muted); font-size: 0.86rem; margin-top: 0.3rem;}
.job-notes {color: #334155; font-size: 0.9rem; margin-top: 0.35rem;}
.job-due {font-weight: 700;}

/* ---------- Improve page ---------- */
.line-before {background: #FFF1F2; border-left: 4px solid #FB7185; padding: 0.55rem 0.8rem; border-radius: 8px;
  color: #881337; margin-bottom: 0.4rem; text-decoration: line-through; text-decoration-color: rgba(225, 29, 72, 0.35);}
.line-after {padding: 0.55rem 0.8rem; border-radius: 8px; color: var(--ink); font-weight: 600; border-left: 4px solid var(--marker);
  background: linear-gradient(100deg, #FEFCE8, #FEF9C3);}
.line-label {font-size: 0.8rem; font-weight: 700; color: var(--muted); margin: 0.3rem 0 0.2rem;}
.week-card {border-radius: 14px; padding: 1rem 1.2rem; margin-top: 0.8rem; border-top: 5px solid var(--ink);}
.week-title {font-weight: 800; color: var(--indigo); font-size: 0.85rem;}
.week-focus {font-weight: 700; font-size: 1.15rem; margin: 0.15rem 0 0.4rem;}
.week-card ul {margin: 0.2rem 0 0.4rem 1.1rem; padding: 0;}
.week-practice {background: var(--indigo-soft); border-radius: 8px; padding: 0.5rem 0.8rem; margin-top: 0.4rem; color: #3730A3;}

/* ---------- History page ---------- */
.history-card {border-radius: 14px; padding: 1rem 1.2rem 0.9rem; margin-top: 0.8rem;}
.history-top {display: flex; justify-content: space-between; align-items: center;}
.history-title {font-weight: 700; font-size: 1.05rem;}
.history-date {color: #94A3B8; font-size: 0.8rem; margin-top: 0.15rem;}
.history-score {font-size: 1.7rem; font-weight: 800;}
.bar {height: 8px; background: #E2E8F0; border-radius: 999px; margin-top: 0.7rem; overflow: hidden;}
.bar-fill {height: 100%; border-radius: 999px;}
.trend {display: flex; align-items: flex-end; gap: 10px; height: 170px; padding-top: 0.5rem;}
.trend-col {flex: 1; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; height: 100%;}
.trend-val {font-size: 0.75rem; font-weight: 700; color: var(--muted); margin-bottom: 4px;}
.trend-bar {width: 100%; max-width: 46px; border-radius: 8px 8px 0 0;}
[class*="st-key-del_"] button, [class*="st-key-deljob_"] button {background: #FFFFFF !important; color: var(--coral) !important;
  border: 1px solid #FDA4AF !important; box-shadow: none !important; width: auto !important;}
</style>
""", unsafe_allow_html=True)

# =========================================================
# 2. PRIVACY POLICY PAGE (open to everyone, no login needed)
# =========================================================
if st.query_params.get("page") == "privacy":
    st.markdown('<div class="site-title">📄 CVMatch AI</div>', unsafe_allow_html=True)
    st.markdown("""
## Privacy Policy
*Last updated: 14 December 2026*

**What we collect**
- Your name and email address or mobile number when you sign up, or when you sign in with Google.
- Passwords are never stored as plain text, only as a secure scrambled (hashed) version.

**How your resume is used**
- The resume and job description you provide are used only to create your match analysis.
- They are sent to Google's Gemini AI service to generate the analysis. The resume and job description text are not saved in our database.

**Where data is stored**
- Account details are stored in MongoDB Atlas.
- Your match results (job title, score, skills and summary) are saved so you can see your history. You can delete any of them from the "My history" page.
- Jobs you add to the Job tracker (company, role, status, dates, link and notes) are saved to your account. You can delete any of them.
- If you add a profile picture or avatar, it is saved to your account. You can remove it any time from the Profile menu.
- Cartoon avatars are drawn by DiceBear (dicebear.com), so your browser loads them from there.
- If you try the demo, anything it saves is deleted automatically after 24 hours.
- To share the free AI allowance fairly, the app counts how many AI actions demo visitors use each day. This is only a number, with nothing about who you are.
- When you sign in with email or mobile, a small login cookie keeps you signed in for 30 days. Logging out removes it.
- If you use "Find real interview experiences", the job title and company are sent to the Tavily search service.

**What we don't do**
- We do not sell or share your personal data.

**Delete your account**
- Email gembalirajitha@gmail.com and your account will be deleted.
""")
    st.markdown('<a href="/" target="_self">← Back to CVMatch AI</a>', unsafe_allow_html=True)
    st.stop()

# =========================================================
# 3. USER ACCOUNTS (stored in MongoDB Atlas)
# =========================================================
@st.cache_resource
def get_db():
    client = MongoClient(st.secrets["MONGO_URI"])
    return client["resume_matcher"]

def get_users():
    return get_db()["users"]

def get_history():
    return get_db()["analyses"]

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()

def clean_login_id(value):
    value = value.strip().lower().replace(" ", "")
    if value.startswith("+91"):
        value = value[3:]
    return value

def is_valid_login_id(value):
    is_email = re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value)
    is_mobile = re.fullmatch(r"[6-9]\d{9}", value)
    return bool(is_email or is_mobile)

def create_user(name, login_id, password):
    salt = secrets.token_hex(16)
    try:
        get_users().insert_one({
            "_id": login_id,
            "name": name,
            "salt": salt,
            "password_hash": hash_password(password, salt),
        })
        return True
    except DuplicateKeyError:
        return False

def check_user(login_id, password):
    user = get_users().find_one({"_id": login_id})
    if user and secrets.compare_digest(hash_password(password, user["salt"]), user["password_hash"]):
        return user["name"]
    return None

# ---------- Stay signed in after a page refresh (email/mobile accounts) ----------
SESSION_COOKIE = "cvmatch_session"
SESSION_DAYS = 30

@st.cache_resource
def get_sessions():
    sessions = get_db()["sessions"]
    try:
        sessions.create_index("expires_at", expireAfterSeconds=0)  # MongoDB deletes old logins by itself
    except PyMongoError:
        pass
    return sessions

def token_id(token):
    # We store only a fingerprint of the token, so a database leak can't be used to log in
    return hashlib.sha256(token.encode()).hexdigest()

def remember_login(login_id, name):
    """Save this login for 30 days. The browser keeps the token in a cookie."""
    token = secrets.token_urlsafe(32)
    try:
        get_sessions().insert_one({"_id": token_id(token), "user_id": login_id, "name": name,
                                   "expires_at": datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)})
    except PyMongoError:
        return  # signing in still works, it just won't be remembered
    st.session_state.session_token = token
    st.session_state.cookie_to_set = token

def restore_login():
    """If this browser has a saved login cookie, sign the user back in. Runs once per visit."""
    if st.session_state.get("cookie_checked"):
        return
    st.session_state.cookie_checked = True
    try:
        token = st.context.cookies.get(SESSION_COOKIE)
    except Exception:
        return
    if not isinstance(token, str) or not token:
        return
    try:
        saved = get_sessions().find_one({"_id": token_id(token)})
    except PyMongoError:
        return
    if not saved:
        return
    expires = saved["expires_at"]
    if expires.tzinfo is None:  # MongoDB gives back times without a time zone (they are UTC)
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        return
    st.session_state.user_name = saved["name"]
    st.session_state.user_id = saved["user_id"]
    st.session_state.session_token = token

def set_login_cookie(token, days):
    """Save (or, with days=0, remove) the login cookie in the browser."""
    max_age = days * 24 * 60 * 60
    with st.container(key="cookie_js"):
        st.html(f"""<script>
document.cookie = "{SESSION_COOKIE}={token}; max-age={max_age}; path=/; SameSite=Lax"
    + (location.protocol === "https:" ? "; Secure" : "");
</script>""", unsafe_allow_javascript=True)

# ---------- Demo mode: recruiters can try the app without making an account ----------
DEMO_HOURS = 24
DEMO_AI_LIMIT = 25        # AI actions per demo visit
DEMO_DAILY_LIMIT = 200    # AI actions per day for all demo visitors together (the free Gemini key allows about 500)
DEMO_RESUME = """Asha Verma (demo candidate) - asha.demo@example.com
B.Tech Computer Science, batch of 2027, CGPA 8.1
Skills: Python, SQL, MySQL, Pandas, HTML, CSS, JavaScript, React.js, Git, GitHub
Projects:
- Student Result Analyzer: Python and Pandas tool that reads class marks from Excel, finds toppers and weak subjects, and draws charts for teachers.
- Library Management System: web app with HTML, CSS, JavaScript and a MySQL database to issue and return books, with a login for librarians.
- Weather Dashboard: React.js app that shows a 5-day forecast from a public weather API.
Certifications: Python for Everybody (Coursera), SQL (Basic) certificate (HackerRank)
Achievements: Finalist, college hackathon 2025"""
DEMO_JOB_TITLE = "Python Developer (Fresher) – Demo Tech Pvt Ltd"
DEMO_JOB = """Python Developer - Fresher (2027 batch), Demo Tech Pvt Ltd, Bengaluru
You will build backend services and data tools for our product team.
Responsibilities: write clean Python code, build REST APIs, work with SQL databases, write unit tests, use Git.
Required: Python, SQL, REST APIs, Git, problem solving, good communication.
Nice to have: Django or FastAPI, Docker, cloud basics (AWS or GCP), pytest."""

def demo_fields(user_key):
    """Anything a demo user saves gets an expiry date, and MongoDB deletes it after that."""
    if str(user_key).startswith("demo-"):
        return {"demo_expires_at": datetime.now(timezone.utc) + timedelta(hours=DEMO_HOURS)}
    return {}

@st.cache_resource
def setup_demo_cleanup():
    for name in ("analyses", "applications"):
        try:
            get_db()[name].create_index("demo_expires_at", expireAfterSeconds=0)  # only documents with this date expire
        except PyMongoError:
            pass
    return True

def start_demo():
    """Sign in as a temporary demo user, with a sample resume, a sample job and a little sample data."""
    demo_id = "demo-" + secrets.token_hex(4)
    st.session_state.update({
        "user_name": "Demo User", "user_id": demo_id, "demo": True, "nav": "✨ Analyse",
        "saved_resume": {"name": "Sample resume (demo candidate)", "text": DEMO_RESUME},
        "job_title": DEMO_JOB_TITLE, "job_text": DEMO_JOB,
    })
    now = datetime.now(timezone.utc)
    today = (now + timedelta(hours=5, minutes=30)).date()
    midnight = datetime(today.year, today.month, today.day)
    expiry = demo_fields(demo_id)
    try:
        setup_demo_cleanup()
        get_history().insert_many([
            {"user": demo_id, "job_title": "Data Analyst Intern – Sample Analytics", "created_at": now - timedelta(days=6),
             "score": 54, "summary": "Good Python and SQL basics, but no dashboard or statistics projects yet.",
             "matched_skills": ["Python", "SQL", "Pandas"], "missing_skills": ["Power BI", "Statistics"], **expiry},
            {"user": demo_id, "job_title": "Junior Web Developer – Sample Web Co", "created_at": now - timedelta(days=2),
             "score": 71, "summary": "Strong match for front-end work thanks to the React and library projects.",
             "matched_skills": ["JavaScript", "React.js", "MySQL"], "missing_skills": ["Node.js"], **expiry},
        ])
        get_db()["applications"].insert_many([
            {"user": demo_id, "company": "Sample Web Co", "role": "Junior Web Developer", "status": "Interview",
             "applied_on": midnight - timedelta(days=5), "deadline": None, "link": "", "notes": "Technical round next week",
             "created_at": now, "updated_at": now, **expiry},
            {"user": demo_id, "company": "Demo Tech Pvt Ltd", "role": "Python Developer (Fresher)", "status": "To apply",
             "applied_on": None, "deadline": midnight + timedelta(days=2), "link": "", "notes": "",
             "created_at": now, "updated_at": now, **expiry},
        ])
    except PyMongoError:
        pass  # the demo still works, just without the sample history and jobs

def email_logout():
    token = st.session_state.pop("session_token", None)
    if token:
        try:
            get_sessions().delete_one({"_id": token_id(token)})
        except PyMongoError:
            pass
    st.session_state.pop("user_name", None)
    st.session_state.pop("user_id", None)
    st.session_state.pop("profile_for", None)
    st.session_state.clear_cookie = True
    if st.session_state.pop("demo", False):
        for key in ("saved_resume", "job_title", "job_text"):
            st.session_state.pop(key, None)

# =========================================================
# 4. LOGIN PAGE (shown first)
# =========================================================
WELCOME_PANEL = """
<div class="welcome-title">Welcome! 👋</div>
<div class="welcome-text">Your free AI job-search assistant. Upload your resume, paste a job description, and get ready to apply.</div>
<div class="welcome-points">✔ Match score and missing skills<br>✔ Better resume lines and a learning plan<br>✔ Real interview questions and a mock interview<br>✔ Honest cover letters<br>✔ Job tracker with deadline reminders</div>
"""

try:
    google_user = st.user.is_logged_in
    google_ready = True
except Exception:  # Google sign-in settings ([auth] in secrets) are missing: email/mobile login still works
    google_user = False
    google_ready = False
if not google_user:
    restore_login()
email_user = "user_name" in st.session_state

if not google_user and not email_user:
    if st.session_state.pop("clear_cookie", False):
        set_login_cookie("", 0)
    st.markdown('<div class="site-title">📄 CVMatch AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="site-sub">Know your match before you apply.</div>', unsafe_allow_html=True)

    _, middle, _ = st.columns([0.5, 3, 0.5])
    with middle:
        with st.container(key="auth_card"):
            form_col, welcome_col = st.columns(2, gap="small")

            with form_col:
                with st.container(key="form_side"):
                    sign_in_tab, sign_up_tab = st.tabs(["Sign In", "Sign Up"])

                    with sign_in_tab:
                        with st.form("sign_in_form"):
                            login_id = st.text_input("Email or mobile", placeholder="you@example.com or 9876543210", key="signin_id")
                            password = st.text_input("Password", type="password", placeholder="Your password", key="signin_pw")
                            sign_in = st.form_submit_button("Sign In")
                        if sign_in:
                            name = check_user(clean_login_id(login_id), password)
                            if name:
                                st.session_state.user_name = name
                                st.session_state.user_id = clean_login_id(login_id)
                                remember_login(clean_login_id(login_id), name)
                                st.rerun()
                            else:
                                st.error("Wrong email/mobile or password.")

                    with sign_up_tab:
                        with st.form("sign_up_form"):
                            new_name = st.text_input("Full name", placeholder="Your name", key="signup_name")
                            new_id = st.text_input("Email or mobile", placeholder="you@example.com or 9876543210", key="signup_id")
                            new_pass = st.text_input("Password", type="password", placeholder="At least 6 characters", key="signup_pw")
                            confirm = st.text_input("Confirm password", type="password", placeholder="Type it again", key="signup_confirm")
                            sign_up = st.form_submit_button("Create Account")
                        if sign_up:
                            new_id = clean_login_id(new_id)
                            if not new_name.strip():
                                st.error("Please enter your name.")
                            elif not is_valid_login_id(new_id):
                                st.error("Enter a valid email or 10-digit mobile number.")
                            elif len(new_pass) < 6:
                                st.error("Password must be at least 6 characters.")
                            elif new_pass != confirm:
                                st.error("Passwords don't match.")
                            elif create_user(new_name.strip(), new_id, new_pass):
                                st.success("Account created! Open the Sign In tab to log in.")
                            else:
                                st.error("An account with this email/mobile already exists.")

                    st.markdown('<div class="divider">— or —</div>', unsafe_allow_html=True)
                    if google_ready:
                        st.button("Continue with Google", on_click=st.login, key="google_btn")
                    st.button("👀 Try the demo – no sign-up needed", on_click=start_demo, key="demo_btn")
                    st.markdown('<div class="small-note">By signing in you agree to our '
                                '<a href="?page=privacy" target="_self">Privacy Policy</a>.</div>',
                                unsafe_allow_html=True)

            with welcome_col:
                with st.container(key="welcome_side"):
                    st.markdown(WELCOME_PANEL, unsafe_allow_html=True)
    st.stop()

# =========================================================
# 5. WELCOME + SIDEBAR (after login)
# =========================================================
if google_user:
    full_name = st.user.name
    detail = st.user.email
else:
    full_name = st.session_state.user_name
    detail = st.session_state.user_id

first_name = full_name.split()[0]
is_demo = st.session_state.get("demo", False) and not google_user
if "cookie_to_set" in st.session_state:
    set_login_cookie(st.session_state.pop("cookie_to_set"), SESSION_DAYS)
user_key = detail  # email (Google) or email/mobile (own account): used to find this user's history

PAGES = ["✨ Analyse", "🚀 Improve", "🎤 Interview prep", "✉️ Cover letter", "📋 Job tracker", "📊 My history"]
if "nav" not in st.session_state:
    st.session_state.nav = PAGES[0]

def go_to_history():
    st.session_state.nav = "📊 My history"

# Streamlit forgets a box's text when a page doesn't show that box. Copying the value keeps it.
for box_key in ("job_title", "job_text"):
    if box_key in st.session_state:
        st.session_state[box_key] = st.session_state[box_key]

# ---------- Profile picture ----------
AVATARS = ["👩‍💻", "🧑‍💻", "👨‍💻", "🦊", "🐼", "🐯", "🦉", "🌸", "🚀", "⭐", "🎯", "🌈"]  # older emoji avatars still show
# Cartoon and anime-style avatars drawn by DiceBear (free for non-commercial use; credits in the Profile menu and README)
DICEBEAR = "https://api.dicebear.com/9.x"
AVATAR_STYLES = {"Anime": ["adventurer", "lorelei"], "Cartoon": ["avataaars", "big-smile"]}
ALLOWED_STYLES = {style for styles in AVATAR_STYLES.values() for style in styles}
AVATAR_SEEDS = ["Asha", "Ravi", "Meera", "Kiran", "Priya", "Arjun", "Sana", "Vikram", "Diya", "Rohan", "Isha", "Kabir",
                "Neha", "Aditya", "Riya", "Farhan", "Lakshmi", "Dev", "Anjali", "Sameer", "Pooja", "Nikhil", "Zara", "Tarun",
                "Kavya", "Rahul", "Ananya", "Varun", "Nisha", "Karthik", "Tanvi", "Imran"]
AVATARS_PER_PAGE = 8
MAX_PHOTO_MB = 5

def get_profiles():
    return get_db()["profiles"]

def load_profile(user_key, is_demo):
    """The user's chosen avatar or photo (kept for this visit after the first load)."""
    if st.session_state.get("profile_for") != user_key:
        profile = {}
        if not is_demo:
            try:
                profile = get_profiles().find_one({"_id": user_key}) or {}
            except PyMongoError:
                profile = {}
        st.session_state.profile = profile
        st.session_state.profile_for = user_key
    return st.session_state.profile

def save_profile(user_key, is_demo, changes):
    st.session_state.profile = {**st.session_state.get("profile", {}), **changes}
    if is_demo:
        return True  # demo pictures only last for this visit
    try:
        get_profiles().update_one({"_id": user_key},
                                  {"$set": {**changes, "updated_at": datetime.now(timezone.utc)}}, upsert=True)
        return True
    except PyMongoError:
        return False

def photo_as_data_url(data):
    """Check the file really is a PNG, JPG or WEBP picture and turn it into text the page can show."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif data.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        mime = "image/webp"
    else:
        return None
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"

def shrink_photo(data):
    """Crop the photo to a small 160 x 160 square, so pages stay fast. Returns JPEG bytes, or None if that isn't possible."""
    try:
        from PIL import Image, ImageOps
        with Image.open(io.BytesIO(data)) as picture:
            picture = ImageOps.fit(ImageOps.exif_transpose(picture).convert("RGB"), (160, 160))
            small = io.BytesIO()
            picture.save(small, "JPEG", quality=85)
            return small.getvalue()
    except Exception:
        return None

def cartoon_url(style, seed):
    return f"{DICEBEAR}/{style}/svg?seed={seed}&backgroundColor=c7d2fe,fef08a,fbcfe8,bbf7d0,bfdbfe"

def valid_cartoon(avatar):
    return (isinstance(avatar, dict) and avatar.get("style") in ALLOWED_STYLES
            and re.fullmatch(r"[A-Za-z0-9-]{1,40}", str(avatar.get("seed", ""))) is not None)

def avatar_html(profile, size_class, first_name, google_picture=None):
    """Photo first, then the cartoon avatar, then an older emoji, then the Google photo, then the first letter of the name."""
    if (profile.get("photo") or "").startswith("data:image/"):
        return f'<img class="{size_class} avatar-img" src="{profile["photo"]}" alt="Profile picture">'
    if valid_cartoon(profile.get("avatar")):
        url = cartoon_url(profile["avatar"]["style"], profile["avatar"]["seed"])
        return f'<img class="{size_class} avatar-img" src="{url}" alt="Profile avatar">'
    if profile.get("emoji") in AVATARS:
        return f'<span class="{size_class} avatar-emoji">{profile["emoji"]}</span>'
    if google_picture and str(google_picture).startswith("https://"):
        return f'<img class="{size_class} avatar-img" src="{html.escape(google_picture, quote=True)}" alt="Profile picture">'
    return f'<span class="{size_class}">{html.escape(first_name[0].upper())}</span>'

def profile_menu(profile, google_picture):
    """The Profile button: change your picture, and log out."""
    st.markdown(f'<div class="profile-head">{avatar_html(profile, "avatar", first_name, google_picture)}'
                f'<b>{html.escape(full_name)}</b><small>{"Demo account" if is_demo else html.escape(detail)}</small></div>',
                unsafe_allow_html=True)
    st.markdown("**Choose an avatar**")
    style_name = st.segmented_control("Avatar style", list(AVATAR_STYLES), default="Anime", key="avatar_style",
                                      label_visibility="collapsed") or "Anime"
    styles = AVATAR_STYLES[style_name]
    page_no = st.session_state.get("avatar_page", 0)
    start = (page_no * AVATARS_PER_PAGE) % len(AVATAR_SEEDS)
    seeds = (AVATAR_SEEDS * 2)[start:start + AVATARS_PER_PAGE]
    for row in range(0, AVATARS_PER_PAGE, 4):
        for column, number in zip(st.columns(4), range(row, row + 4)):
            with column:
                style, seed = styles[number % len(styles)], seeds[number]
                st.markdown(f'<img class="avatar-pick" src="{cartoon_url(style, seed)}" alt="{style} avatar">',
                            unsafe_allow_html=True)
                if st.button("Pick", key=f"pick_{number}"):
                    if save_profile(user_key, is_demo, {"avatar": {"style": style, "seed": seed}, "photo": None, "emoji": None}):
                        st.rerun()
                    st.error("Couldn't save right now.")
    if st.button("🔄 Show other avatars", key="more_avatars"):
        st.session_state.avatar_page = page_no + 1
        st.rerun()
    st.caption("Avatars by DiceBear: Adventurer and Lorelei by Lisa Wischofsky, Avataaars by Pablo Stanley, "
               "Big Smile by Ashley Seo (CC BY 4.0 / CC0).")
    photo = st.file_uploader("Or upload your photo (JPG, PNG or WEBP)", type=["png", "jpg", "jpeg", "webp"],
                             key="avatar_photo", max_upload_size=MAX_PHOTO_MB)
    if st.button("💾 Save photo", key="save_avatar"):
        changes, problem = None, None
        if photo:
            data = photo.getvalue()
            if not photo_as_data_url(data):  # checks it really is a picture, not just named like one
                problem = "That file isn't a JPG, PNG or WEBP picture. Please choose a photo."
            else:
                small = shrink_photo(data)
                if small:
                    changes = {"photo": photo_as_data_url(small), "emoji": None, "avatar": None}
                elif len(data) <= 300 * 1024:  # if shrinking isn't available, small photos still work
                    changes = {"photo": photo_as_data_url(data), "emoji": None, "avatar": None}
                else:
                    problem = "Couldn't shrink that photo. Please choose a smaller one (under 300 KB)."
        else:
            problem = "Choose a photo to upload first, or click Pick under an avatar above."
        if problem:
            st.error(problem)
        elif save_profile(user_key, is_demo, changes):
            st.rerun()
        else:
            st.error("Couldn't save your picture right now. Please try again in a minute.")
    if profile.get("photo") or profile.get("emoji") or profile.get("avatar"):
        if st.button("↺ Use my initial instead", key="reset_avatar"):
            save_profile(user_key, is_demo, {"photo": None, "emoji": None, "avatar": None})
            st.rerun()
    st.divider()
    st.button("Exit demo" if is_demo else "Log out", on_click=st.logout if google_user else email_logout, key="logout_btn")

google_picture = st.user.get("picture") if google_user else None
profile = load_profile(user_key, is_demo)

# Site header: logo on the left, your picture and name, the Profile menu, then the page menu (fits small screens)
with st.container(key="site_header"):
    brand_col, user_col, profile_col = st.columns([4, 3, 2], vertical_alignment="center")
    with brand_col:
        st.markdown('<div class="brand">📄 <span>CVMatch AI</span></div>', unsafe_allow_html=True)
    with user_col:
        st.markdown(f'<div class="user-chip">{avatar_html(profile, "avatar-sm", first_name, google_picture)}'
                    f'<span><b>{html.escape(full_name)}</b><br><small>{"Demo account" if is_demo else html.escape(detail)}</small></span></div>',
                    unsafe_allow_html=True)
    with profile_col:
        with st.popover("👤 Profile", use_container_width=True):
            profile_menu(profile, google_picture)
    page = st.segmented_control("Menu", PAGES, key="nav", label_visibility="collapsed") or PAGES[0]

st.markdown(f"""
<div class="welcome">
<h2>Welcome, {html.escape(first_name)} 👋</h2>
<p>Upload your resume and paste a job description to see how well you match.</p>
</div>
""", unsafe_allow_html=True)
if is_demo:
    left = max(DEMO_AI_LIMIT - st.session_state.get("demo_ai_used", 0), 0)
    st.info("👀 **You're trying the demo** with a sample resume and job, already filled in below. Click **✨ Analyse match**, "
            "then explore the other pages. Upload your own resume any time to try it for real. Demo data is deleted after 24 hours. "
            f"**AI actions left in this demo: {left} of {DEMO_AI_LIMIT}.**")

# =========================================================
# 6. AI REPORT (Gemini returns JSON, we show it as cards)
# =========================================================
# Google's free plan gives every model its own limit:
#   Gemini 3.5 Flash-Lite and 3.1 Flash-Lite: 15 requests a minute, 500 a day each (fast, and plenty for this app)
#   Gemini 3.8 Flash: only 5 a minute and 20 a day, so it is kept as the last backup
AI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash"]

# ---------- Demo limit: demo visitors share your free AI allowance, so they get a fixed number of AI actions ----------

def demo_allows_ai():
    """True if this AI action may run. Real accounts are never limited."""
    if not st.session_state.get("demo"):
        return True
    used = st.session_state.get("demo_ai_used", 0)
    if used >= DEMO_AI_LIMIT:
        return False
    today = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")
    try:
        counter = get_db()["usage"].find_one_and_update({"_id": f"demo-{today}"}, {"$inc": {"count": 1}},
                                                        upsert=True, return_document=ReturnDocument.AFTER)
        if counter["count"] > DEMO_DAILY_LIMIT:
            return False
    except PyMongoError:
        pass  # if the counter can't be reached, the per-visit limit still applies
    st.session_state.demo_ai_used = used + 1
    return True

DEMO_LIMIT_MESSAGE = ("You've used all the AI actions in this demo. Create a free account (Sign Up on the login page) "
                      "to keep using CVMatch AI with your own resume.")

def explain_ai_error(error):
    """Turn a technical Gemini error into a message users understand."""
    if error == "DEMO_LIMIT":
        return DEMO_LIMIT_MESSAGE
    text = (error or "").upper()
    if "429" in text or "RESOURCE_EXHAUSTED" in text:
        return "Google's free AI limit has been reached. Wait a minute and try again. If it keeps happening, today's limit is used up and resets tomorrow."
    if "503" in text or "UNAVAILABLE" in text or "OVERLOADED" in text:
        return "Google's AI is very busy right now. Please try again in a minute."
    if "API_KEY" in text or "403" in text or "PERMISSION_DENIED" in text:
        return "The Gemini API key isn't working. Check GEMINI_API_KEY in the app's secrets."
    if "CONNECT" in text or "GETADDRINFO" in text or "TIMEOUT" in text or "TIMED OUT" in text:
        return "Couldn't connect to Google's AI. Check your internet connection and try again."
    return "Couldn't reach the AI right now. Please try again in a minute."

def show_ai_error(message):
    """Show a clear error, with the technical reason underneath for fixing problems."""
    reason = st.session_state.get("last_ai_error", "")
    if reason == "DEMO_LIMIT":
        st.error(DEMO_LIMIT_MESSAGE)
        return
    st.error(f"{message} {explain_ai_error(reason)}")
    if reason:
        with st.expander("Technical details (send a screenshot of this if it keeps failing)"):
            st.code(reason[:800], language=None)

def ask_ai(contents, system=None, json_mode=False, temperature=None):
    """Send a prompt (or a whole chat) to Gemini, trying the backup models if one fails.
    Returns the text, or None (the reason is kept in st.session_state.last_ai_error)."""
    if not demo_allows_ai():
        st.session_state.last_ai_error = "DEMO_LIMIT"
        return None
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"], http_options={"timeout": 45_000})
    config = {}
    if system:
        config["system_instruction"] = system
    if json_mode:
        config["response_mime_type"] = "application/json"
    if temperature is not None:
        config["temperature"] = temperature
    for model_name in AI_MODELS:
        try:
            response = client.models.generate_content(model=model_name, contents=contents, config=config)
            if response.text:
                return response.text
            st.session_state.last_ai_error = f"{model_name}: empty answer"
        except Exception as error:
            st.session_state.last_ai_error = f"{model_name}: {error}"
    return None

def run_ai_analysis(resume_text, job_text):
    prompt = f"""
You are an expert career coach and recruiter.
Compare the RESUME with the JOB DESCRIPTION.
Reply ONLY with JSON in exactly this format:
{{
  "score": <whole number from 0 to 100>,
  "summary": "<one honest sentence about the overall fit>",
  "matched_skills": ["<skill>"],
  "missing_skills": ["<skill>"],
  "strengths": ["<short point>", "<short point>"],
  "tips": ["<short specific tip>", "<tip>", "<tip>"]
}}

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_text}
"""
    return extract_json(ask_ai(prompt, json_mode=True), dict)

def clean(text):
    return html.escape(str(text)).replace("\n", " ")

def score_style(score):
    if score >= 75:
        return "#16A34A", "Strong match 🎯"
    if score >= 50:
        return "#F59E0B", "Good match 👍"
    return "#EF4444", "Needs work 🛠️"

def make_chips(items, css_class):
    if not items:
        return '<span style="color: #94A3B8;">None found</span>'
    return "".join(f'<span class="chip {css_class}">{clean(item)}</span>' for item in items)

def make_points(items, css_class):
    return "".join(f'<div class="{css_class}">{clean(item)}</div>' for item in items)

def get_score(report):
    try:
        score = int(float(str(report.get("score", 0)).replace("%", "")))
    except ValueError:
        score = 0
    return max(0, min(100, score))

def show_report(report):
    score = get_score(report)
    color, verdict = score_style(score)

    gauge_col, skills_col = st.columns([1, 2])
    with gauge_col:
        st.markdown(f"""
<div class="report-card">
<div class="gauge" style="background: conic-gradient({color} {score * 3.6}deg, #E2E8F0 0deg);">
<div class="gauge-inner">
<div class="gauge-score">{score}%</div>
<div class="gauge-label">AI match score</div>
</div>
</div>
<div class="verdict" style="color: {color};">{verdict}</div>
</div>
""", unsafe_allow_html=True)

    with skills_col:
        st.markdown(f"""
<div class="report-card">
<h4>📝 Summary</h4>
<p>{clean(report.get("summary", ""))}</p>
<h4>✅ Skills you have</h4>
{make_chips(report.get("matched_skills", []), "chip-have")}
<h4 style="margin-top: 1rem;">❌ Skills to add</h4>
{make_chips(report.get("missing_skills", []), "chip-miss")}
</div>
""", unsafe_allow_html=True)

    strengths_col, tips_col = st.columns(2)
    with strengths_col:
        st.markdown(f'<div class="report-card"><h4>💪 Your strengths</h4>{make_points(report.get("strengths", []), "point-good")}</div>', unsafe_allow_html=True)
    with tips_col:
        st.markdown(f'<div class="report-card"><h4>💡 Tips to improve</h4>{make_points(report.get("tips", []), "point-tip")}</div>', unsafe_allow_html=True)

# =========================================================
# 7. HISTORY (results saved in MongoDB, one list per user)
# =========================================================
IST = timedelta(hours=5, minutes=30)

def save_analysis(user_key, job_title, report):
    get_history().insert_one({
        "user": user_key,
        "job_title": job_title.strip() or "Untitled job",
        "created_at": datetime.now(timezone.utc),
        "score": get_score(report),
        "summary": report.get("summary", ""),
        "matched_skills": report.get("matched_skills", []),
        "missing_skills": report.get("missing_skills", []),
        **demo_fields(user_key),
    })

def load_history(user_key):
    return list(get_history().find({"user": user_key}).sort("created_at", -1).limit(50))

def show_trend(items):
    recent = list(reversed(items[:10]))
    columns = ""
    for item in recent:
        score = item.get("score", 0)
        color = score_style(score)[0]
        columns += (f'<div class="trend-col"><div class="trend-val">{score}%</div>'
                    f'<div class="trend-bar" style="height: {max(6, score * 1.3)}px; background: {color};"></div></div>')
    st.markdown(f'<div class="report-card"><h4>📈 Your last {len(recent)} scores (oldest → newest)</h4>'
                f'<div class="trend">{columns}</div></div>', unsafe_allow_html=True)

def show_history_item(item, user_key):
    score = item.get("score", 0)
    color = score_style(score)[0]
    when = (item["created_at"] + IST).strftime("%d %b %Y, %I:%M %p")
    st.markdown(f"""
<div class="history-card">
<div class="history-top">
<div><div class="history-title">{clean(item.get("job_title", "Untitled job"))}</div>
<div class="history-date">{when} IST</div></div>
<div class="history-score" style="color: {color};">{score}%</div>
</div>
<div class="bar"><div class="bar-fill" style="width: {score}%; background: {color};"></div></div>
</div>
""", unsafe_allow_html=True)
    with st.expander("See details"):
        st.markdown(f"""
<p>{clean(item.get("summary", ""))}</p>
<p><b>✅ Skills you had</b><br>{make_chips(item.get("matched_skills", []), "chip-have")}</p>
<p><b>❌ Skills to add</b><br>{make_chips(item.get("missing_skills", []), "chip-miss")}</p>
""", unsafe_allow_html=True)
        if st.button("🗑 Delete this result", key=f"del_{item['_id']}"):
            get_history().delete_one({"_id": item["_id"], "user": user_key})
            st.rerun()

def show_history_page(user_key):
    st.subheader("📊 My history")
    try:
        items = load_history(user_key)
    except PyMongoError:
        st.error("Couldn't load your history right now. Please try again in a minute.")
        return
    if not items:
        st.info("No analyses yet. Go to ✨ Analyse, run your first match, and it will appear here.")
        return

    scores = [item.get("score", 0) for item in items]
    c1, c2, c3 = st.columns(3)
    c1.metric("Analyses", len(items))
    c2.metric("Average score", f"{round(sum(scores) / len(scores))}%")
    c3.metric("Best score", f"{max(scores)}%")

    show_trend(items)
    for item in items:
        show_history_item(item, user_key)

# =========================================================
# 7b. JOB TRACKER (every job the user is applying to, saved in MongoDB)
# =========================================================
STATUSES = ["To apply", "Applied", "Assessment", "Interview", "Offer", "Rejected"]
STATUS_COLORS = {"To apply": "#64748B", "Applied": "#4F46E5", "Assessment": "#0891B2",
                 "Interview": "#D97706", "Offer": "#16A34A", "Rejected": "#DC2626"}

def get_applications():
    return get_db()["applications"]

def today_ist():
    return (datetime.now(timezone.utc) + IST).date()

def as_datetime(day):
    """MongoDB stores dates as date-and-time, so a plain date becomes midnight of that day."""
    return datetime(day.year, day.month, day.day) if day else None

def split_job_title(job_title):
    """'Python Developer – Nxtwave' -> ('Python Developer', 'Nxtwave')."""
    job_title = (job_title or "").strip()
    for separator in (" – ", " — ", " - ", " at ", " @ "):
        if separator in job_title:
            role, company = job_title.rsplit(separator, 1)
            return role.strip(), company.strip()
    return job_title, ""

def add_application(user_key, company, role, status="To apply", applied_on=None, deadline=None, link="", notes=""):
    now = datetime.now(timezone.utc)
    if status != "To apply" and not applied_on:
        applied_on = today_ist()
    get_applications().insert_one({
        "user": user_key, "company": company.strip(), "role": role.strip(), "status": status,
        "applied_on": as_datetime(applied_on), "deadline": as_datetime(deadline),
        "link": link.strip(), "notes": notes.strip(), "created_at": now, "updated_at": now,
        **demo_fields(user_key),
    })

def add_to_tracker_from_analysis(user_key, job_title):
    """Button on the Analyse page: save this job and open the tracker."""
    role, company = split_job_title(job_title)
    try:
        add_application(user_key, company, role or "Untitled job")
        st.session_state.tracker_message = f"✅ Added {role or 'this job'} to your tracker. Set its closing date below."
    except PyMongoError:
        st.session_state.tracker_message = "⚠️ Couldn't add the job right now. Please try again."
    st.session_state.nav = "📋 Job tracker"

def change_status(app_id, user_key, widget_key):
    new_status = st.session_state[widget_key]
    changes = {"status": new_status, "updated_at": datetime.now(timezone.utc)}
    try:
        saved = get_applications().find_one({"_id": app_id, "user": user_key})
        if saved and new_status != "To apply" and not saved.get("applied_on"):
            changes["applied_on"] = as_datetime(today_ist())  # first time it moves on: today is the apply date
        get_applications().update_one({"_id": app_id, "user": user_key}, {"$set": changes})
    except PyMongoError:
        st.session_state.tracker_message = "⚠️ Couldn't update the status right now. Please try again."

def delete_application(app_id, user_key):
    try:
        get_applications().delete_one({"_id": app_id, "user": user_key})
    except PyMongoError:
        st.session_state.tracker_message = "⚠️ Couldn't delete the job right now. Please try again."

def days_left(application):
    return (application["deadline"].date() - today_ist()).days

def due_text(days):
    if days < 0:
        return f"closed {-days} day{'s' if days < -1 else ''} ago"
    return {0: "closes today", 1: "closes tomorrow"}.get(days, f"closes in {days} days")

def show_application(application, user_key):
    app_id = application["_id"]
    status = application.get("status", "To apply")
    color = STATUS_COLORS.get(status, "#64748B")
    dates = []
    if application.get("applied_on"):
        dates.append("Applied " + application["applied_on"].strftime("%d %b %Y"))
    if application.get("deadline"):
        days = days_left(application)
        due = application["deadline"].strftime("%d %b %Y")
        if status == "To apply":
            urgent = "#DC2626" if days <= 3 else "#64748B"
            dates.append(f'<span class="job-due" style="color: {urgent};">Closes {due} ({due_text(days)})</span>')
        else:
            dates.append(f"Closing date {due}")
    link = application.get("link", "")
    if link.startswith(("https://", "http://")):
        dates.append(f'<a href="{html.escape(link, quote=True)}" target="_blank" rel="noopener">Job link</a>')
    notes = f'<div class="job-notes">📝 {clean(application["notes"])}</div>' if application.get("notes") else ""
    company = clean(application.get("company") or "Company not set")
    st.markdown(f"""
<div class="job-card" style="border-left-color: {color};">
<div class="job-top">
<div><div class="job-title">{clean(application.get("role", ""))}</div><div class="job-company">{company}</div></div>
<span class="job-status" style="background: {color};">{status}</span>
</div>
<div class="job-meta">{" · ".join(dates) or "No dates yet"}</div>
{notes}
</div>
""", unsafe_allow_html=True)
    status_col, delete_col = st.columns([3, 1], vertical_alignment="bottom")
    with status_col:
        widget_key = f"status_{app_id}"
        st.selectbox("Change status", STATUSES, index=STATUSES.index(status) if status in STATUSES else 0,
                     key=widget_key, on_change=change_status, args=(app_id, user_key, widget_key))
    with delete_col:
        st.button("🗑 Delete", key=f"deljob_{app_id}", on_click=delete_application, args=(app_id, user_key))

def show_tracker_page(user_key):
    st.subheader("📋 Job tracker")
    message = st.session_state.pop("tracker_message", None)
    if message:
        (st.success if message.startswith("✅") else st.warning)(message)
    try:
        applications = list(get_applications().find({"user": user_key}).limit(300))
    except PyMongoError:
        st.error("Couldn't load your job tracker right now. Please try again in a minute.")
        return

    if applications:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Jobs tracked", len(applications))
        c2.metric("Still open", sum(a.get("status") not in ("Offer", "Rejected") for a in applications))
        c3.metric("Interviews", sum(a.get("status") == "Interview" for a in applications))
        c4.metric("Offers", sum(a.get("status") == "Offer" for a in applications))

        # Reminders for jobs not applied to yet whose closing date is near
        reminders = [a for a in applications
                     if a.get("status") == "To apply" and a.get("deadline") and -2 <= days_left(a) <= 3]
        for a in sorted(reminders, key=days_left):
            who = f"{a.get('role', '')} at {a.get('company')}" if a.get("company") else a.get("role", "")
            st.warning(f"⏰ {who} {due_text(days_left(a))}. Apply before it's gone!")

    role_guess, company_guess = split_job_title(st.session_state.get("job_title", ""))
    with st.expander("➕ Add a job", expanded=not applications):
        with st.form("add_job_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            company = c1.text_input("Company *", value=company_guess)
            role = c2.text_input("Role *", value=role_guess)
            c3, c4, c5 = st.columns(3)
            status = c3.selectbox("Status", STATUSES)
            applied_on = c4.date_input("Applied on", value=None, format="DD/MM/YYYY")
            deadline = c5.date_input("Closing date", value=None, format="DD/MM/YYYY")
            link = st.text_input("Job link (optional)", placeholder="https://...")
            notes = st.text_area("Notes (optional)", height=80,
                                 placeholder="e.g. 2-year bond, online test on 20 Dec, contact: T&P office")
            if st.form_submit_button("💾 Save job"):
                if not company.strip() or not role.strip():
                    st.error("Please enter the company and the role.")
                else:
                    try:
                        add_application(user_key, company, role, status, applied_on, deadline, link, notes)
                        st.session_state.tracker_message = f"✅ Saved {role.strip()} at {company.strip()}."
                    except PyMongoError:
                        st.session_state.tracker_message = "⚠️ Couldn't save the job right now. Please try again."
                    st.rerun()

    if not applications:
        st.info("Add the jobs you're applying to. You'll see every status in one place and get reminders before closing dates.")
        return

    show = st.segmented_control("Show", ["All"] + STATUSES, default="All", key="tracker_filter") or "All"
    shown = [a for a in applications if show == "All" or a.get("status") == show]
    # Jobs still to apply for come first, soonest closing date on top; the rest by latest change
    waiting = sorted([a for a in shown if a.get("status") == "To apply" and a.get("deadline")], key=days_left)
    others = sorted([a for a in shown if a not in waiting], key=lambda a: a.get("updated_at") or a.get("created_at"), reverse=True)
    if not shown:
        st.caption(f"No jobs with the status “{show}”.")
    for application in waiting + others:
        show_application(application, user_key)

if page == "📋 Job tracker":
    show_tracker_page(user_key)
    st.stop()

if page == "📊 My history":
    show_history_page(user_key)
    st.stop()

# =========================================================
# 8. INTERVIEW PREP
#    a) Real interview experiences (Gemini + Google Search, with sources)
#    b) Questions on the candidate's own resume (with sample answers)
#    c) Mock interview chat that uses both question lists
# =========================================================
QUESTION_COLORS = {"Technical": "#4F46E5", "Project": "#0891B2", "HR": "#DB2777"}

def extract_json(text, kind=dict):
    """Find the first JSON object (kind=dict) or list (kind=list) inside an AI reply.
    Search answers can't use strict JSON mode, so they may have extra words around the JSON."""
    if not text:
        return None
    text = re.sub(r"```(?:json)?", "", text)
    decoder = json.JSONDecoder()
    for position, char in enumerate(text):
        if char in "{[":
            try:
                value = decoder.raw_decode(text[position:])[0]
            except json.JSONDecodeError:
                continue
            if isinstance(value, kind):
                return value
    return None

# ---------- Web search with Tavily (free: 1,000 credits a month, no card needed) ----------
INTERVIEW_SITES = ["ambitionbox.com", "glassdoor.co.in", "glassdoor.com", "geeksforgeeks.org", "leetcode.com",
                   "naukri.com", "indeed.com", "prepinsta.com", "reddit.com", "medium.com", "linkedin.com"]

@st.cache_data(ttl=6 * 60 * 60, show_spinner=False)
def tavily_search(query, only_interview_sites=True):
    """Search the web with Tavily. The same search within 6 hours is answered from memory (faster, saves credits).
    Raises RuntimeError with the reason if it fails (failed searches are not remembered)."""
    api_key = st.secrets.get("TAVILY_API_KEY", "")
    if not api_key:
        raise RuntimeError("NO_KEY")
    body = {"query": query, "search_depth": "basic", "max_results": 6, "chunks_per_source": 3}
    if only_interview_sites:
        body["include_domains"] = INTERVIEW_SITES
    try:
        reply = requests.post("https://api.tavily.com/search", json=body, timeout=25,
                              headers={"Authorization": f"Bearer {api_key}"})
    except requests.RequestException as error:
        raise RuntimeError(f"CONNECTION: {error}")
    if reply.status_code != 200:
        raise RuntimeError(f"{reply.status_code}: {reply.text[:300]}")
    return [r for r in reply.json().get("results", [])
            if str(r.get("url", "")).startswith(("https://", "http://")) and r.get("content")]

def explain_search_error(error):
    """Turn a technical error into a message users understand."""
    if error == "DEMO_LIMIT":
        return DEMO_LIMIT_MESSAGE
    if error == "NO_KEY":
        return "Web search isn't set up yet. Add TAVILY_API_KEY to the app's secrets."
    if error.startswith("401"):
        return "The web search key isn't valid. Check TAVILY_API_KEY in the app's secrets."
    if error.startswith(("432", "433")):
        return "This month's free web searches are used up. They reset on the 1st of next month. The other two tabs still work."
    if error.startswith("429"):
        return "Too many searches at once. Please wait a minute and try again."
    if error.startswith("CONNECTION"):
        return "Couldn't connect to the internet. Check your connection and try again."
    if error == "AI":
        return "Found results, but couldn't reach the AI to read them. Please try again in a minute."
    return "Couldn't search right now. Please try again in a minute."

def search_interview_pages(role_company):
    """Step 1: find pages where candidates shared interview experiences. Returns (pages, None) or (None, error)."""
    if not demo_allows_ai():
        return None, "DEMO_LIMIT"
    query = f"{role_company} interview experience questions rounds"
    try:
        pages = tavily_search(query)
        if not pages:  # nothing on the interview sites: try the whole web once
            pages = tavily_search(query, only_interview_sites=False)
    except RuntimeError as error:
        return None, str(error)
    return pages, None

@st.cache_data(ttl=6 * 60 * 60, show_spinner=False)
def read_interview_pages(role_company, job_text, results):
    """Step 2: the AI reads the pages and pulls out ONLY what candidates reported. Raises RuntimeError("AI") if it fails."""
    pages = "\n\n".join(f"[{number}] {page.get('title', '')}\nURL: {page['url']}\n{page['content'][:1500]}"
                        for number, page in enumerate(results, 1))
    prompt = f"""
Below are web search results about interviews for this job: "{role_company}".
Job description (for context only):
{job_text}

SEARCH RESULTS:
{pages}

Using ONLY the search results above, collect what candidates reported about this company's interviews.
Rules:
- Only include rounds, questions and tips that are actually written in the search results. Never make anything up.
- Ignore results about a different company.
- For each question, give the number of the search result it came from.
- If the results don't contain real interview reports for this company, set "found" to false and leave the lists empty.
Reply ONLY with JSON in exactly this format:
{{
  "found": true,
  "process": ["<Round 1: ...>"],
  "questions": [{{"question": "<question a candidate reported>", "round": "<round, if known>", "source": 1}}],
  "tips": ["<tip that candidates shared>"]
}}
"""
    data = extract_json(ask_ai(prompt, json_mode=True, temperature=0.1), dict)
    if not data:
        raise RuntimeError("AI")
    data["sources"] = [{"title": page.get("title") or page["url"], "uri": page["url"]} for page in results]
    return data

def show_company_insights(data):
    if not data.get("found") or not (data.get("questions") or data.get("process")):
        st.info("No reliable public interview reports were found for this company and role. "
                "Try a simpler title, like 'Python Developer fresher', or just the company name.")
    else:
        if data.get("process"):
            st.markdown(f'<div class="report-card"><h4>🧭 Interview process (as reported by candidates)</h4>'
                        f'{make_points(data["process"], "point-good")}</div>', unsafe_allow_html=True)
        for item in data.get("questions", []):
            round_name = clean(item.get("round", "")) if item.get("round") else ""
            source_link = ""
            try:
                source = data["sources"][int(item.get("source")) - 1]
                source_link = (f'<div class="q-why"><a href="{html.escape(source["uri"], quote=True)}" target="_blank" '
                               f'rel="noopener">Source: {clean(source["title"])}</a></div>')
            except (TypeError, ValueError, IndexError, KeyError):
                pass
            st.markdown(f"""
<div class="report-card">
<span class="q-badge" style="background: #16A34A;">Reported by candidates</span>
{f'<span class="q-badge" style="background: #64748B;">{round_name}</span>' if round_name else ''}
<div class="q-text">{clean(item.get("question", ""))}</div>
{source_link}
</div>
""", unsafe_allow_html=True)
        if data.get("tips"):
            st.markdown(f'<div class="report-card"><h4>💡 Tips from candidates</h4>'
                        f'{make_points(data["tips"], "point-tip")}</div>', unsafe_allow_html=True)

    if data.get("sources"):
        links = "".join(f'<div class="point-tip"><a href="{html.escape(src["uri"], quote=True)}" target="_blank" '
                        f'rel="noopener">{clean(src["title"])}</a></div>' for src in data["sources"])
        st.markdown(f'<div class="report-card"><h4>🔗 Pages we searched</h4>{links}</div>', unsafe_allow_html=True)

def generate_questions(resume_text, job_text):
    prompt = f"""
You are an experienced interviewer hiring freshers in India.
Using the RESUME and JOB DESCRIPTION, list 8 likely interview questions for this candidate:
3 Technical, 3 about the candidate's own Project work, and 2 HR.
Rules:
- Technical questions must be about skills that appear in the JOB DESCRIPTION.
- Project questions must be about projects that are actually written in the RESUME. Use their exact names. Never invent projects, tools or experience.
- Tips and sample answers must only use facts from the RESUME. If the resume lacks something the job needs, say so honestly in the tip.
- Ask questions the way Indian fresher interviews really ask them: clear and practical.
Reply ONLY with JSON in exactly this format:
[
  {{"type": "Technical", "question": "<question>", "why": "<why interviewers ask it, one line>",
    "tip": "<how THIS candidate should answer, 1-2 lines>",
    "sample_answer": "<a short first-person sample answer (3-4 sentences) using only facts from the resume>"}}
]

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_text}
"""
    text = ask_ai(prompt, json_mode=True, temperature=0.3)
    return extract_json(text, list)

def show_questions(questions):
    for number, item in enumerate(questions, 1):
        q_type = str(item.get("type", "Question"))
        color = QUESTION_COLORS.get(q_type, "#64748B")
        st.markdown(f"""
<div class="report-card">
<span class="q-badge" style="background: {color};">{clean(q_type)}</span>
<div class="q-text">Q{number}. {clean(item.get("question", ""))}</div>
<div class="q-why">Why they ask: {clean(item.get("why", ""))}</div>
<div class="point-tip">💡 {clean(item.get("tip", ""))}</div>
</div>
""", unsafe_allow_html=True)
        if item.get("sample_answer"):
            with st.expander(f"See a sample answer for Q{number}"):
                st.write(item["sample_answer"])

def build_prep_sheet(job_title, insights, questions):
    lines = ["CVMatch AI - Interview prep sheet", f"Job: {job_title or 'Not specified'}", ""]
    if insights and insights.get("found"):
        lines += ["INTERVIEW PROCESS (reported by candidates)"] + [f"- {p}" for p in insights.get("process", [])] + [""]
        lines += ["REAL QUESTIONS REPORTED BY CANDIDATES"]
        lines += [f"- {q.get('question', '')}" for q in insights.get("questions", [])] + [""]
        lines += ["TIPS FROM CANDIDATES"] + [f"- {t}" for t in insights.get("tips", [])] + [""]
    if questions:
        lines.append("QUESTIONS ON YOUR RESUME")
        for number, q in enumerate(questions, 1):
            lines += [f"Q{number}. [{q.get('type', '')}] {q.get('question', '')}",
                      f"   Tip: {q.get('tip', '')}",
                      f"   Sample answer: {q.get('sample_answer', '')}", ""]
    if insights and insights.get("sources"):
        lines += ["SOURCES"] + [f"- {src['title']}: {src['uri']}" for src in insights["sources"]]
    return "\n".join(lines)

START_MESSAGE = {"role": "user", "parts": [{"text": "Hello, I'm ready. Please start the interview."}]}

def chat_contents():
    """Turn our saved chat into the format Gemini expects (it must start with a user message)."""
    return [START_MESSAGE] + [{"role": m["role"], "parts": [{"text": m["text"]}]} for m in st.session_state.chat]

def stream_ai(contents, system):
    """Like ask_ai, but hands over the reply piece by piece while the AI is still writing it,
    so the user starts reading straight away. Tries the backup models if one fails."""
    if not demo_allows_ai():
        yield f"⚠️ {DEMO_LIMIT_MESSAGE}"
        return
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"], http_options={"timeout": 45_000})
    for model_name in AI_MODELS:
        started = False
        try:
            for chunk in client.models.generate_content_stream(model=model_name, contents=contents,
                                                               config={"system_instruction": system}):
                if chunk.text:
                    started = True
                    yield chunk.text
            if started:
                return
            st.session_state.last_ai_error = f"{model_name}: empty answer"
        except Exception as error:
            st.session_state.last_ai_error = f"{model_name}: {error}"
            if started:
                yield "\n\n⚠️ The reply was cut off. Please send your answer again."
                return
    reason = st.session_state.get("last_ai_error", "")
    yield f"⚠️ I couldn't reply just now. {explain_ai_error(reason)}\n\n*Details: {reason[:200]}*"

def mock_interview(resume_text, job_text):
    bank = [q.get("question", "") for q in (st.session_state.get("questions") or [])]
    insights = st.session_state.get("company_insights")
    if insights and insights.get("found"):
        bank += [q.get("question", "") for q in insights.get("questions", [])]
    bank_text = "\n".join(f"- {q}" for q in bank if q)

    system = f"""You are a friendly but professional interviewer for the job below.
Ask ONE question at a time, based on the job description and the candidate's resume.
After each answer, give short feedback (one thing done well, one thing to improve) and a score out of 10, then ask the next question.
Keep every reply under 120 words. After 5 questions, end the interview with an overall score out of 10 and 3 tips.

JOB DESCRIPTION:
{job_text}

CANDIDATE RESUME:
{resume_text}"""
    if bank_text:
        system += f"\n\nPrefer questions from this list (real candidate reports and questions on this resume):\n{bank_text}"

    if "chat" not in st.session_state:
        st.session_state.chat = []

    start_col, end_col = st.columns(2)
    with start_col:
        start_clicked = st.button("▶ Start new interview", key="start_mock")
    with end_col:
        end_clicked = st.button("⏹ End & get feedback", key="end_mock")

    # What the candidate is sending this time (None = nothing to send, "" = the interviewer speaks first)
    to_send = None
    if start_clicked:
        st.session_state.chat = []
        to_send = ""
    elif end_clicked and st.session_state.chat:
        to_send = "I'd like to end the interview now. Please give my overall score and feedback."

    chat_box = st.container()
    if st.session_state.chat or to_send is not None:
        answer = st.chat_input("Type your answer and press Enter", key="mock_answer")
        if answer and to_send is None:
            to_send = answer
    else:
        st.info("Click ▶ Start new interview. The AI interviewer will ask you 5 questions for this job, one at a time. "
                "Tip: generate the other two tabs first, and the interviewer will use those questions.")

    with chat_box:
        for message in st.session_state.chat:
            with st.chat_message("assistant" if message["role"] == "model" else "user"):
                st.markdown(message["text"])
        if to_send is not None:
            if to_send:
                st.session_state.chat.append({"role": "user", "text": to_send})
                with st.chat_message("user"):
                    st.markdown(to_send)
            with st.chat_message("assistant"):
                reply = st.write_stream(stream_ai(chat_contents(), system))
            st.session_state.chat.append({"role": "model", "text": reply if isinstance(reply, str) else "".join(map(str, reply))})

def show_interview_page(resume_text, job_text, job_title):
    st.subheader("🎤 Interview prep")
    if not resume_text or not job_text:
        st.info("Upload your resume and paste a job description above, and your interview prep will appear here.")
        return

    # Clear old results when the resume or job changes
    prep_id = hashlib.md5(f"{job_title}|{job_text}|{resume_text}".encode()).hexdigest()
    if st.session_state.get("prep_for") != prep_id:
        st.session_state.prep_for = prep_id
        st.session_state.questions = None
        st.session_state.company_insights = None

    real_tab, resume_tab, mock_tab = st.tabs(["🏢 Real interview experiences", "🎯 Questions on your resume", "💬 Mock interview"])

    with real_tab:
        st.caption("Searches the web for interview experiences that real candidates shared (AmbitionBox, Glassdoor, "
                   "GeeksforGeeks and more), with links to every source.")
        if not job_title.strip():
            st.warning("Type the job title and company in the 'Job title / company' box above "
                       "(for example: Software Engineer – Nxtwave) to search for real interview experiences.")
        elif st.button("🔎 Find real interview experiences", key="find_real"):
            insights = None
            with st.spinner("Step 1 of 2: Searching AmbitionBox, Glassdoor, GeeksforGeeks and more..."):
                pages, error = search_interview_pages(job_title)
            if pages == []:
                insights = {"found": False, "sources": []}
            elif pages:
                with st.spinner(f"Step 2 of 2: AI is reading {len(pages)} pages and picking out the real questions..."):
                    try:
                        insights = read_interview_pages(job_title, job_text[:1200], pages)
                    except RuntimeError as problem:
                        error = str(problem)
            st.session_state.company_insights = insights
            if error == "AI":
                show_ai_error("Found pages, but couldn't read them.")
            elif error == "DEMO_LIMIT":
                st.error(DEMO_LIMIT_MESSAGE)
            elif error:
                st.error(explain_search_error(error))
                with st.expander("Technical details (send a screenshot of this if it keeps failing)"):
                    st.code(error[:800], language=None)
        if st.session_state.get("company_insights"):
            show_company_insights(st.session_state.company_insights)

    with resume_tab:
        st.caption("AI practice questions built from your resume and this job, each with a tip and a sample answer. "
                   "Real interviews may ask different questions.")
        if st.button("✨ Generate questions on my resume", key="gen_questions"):
            with st.spinner("Preparing questions for this job (about 10 seconds)..."):
                st.session_state.questions = generate_questions(resume_text, job_text)
            if st.session_state.questions is None:
                show_ai_error("Couldn't create questions right now.")
        if st.session_state.get("questions"):
            show_questions(st.session_state.questions)

    with mock_tab:
        mock_interview(resume_text, job_text)

    if st.session_state.get("questions") or st.session_state.get("company_insights"):
        st.download_button("⬇ Download my prep sheet", key="download_prep",
                           data=build_prep_sheet(job_title, st.session_state.get("company_insights"),
                                                 st.session_state.get("questions")),
                           file_name="CVMatch_Interview_Prep.txt", mime="text/plain")

# =========================================================
# 8b. COVER LETTER
#     Written only from facts in the resume, editable, downloadable for Word
# =========================================================
TONES = {
    "Professional": "formal, polite and confident",
    "Enthusiastic": "warm and energetic, but still professional",
    "Concise": "short, direct and to the point",
}
LENGTHS = {
    "Standard (~250 words)": "220 to 280 words in 4 short paragraphs",
    "Short (~150 words)": "120 to 160 words in 3 short paragraphs",
}

def write_cover_letter(resume_text, job_text, job_title, candidate_name, tone, length, manager, extra):
    greeting = f"Dear {manager}," if manager else "Dear Hiring Manager,"
    extra_rule = f"\n- The candidate also wants to mention this: {extra}" if extra else ""
    prompt = f"""
You are an experienced career coach in India. Write a cover letter from {candidate_name} for this job:
"{job_title or 'the role in the job description'}".

Rules:
- Use ONLY facts written in the RESUME (projects, skills, education, certifications). Never invent experience, employers, numbers, grades or skills.
- Pick the 2 or 3 resume facts that best match what the JOB DESCRIPTION asks for, and show clearly how each one matches. Name projects exactly as the resume does.
- If the job needs something the resume doesn't show, don't claim it. You may say the candidate is keen to learn it.
- Tone: {TONES[tone]}. Length of the letter body: {LENGTHS[length]}.
- Plain, natural English. Don't start with "I am writing to express my interest". Avoid clichés like "passionate", "esteemed organization" and "hardworking individual".
- Start with "{greeting}" and end with "Regards," then the candidate's name, then their email and phone number if the resume has them.{extra_rule}

Reply ONLY with JSON in exactly this format:
{{
  "letter": "<the full cover letter, with a blank line between paragraphs>",
  "email_subject": "<a short subject line for applying by email>",
  "email_body": "<a 3-4 sentence email to send with the resume attached, signed with the candidate's name>",
  "facts_used": ["<each fact from the resume that the letter relies on>"]
}}

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_text}
"""
    return extract_json(ask_ai(prompt, json_mode=True, temperature=0.6), dict)

def to_rtf(text):
    """Make a simple file that Word and Google Docs can open (.rtf), without any extra library."""
    parts = []
    utf16 = text.replace("\r\n", "\n").encode("utf-16-le")
    for i in range(0, len(utf16), 2):
        code = int.from_bytes(utf16[i:i + 2], "little")
        char = chr(code) if code < 0xD800 or code > 0xDFFF else ""
        if char in ("\\", "{", "}") and char:
            parts.append("\\" + char)
        elif char == "\n":
            parts.append("\\par\n")
        elif 32 <= code < 128:
            parts.append(char)
        elif code >= 128:
            parts.append(f"\\u{code - 65536 if code > 32767 else code}?")  # RTF stores letters as signed numbers
    return "{\\rtf1\\ansi\\deff0{\\fonttbl{\\f0 Calibri;}}\\f0\\fs22\\sa120\n" + "".join(parts) + "\n}"

def show_cover_letter_page(resume_text, job_text, job_title, candidate_name):
    st.subheader("✉️ Cover letter")
    if not resume_text or not job_text:
        st.info("Upload your resume and paste a job description above, and your cover letter will appear here.")
        return

    # Clear the old letter when the resume or job changes
    letter_id = hashlib.md5(f"{job_title}|{job_text}|{resume_text}".encode()).hexdigest()
    if st.session_state.get("letter_for") != letter_id:
        st.session_state.letter_for = letter_id
        st.session_state.cover = None

    left, right = st.columns(2)
    with left:
        tone = st.segmented_control("Tone", list(TONES), default="Professional", key="cover_tone") or "Professional"
        manager = st.text_input("Hiring manager's name (optional)", placeholder="e.g. Ms. Priya Sharma", key="cover_manager")
    with right:
        length = st.radio("Length", list(LENGTHS), horizontal=True, key="cover_length")
        extra = st.text_input("Anything else to mention? (optional)",
                              placeholder="e.g. Available to join from June 2027, happy to relocate", key="cover_extra")

    label = "🔄 Write a new version" if st.session_state.get("cover") else "✍️ Write my cover letter"
    if st.button(label, key="write_cover"):
        with st.spinner("Writing your cover letter (about 10 seconds)..."):
            cover = write_cover_letter(resume_text, job_text, job_title, candidate_name,
                                       tone, length, manager.strip(), extra.strip())
        if cover and cover.get("letter"):
            st.session_state.cover = cover
            st.session_state.cover_text = cover["letter"]  # put the new letter in the edit box
            st.rerun()  # redraw the page so the button changes to "Write a new version"
        else:
            show_ai_error("Couldn't write the letter right now.")

    cover = st.session_state.get("cover")
    if not cover:
        st.caption("The letter uses only what's in your resume, so it's honest and ready to edit.")
        return

    st.caption("✏️ Edit anything below. The downloads use your edited version.")
    letter = st.text_area("Your cover letter", key="cover_text", height=430)
    file_name = (re.sub(r"[^A-Za-z0-9]+", "_", candidate_name).strip("_") or "My") + "_Cover_Letter"
    word_col, text_col = st.columns(2)
    with word_col:
        st.download_button("⬇ Download for Word (.rtf)", to_rtf(letter), file_name=f"{file_name}.rtf",
                           mime="application/rtf", key="download_cover_rtf")
    with text_col:
        st.download_button("⬇ Download as text (.txt)", letter, file_name=f"{file_name}.txt",
                           mime="text/plain", key="download_cover_txt")
    st.caption("Tip: open the .rtf file in Word or Google Docs, then save it as PDF before sending.")

    if cover.get("facts_used"):
        st.markdown(f'<div class="report-card"><h4>🔎 Check these facts are true before you send it</h4>'
                    f'{make_points(cover["facts_used"], "point-tip")}</div>', unsafe_allow_html=True)
    if cover.get("email_subject") or cover.get("email_body"):
        with st.expander("📧 Short email to send with your resume"):
            st.caption("Subject")
            st.code(str(cover.get("email_subject", "")), language=None, wrap_lines=True)
            st.caption("Email")
            st.code(str(cover.get("email_body", "")), language=None, wrap_lines=True)

# =========================================================
# 8c. IMPROVE: better resume lines + a learning plan for missing skills
# =========================================================
def improve_bullets(resume_text, job_text):
    prompt = f"""
You are an expert resume writer for Indian freshers. Improve this candidate's resume for the JOB DESCRIPTION.

1. Find up to 6 lines in the RESUME (project, experience or objective lines) that would gain the most from rewriting
   for this job. Copy each one exactly as it appears in the resume.
2. Rewrite each line:
   - Start with a strong action verb (Built, Designed, Deployed, Automated...).
   - Keep it to one line (under 30 words) and say what was built, with which tools, and the result.
   - Use keywords from the JOB DESCRIPTION only when the resume shows the candidate really has that skill.
   - Never invent facts, numbers, tools or results. If a number would help but the resume doesn't give one,
     put a placeholder in square brackets for the candidate to fill, like [number of users].
3. List up to 6 important keywords from the JOB DESCRIPTION that the resume doesn't mention at all.

Reply ONLY with JSON in exactly this format:
{{
  "lines": [{{"before": "<line exactly as in the resume>", "after": "<improved line>", "why": "<what changed, one short sentence>"}}],
  "missing_keywords": ["<keyword>"]
}}

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_text}
"""
    return extract_json(ask_ai(prompt, json_mode=True, temperature=0.4), dict)

def make_learning_plan(resume_text, job_text, weeks, hours):
    prompt = f"""
You are a friendly mentor for Indian engineering students. Compare the RESUME with the JOB DESCRIPTION,
pick the 2 to 4 most important skills the job needs that the resume doesn't show yet, and make a {weeks}-week
learning plan for someone who can study {hours} hour(s) a day.

Rules:
- Each week has one clear focus, 3 to 5 small tasks, and one hands-on practice task that ends in something
  the candidate can show (a small app, a GitHub repo, a deployed demo).
- Resources must be FREE and well known (official documentation, freeCodeCamp, Microsoft Learn, Google Cloud Skills Boost,
  AWS Skill Builder, Kaggle Learn, W3Schools, GeeksforGeeks, YouTube channels). Give only the resource's name, never a URL.
- Build on what the candidate already knows from the resume.
- End with one final mini project that uses all the new skills and fits on the resume.

Reply ONLY with JSON in exactly this format:
{{
  "skills": [{{"skill": "<skill>", "why": "<why this job needs it, one sentence>"}}],
  "weeks": [{{"week": 1, "focus": "<topic>", "tasks": ["<task>"], "practice": "<hands-on task>", "resources": ["<free resource name>"]}}],
  "final_project": "<one mini project idea, 2 sentences>"
}}

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_text}
"""
    return extract_json(ask_ai(prompt, json_mode=True, temperature=0.4), dict)

def show_improved_lines(result):
    lines = [x for x in result.get("lines", []) if x.get("before") and x.get("after")]
    if not lines:
        st.success("Your resume lines already look strong for this job. Nothing important to rewrite!")
    for number, line in enumerate(lines, 1):
        st.markdown(f"""
<div class="report-card">
<h4>Line {number}</h4>
<div class="line-label">BEFORE</div><div class="line-before">{clean(line["before"])}</div>
<div class="line-label">AFTER</div><div class="line-after">{clean(line["after"])}</div>
<div class="q-why">💡 {clean(line.get("why", ""))}</div>
</div>
""", unsafe_allow_html=True)
        with st.expander(f"Copy line {number}"):
            st.code(str(line["after"]), language=None, wrap_lines=True)
    if result.get("missing_keywords"):
        st.markdown(f'<div class="report-card"><h4>🔑 Job keywords missing from your resume</h4>'
                    f'{make_chips(result["missing_keywords"], "chip-miss")}'
                    f'<div class="q-why" style="margin-top: 0.5rem;">Add a keyword only if you really have that skill. '
                    f'If not, the 📚 Learning plan tab can help you learn it.</div></div>', unsafe_allow_html=True)
    if lines:
        text = "\n\n".join(f"BEFORE: {x['before']}\nAFTER:  {x['after']}" for x in lines)
        st.download_button("⬇ Download all improved lines", text, file_name="Improved_Resume_Lines.txt",
                           mime="text/plain", key="download_lines")
    st.caption("Words in [square brackets] are for you to fill in with your real numbers, or delete.")

def search_link(text):
    return "https://www.youtube.com/results?search_query=" + quote_plus(text)

def show_learning_plan(plan):
    skills = plan.get("skills", [])
    if skills:
        items = "".join(f'<div class="point-tip"><b>{clean(x.get("skill", ""))}</b>: {clean(x.get("why", ""))}</div>' for x in skills)
        st.markdown(f'<div class="report-card"><h4>🎯 Skills to learn for this job</h4>{items}</div>', unsafe_allow_html=True)
    for week in plan.get("weeks", []):
        tasks = "".join(f"<li>{clean(task)}</li>" for task in week.get("tasks", []))
        resources = " · ".join(
            f'<a href="{html.escape(search_link(name), quote=True)}" target="_blank" rel="noopener">{clean(name)}</a>'
            for name in week.get("resources", []) if name)
        st.markdown(f"""
<div class="week-card">
<div class="week-title">WEEK {clean(week.get("week", ""))}</div>
<div class="week-focus">{clean(week.get("focus", ""))}</div>
<ul>{tasks}</ul>
<div class="week-practice">🛠️ <b>Practice:</b> {clean(week.get("practice", ""))}</div>
{f'<div class="q-why" style="margin-top: 0.5rem;">📺 Free resources: {resources}</div>' if resources else ''}
</div>
""", unsafe_allow_html=True)
    if plan.get("final_project"):
        st.markdown(f'<div class="report-card"><h4>🏁 Final mini project (add it to your resume!)</h4>'
                    f'<div class="point-good">{clean(plan["final_project"])}</div></div>', unsafe_allow_html=True)
    st.caption("Resource links open a YouTube search for that course, so you always land on current videos.")
    lines = ["CVMatch AI - Learning plan", ""]
    lines += [f"Skill: {x.get('skill', '')} - {x.get('why', '')}" for x in skills] + [""]
    for week in plan.get("weeks", []):
        lines.append(f"WEEK {week.get('week', '')}: {week.get('focus', '')}")
        lines += [f"  [ ] {task}" for task in week.get("tasks", [])]
        lines.append(f"  Practice: {week.get('practice', '')}")
        lines.append(f"  Free resources: {', '.join(week.get('resources', []))}")
        lines.append("")
    lines.append(f"Final project: {plan.get('final_project', '')}")
    st.download_button("⬇ Download my learning plan", "\n".join(lines), file_name="Learning_Plan.txt",
                       mime="text/plain", key="download_plan")

def show_improve_page(resume_text, job_text):
    st.subheader("🚀 Improve")
    if not resume_text or not job_text:
        st.info("Upload your resume and paste a job description above. Then you can improve your resume lines "
                "and get a learning plan for the skills this job needs.")
        return

    # Clear old results when the resume or job changes
    improve_id = hashlib.md5(f"{job_text}|{resume_text}".encode()).hexdigest()
    if st.session_state.get("improve_for") != improve_id:
        st.session_state.improve_for = improve_id
        st.session_state.improved_lines = None
        st.session_state.learning_plan = None

    lines_tab, plan_tab = st.tabs(["✍️ Improve my resume lines", "📚 Learning plan"])

    with lines_tab:
        st.caption("Rewrites your weakest resume lines for this job, using only facts already in your resume.")
        if st.button("✍️ Improve my lines", key="improve_lines_btn"):
            with st.spinner("Reading your resume and rewriting lines..."):
                result = improve_bullets(resume_text, job_text)
            if result:
                st.session_state.improved_lines = result
            else:
                show_ai_error("Couldn't improve your lines right now.")
        if st.session_state.get("improved_lines"):
            show_improved_lines(st.session_state.improved_lines)

    with plan_tab:
        st.caption("A step-by-step plan, with free resources, for the skills this job wants that your resume doesn't show yet.")
        weeks_col, hours_col = st.columns(2)
        with weeks_col:
            weeks = st.segmented_control("Plan length", [2, 4], default=2, key="plan_weeks",
                                         format_func=lambda n: f"{n} weeks") or 2
        with hours_col:
            hours = st.segmented_control("Time per day", [1, 2, 3], default=1, key="plan_hours",
                                         format_func=lambda n: f"{n} hour{'s' if n > 1 else ''}") or 1
        if st.button("📚 Make my learning plan", key="make_plan_btn"):
            with st.spinner("Planning your next few weeks..."):
                plan = make_learning_plan(resume_text, job_text, weeks, hours)
            if plan and plan.get("weeks"):
                st.session_state.learning_plan = plan
            else:
                show_ai_error("Couldn't make the plan right now.")
        if st.session_state.get("learning_plan"):
            show_learning_plan(st.session_state.learning_plan)

# =========================================================
# 9. MAIN APP: resume + job inputs (shared by every page except My history)
# =========================================================
ALL_SKILLS = ["python", "sql", "mysql", "mongodb", "react", "node", "express",
              "html", "css", "javascript", "typescript", "git", "docker", "aws",
              "django", "flask", "pandas", "machine learning", "nlp"]

def read_pdf(file):
    reader = PdfReader(file)
    text = ""
    for pdf_page in reader.pages:
        text += pdf_page.extract_text() or ""
    return text

col1, col2 = st.columns(2)

with col1:
    st.subheader("📤 Your resume")
    resume_file = st.file_uploader("Upload your resume (PDF)", type="pdf", key="resume_file")
    if resume_file:
        resume_text = read_pdf(resume_file)
        st.session_state.saved_resume = {"name": resume_file.name, "text": resume_text}
    else:
        # The upload box empties when you visit My history or Job tracker, so reuse the last resume
        saved = st.session_state.get("saved_resume")
        resume_text = saved["text"] if saved else ""
        if saved:
            st.caption(f"📎 Using: {saved['name']}. Upload a PDF to change it.")
            if st.button("✖ Remove this resume", key="forget_resume"):
                st.session_state.pop("saved_resume", None)
                st.rerun()
    if resume_text:
        st.success(f"Resume loaded: {len(resume_text.split())} words")

with col2:
    st.subheader("📋 Job description")
    job_title = st.text_input("Job title and company (optional)", placeholder="e.g. Python Trainee – Nxtwave", key="job_title")
    job_text = st.text_area("Paste the job description", height=250, key="job_text")

if page == "🎤 Interview prep":
    show_interview_page(resume_text, job_text, job_title)
    st.stop()

if page == "✉️ Cover letter":
    show_cover_letter_page(resume_text, job_text, job_title, full_name)
    st.stop()

if page == "🚀 Improve":
    show_improve_page(resume_text, job_text)
    st.stop()

# ---------- Analyse page ----------
if st.button("✨ Analyse match"):
    if not resume_text or not job_text:
        st.warning("Please upload your resume and paste a job description first.")
    else:
        ai_tab, quick_tab = st.tabs(["🤖 AI report", "🔍 Keyword match"])

        with quick_tab:
            resume_lower = resume_text.lower()
            job_lower = job_text.lower()
            job_skills = [s for s in ALL_SKILLS if s in job_lower]
            matched = [s for s in job_skills if s in resume_lower]
            missing = [s for s in job_skills if s not in resume_lower]
            if job_skills:
                score = round(len(matched) / len(job_skills) * 100)
                st.metric("Keyword match", f"{score}%")
                st.progress(score / 100)
                st.success(f"You have: {', '.join(matched) or 'none'}")
                st.error(f"Missing: {', '.join(missing) or 'none'}")
            else:
                st.info("No known skills found in this job description.")

        with ai_tab:
            with st.spinner("AI is reading your resume..."):
                report = run_ai_analysis(resume_text, job_text)
            if report:
                show_report(report)
                try:
                    save_analysis(user_key, job_title, report)
                    st.caption("✅ Saved to your history")
                    history_col, tracker_col, _ = st.columns([1, 1, 2])
                    with history_col:
                        st.button("📊 View my history", on_click=go_to_history, key="view_history_btn")
                    with tracker_col:
                        st.button("📋 Add to job tracker", on_click=add_to_tracker_from_analysis,
                                  args=(user_key, job_title), key="add_tracker_btn")
                except PyMongoError:
                    st.caption("⚠️ This result couldn't be saved to your history.")
            else:
                show_ai_error("Couldn't analyse right now.")
