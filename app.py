import re
import json
import html
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import streamlit as st
from pypdf import PdfReader
from google import genai
from google.genai import errors
import requests
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

st.set_page_config(page_title="CVMatch AI", page_icon="📄", layout="wide")

# =========================================================
# 1. DESIGN (CSS)
# =========================================================
st.markdown("""
<style>
[data-testid="stToolbar"] {display: none;}
header[data-testid="stHeader"] {background: transparent;}
.stApp {background: #F4F6FB;}

/* ---------- Login page ---------- */
.site-title {text-align: center; font-size: 2.4rem; font-weight: 800; color: #1E293B; margin: 0.5rem 0 0.2rem;}
.site-sub {text-align: center; color: #64748B; font-size: 1.05rem; margin-bottom: 1.8rem;}

.st-key-auth_card {background: #FFFFFF; border-radius: 20px; padding: 0.6rem;
                   box-shadow: 0 25px 60px rgba(15, 23, 42, 0.12);}
.st-key-form_side {padding: 1.5rem 1.8rem;}
.st-key-welcome_side {min-height: 520px; border-radius: 16px; padding: 2rem;
                      display: flex; flex-direction: column; justify-content: center; text-align: center;
                      background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 55%, #EC4899 100%);}
.welcome-title {color: #FFFFFF; font-size: 2.2rem; font-weight: 800;}
.welcome-text {color: #F5F3FF; font-size: 1.05rem; margin-top: 0.8rem; line-height: 1.6;}
.welcome-points {color: #FFFFFF; font-weight: 600; margin-top: 1.5rem; line-height: 2;}

[data-testid="stForm"] {border: none; padding: 0;}
[data-testid="stWidgetLabel"] p {font-size: 0.75rem; font-weight: 800; letter-spacing: 0.08em; color: #1E293B;}
[data-baseweb="input"] {border-radius: 999px !important; background: #F1F5F9 !important; border-color: transparent !important;}
[data-baseweb="input"] input {background: transparent !important;}
.stTabs [data-baseweb="tab"] p {font-size: 1.1rem; font-weight: 700;}

.stButton button, [data-testid="stFormSubmitButton"] button {
    width: 100%; border: none; border-radius: 999px; padding: 0.7rem 1rem;
    font-weight: 700; color: #FFFFFF;
    background: linear-gradient(90deg, #4F46E5, #EC4899);
    box-shadow: 0 8px 20px rgba(79, 70, 229, 0.25);
}
.stButton button:hover, [data-testid="stFormSubmitButton"] button:hover {color: #FFFFFF; filter: brightness(1.07);}
.st-key-google_btn button {background: #FFFFFF !important; color: #1E293B !important;
                           border: 1px solid #CBD5E1 !important; box-shadow: none !important;}
.divider {text-align: center; color: #94A3B8; font-size: 0.85rem; margin: 0.8rem 0;}
.small-note {text-align: center; color: #94A3B8; font-size: 0.85rem; margin-top: 1rem;}
.small-note a {color: #4F46E5;}
.st-key-cookie_js {display: none;}

/* ---------- After login ---------- */
.welcome {background: linear-gradient(90deg, #4F46E5, #7C3AED, #EC4899); padding: 1.8rem 2rem;
          border-radius: 20px; margin-bottom: 1.5rem; box-shadow: 0 12px 30px rgba(79, 70, 229, 0.25);}
.welcome h2 {color: #FFFFFF; margin: 0;}
.welcome p {color: #F5F3FF; margin: 0.4rem 0 0 0;}
.avatar {width: 60px; height: 60px; border-radius: 50%; display: flex; align-items: center;
         justify-content: center; font-size: 1.6rem; font-weight: 800; color: #FFFFFF;
         background: linear-gradient(135deg, #4F46E5, #EC4899); margin-bottom: 0.6rem;}

/* ---------- AI report ---------- */
.report-card {background: #FFFFFF; border-radius: 16px; padding: 1.2rem 1.4rem;
              box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08); margin-bottom: 1rem;}
.report-card h4 {margin: 0 0 0.7rem 0; color: #1E293B;}
.gauge {width: 170px; height: 170px; border-radius: 50%; margin: 0 auto;
        display: flex; align-items: center; justify-content: center;}
.gauge-inner {width: 130px; height: 130px; border-radius: 50%; background: #FFFFFF;
              display: flex; flex-direction: column; align-items: center; justify-content: center;}
.gauge-score {font-size: 2.4rem; font-weight: 800; color: #1E293B; line-height: 1;}
.gauge-label {font-size: 0.85rem; color: #64748B; margin-top: 0.3rem;}
.verdict {text-align: center; font-weight: 700; margin-top: 0.8rem; font-size: 1.1rem;}
.chip {display: inline-block; padding: 0.35rem 0.8rem; border-radius: 999px; margin: 0.2rem;
       font-size: 0.85rem; font-weight: 600;}
.chip-have {background: #DCFCE7; color: #166534;}
.chip-miss {background: #FEE2E2; color: #991B1B;}
.point-tip {padding: 0.6rem 0.8rem; border-left: 4px solid #7C3AED; background: #F5F3FF;
            border-radius: 8px; margin-bottom: 0.5rem; color: #1E293B;}
.point-good {padding: 0.6rem 0.8rem; border-left: 4px solid #16A34A; background: #F0FDF4;
             border-radius: 8px; margin-bottom: 0.5rem; color: #1E293B;}

/* ---------- Top bar ---------- */
.user-chip {display: flex; align-items: center; gap: 0.6rem; justify-content: flex-end;
            color: #1E293B; font-size: 0.9rem; line-height: 1.25;}
.user-chip small {color: #64748B;}
.avatar-sm {width: 38px; height: 38px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
            font-weight: 800; color: #FFFFFF; background: linear-gradient(135deg, #4F46E5, #EC4899); flex-shrink: 0;}
.st-key-logout_btn button, .st-key-view_history_btn button {background: #FFFFFF !important; color: #4F46E5 !important;
            border: 1px solid #C7D2FE !important; box-shadow: none !important;}

/* ---------- Interview prep ---------- */
.q-badge {display: inline-block; color: #FFFFFF; font-size: 0.75rem; font-weight: 700;
          padding: 0.2rem 0.7rem; border-radius: 999px; margin-bottom: 0.5rem;}
.q-text {font-weight: 700; color: #1E293B; font-size: 1.05rem; margin-bottom: 0.3rem;}
.q-why {color: #64748B; font-size: 0.9rem; margin-bottom: 0.6rem;}
.st-key-start_mock button, .st-key-end_mock button {padding: 0.5rem 1rem;}
.st-key-end_mock button {background: #FFFFFF !important; color: #DB2777 !important;
                         border: 1px solid #FBCFE8 !important; box-shadow: none !important;}

/* ---------- History page ---------- */
.history-card {background: #FFFFFF; border-radius: 14px; padding: 1rem 1.2rem 0.9rem;
               box-shadow: 0 6px 18px rgba(15, 23, 42, 0.07); margin-top: 0.8rem;}
.history-top {display: flex; justify-content: space-between; align-items: center;}
.history-title {font-weight: 700; color: #1E293B; font-size: 1.05rem;}
.history-date {color: #94A3B8; font-size: 0.8rem; margin-top: 0.15rem;}
.history-score {font-size: 1.6rem; font-weight: 800;}
.bar {height: 8px; background: #E2E8F0; border-radius: 999px; margin-top: 0.7rem; overflow: hidden;}
.bar-fill {height: 100%; border-radius: 999px;}
.trend {display: flex; align-items: flex-end; gap: 10px; height: 170px; padding-top: 0.5rem;}
.trend-col {flex: 1; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; height: 100%;}
.trend-val {font-size: 0.75rem; font-weight: 700; color: #475569; margin-bottom: 4px;}
.trend-bar {width: 100%; max-width: 46px; border-radius: 8px 8px 0 0;}
[class*="st-key-del_"] button {background: #FFFFFF !important; color: #DC2626 !important;
                               border: 1px solid #FCA5A5 !important; box-shadow: none !important; width: auto !important;}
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

def email_logout():
    token = st.session_state.pop("session_token", None)
    if token:
        try:
            get_sessions().delete_one({"_id": token_id(token)})
        except PyMongoError:
            pass
    st.session_state.pop("user_name", None)
    st.session_state.pop("user_id", None)
    st.session_state.clear_cookie = True

# =========================================================
# 4. LOGIN PAGE (shown first)
# =========================================================
WELCOME_PANEL = """
<div class="welcome-title">Welcome! 👋</div>
<div class="welcome-text">Upload your resume, paste a job description,<br>and get an AI match score in seconds.</div>
<div class="welcome-points">✔ Instant match score<br>✔ Missing skills<br>✔ Resume improvement tips</div>
"""

google_user = st.user.is_logged_in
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
                            login_id = st.text_input("EMAIL OR MOBILE", placeholder="you@example.com or 9876543210", key="signin_id")
                            password = st.text_input("PASSWORD", type="password", placeholder="Your password", key="signin_pw")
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
                            new_name = st.text_input("FULL NAME", placeholder="Your name", key="signup_name")
                            new_id = st.text_input("EMAIL OR MOBILE", placeholder="you@example.com or 9876543210", key="signup_id")
                            new_pass = st.text_input("PASSWORD", type="password", placeholder="At least 6 characters", key="signup_pw")
                            confirm = st.text_input("CONFIRM PASSWORD", type="password", placeholder="Type it again", key="signup_confirm")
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
                    st.button("Continue with Google", on_click=st.login, key="google_btn")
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
if "cookie_to_set" in st.session_state:
    set_login_cookie(st.session_state.pop("cookie_to_set"), SESSION_DAYS)
user_key = detail  # email (Google) or email/mobile (own account): used to find this user's history

# Top bar: menu on the left, user + log out on the right (always visible, no sidebar needed)
PAGES = ["✨ Analyse", "🎤 Interview prep", "📊 My history"]
if "nav" not in st.session_state:
    st.session_state.nav = PAGES[0]

def go_to_history():
    st.session_state.nav = "📊 My history"

nav_col, user_col, logout_col = st.columns([3, 2, 1], vertical_alignment="center")
with nav_col:
    page = st.segmented_control("Menu", PAGES, key="nav", label_visibility="collapsed") or PAGES[0]
with user_col:
    st.markdown(f'<div class="user-chip"><span class="avatar-sm">{html.escape(first_name[0].upper())}</span>'
                f'<span><b>{html.escape(full_name)}</b><br><small>{html.escape(detail)}</small></span></div>',
                unsafe_allow_html=True)
with logout_col:
    st.button("Log out", on_click=st.logout if google_user else email_logout, key="logout_btn")

st.markdown(f"""
<div class="welcome">
<h2>Welcome, {html.escape(first_name)} 👋</h2>
<p>Upload your resume and paste a job description to see how well you match.</p>
</div>
""", unsafe_allow_html=True)

# =========================================================
# 6. AI REPORT (Gemini returns JSON, we show it as cards)
# =========================================================
# Google's free plan gives every model its own limit:
#   Gemini 3.5 Flash-Lite and 3.1 Flash-Lite: 15 requests a minute, 500 a day each (fast, and plenty for this app)
#   Gemini 3.8 Flash: only 5 a minute and 20 a day, so it is kept as the last backup
AI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash"]

def explain_ai_error(error):
    """Turn a technical Gemini error into a message users understand."""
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
    st.error(f"{message} {explain_ai_error(reason)}")
    if reason:
        with st.expander("Technical details (send a screenshot of this if it keeps failing)"):
            st.code(reason[:800], language=None)

def ask_ai(contents, system=None, json_mode=False, temperature=None):
    """Send a prompt (or a whole chat) to Gemini, trying the backup models if one fails.
    Returns the text, or None (the reason is kept in st.session_state.last_ai_error)."""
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
# 9. MAIN APP: resume + job inputs (shared by Analyse and Interview prep)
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
    resume_text = read_pdf(resume_file) if resume_file else ""
    if resume_text:
        st.success(f"Resume loaded: {len(resume_text.split())} words")

with col2:
    st.subheader("📋 Job description")
    job_title = st.text_input("JOB TITLE / COMPANY (OPTIONAL)", placeholder="e.g. Python Trainee – Nxtwave", key="job_title")
    job_text = st.text_area("Paste the job description", height=250, key="job_text")

if page == "🎤 Interview prep":
    show_interview_page(resume_text, job_text, job_title)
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
                    st.button("📊 View my history", on_click=go_to_history, key="view_history_btn")
                except PyMongoError:
                    st.caption("⚠️ This result couldn't be saved to your history.")
            else:
                show_ai_error("Couldn't analyse right now.")
