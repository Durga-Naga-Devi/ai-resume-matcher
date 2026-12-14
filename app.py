import re
import json
import html
import hashlib
import secrets

import streamlit as st
from pypdf import PdfReader
from google import genai
from google.genai import errors
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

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
- They are sent to Google's Gemini AI service to generate the analysis and are not saved in our database.

**Where data is stored**
- Account details are stored in MongoDB Atlas.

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
def get_users():
    client = MongoClient(st.secrets["MONGO_URI"])
    return client["resume_matcher"]["users"]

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

def email_logout():
    st.session_state.pop("user_name", None)
    st.session_state.pop("user_id", None)

# =========================================================
# 4. LOGIN PAGE (shown first)
# =========================================================
WELCOME_PANEL = """
<div class="welcome-title">Welcome! 👋</div>
<div class="welcome-text">Upload your resume, paste a job description,<br>and get an AI match score in seconds.</div>
<div class="welcome-points">✔ Instant match score<br>✔ Missing skills<br>✔ Resume improvement tips</div>
"""

google_user = st.user.is_logged_in
email_user = "user_name" in st.session_state

if not google_user and not email_user:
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

with st.sidebar:
    st.markdown(f'<div class="avatar">{html.escape(first_name[0].upper())}</div>', unsafe_allow_html=True)
    st.markdown(f"**{full_name}**")
    st.caption(detail)
    if google_user:
        st.button("Log out", on_click=st.logout)
    else:
        st.button("Log out", on_click=email_logout)

st.markdown(f"""
<div class="welcome">
<h2>Welcome, {html.escape(first_name)} 👋</h2>
<p>Upload your resume and paste a job description to see how well you match.</p>
</div>
""", unsafe_allow_html=True)

# =========================================================
# 6. AI REPORT (Gemini returns JSON, we show it as cards)
# =========================================================
AI_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-2.5-flash"]

def run_ai_analysis(resume_text, job_text):
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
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
    for model_name in AI_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            return json.loads(response.text)
        except (errors.APIError, json.JSONDecodeError):
            continue
    return None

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

def show_report(report):
    try:
        score = int(float(str(report.get("score", 0)).replace("%", "")))
    except ValueError:
        score = 0
    score = max(0, min(100, score))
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
# 7. MAIN APP: upload resume + paste job + analyse
# =========================================================
ALL_SKILLS = ["python", "sql", "mysql", "mongodb", "react", "node", "express",
              "html", "css", "javascript", "typescript", "git", "docker", "aws",
              "django", "flask", "pandas", "machine learning", "nlp"]

def read_pdf(file):
    reader = PdfReader(file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text

col1, col2 = st.columns(2)

with col1:
    st.subheader("📤 Your resume")
    resume_file = st.file_uploader("Upload your resume (PDF)", type="pdf")
    resume_text = read_pdf(resume_file) if resume_file else ""
    if resume_text:
        st.success(f"Resume loaded: {len(resume_text.split())} words")

with col2:
    st.subheader("📋 Job description")
    job_text = st.text_area("Paste the job description", height=250)

if st.button("✨ Analyse match"):
    if not resume_text or not job_text:
        st.warning("Please upload your resume and paste a job description first.")
    else:
        ai_tab, quick_tab = st.tabs(["🤖 AI report", "🔍 Keyword match"])

        with ai_tab:
            with st.spinner("AI is reading your resume..."):
                report = run_ai_analysis(resume_text, job_text)
            if report:
                show_report(report)
            else:
                st.error("The AI service is busy right now. Please try again in a minute.")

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
