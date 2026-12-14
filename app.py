import re
import hashlib
import secrets

import streamlit as st
from pypdf import PdfReader
from google import genai
from google.genai import errors

from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

st.set_page_config(page_title="AI Resume Matcher", page_icon="📄", layout="wide")

# =========================================================
# 1. DESIGN (CSS)
# =========================================================
st.markdown("""
<style>
[data-testid="stToolbar"] {display: none;}
header[data-testid="stHeader"] {background: transparent;}
.stApp {background: #F4F6FB;}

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
.stTabs [data-baseweb="tab"] p {font-size: 1.15rem; font-weight: 700;}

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

.welcome {background: linear-gradient(90deg, #4F46E5, #7C3AED, #EC4899); padding: 1.8rem 2rem;
          border-radius: 20px; margin-bottom: 1.5rem; box-shadow: 0 12px 30px rgba(79, 70, 229, 0.25);}
.welcome h2 {color: #FFFFFF; margin: 0;}
.welcome p {color: #F5F3FF; margin: 0.4rem 0 0 0;}
.avatar {width: 60px; height: 60px; border-radius: 50%; display: flex; align-items: center;
         justify-content: center; font-size: 1.6rem; font-weight: 800; color: #FFFFFF;
         background: linear-gradient(135deg, #4F46E5, #EC4899); margin-bottom: 0.6rem;}
</style>
""", unsafe_allow_html=True)

WELCOME_PANEL = """
<div class="welcome-title">Welcome! 👋</div>
<div class="welcome-text">Upload your resume, paste a job description,<br>and get an AI match score in seconds.</div>
<div class="welcome-points">✔ Instant match score<br>✔ Missing skills<br>✔ Resume improvement tips</div>
"""

# =========================================================
# 2. USER ACCOUNTS (stored in MongoDB Atlas)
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
# 3. LOGIN PAGE (shown first)
# =========================================================
google_user = st.user.is_logged_in
email_user = "user_name" in st.session_state

if not google_user and not email_user:
    st.markdown('<div class="site-title">📄 AI Resume Matcher</div>', unsafe_allow_html=True)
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
                            login_id = st.text_input("EMAIL OR MOBILE", placeholder="you@example.com or 9876543210")
                            password = st.text_input("PASSWORD", type="password", placeholder="Your password")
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
                            new_name = st.text_input("FULL NAME", placeholder="Your name")
                            new_id = st.text_input("EMAIL OR MOBILE", placeholder="you@example.com or 9876543210")
                            new_pass = st.text_input("PASSWORD", type="password", placeholder="At least 6 characters")
                            confirm = st.text_input("CONFIRM PASSWORD", type="password", placeholder="Type it again")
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

            with welcome_col:
                with st.container(key="welcome_side"):
                    st.markdown(WELCOME_PANEL, unsafe_allow_html=True)
    st.stop()

# =========================================================
# 4. WELCOME + SIDEBAR (after login)
# =========================================================
if google_user:
    full_name = st.user.name
    detail = st.user.email
else:
    full_name = st.session_state.user_name
    detail = st.session_state.user_id

first_name = full_name.split()[0]

with st.sidebar:
    st.markdown(f'<div class="avatar">{first_name[0].upper()}</div>', unsafe_allow_html=True)
    st.markdown(f"**{full_name}**")
    st.caption(detail)
    if google_user:
        st.button("Log out", on_click=st.logout)
    else:
        st.button("Log out", on_click=email_logout)

st.markdown(f"""
<div class="welcome">
<h2>Welcome, {first_name} 👋</h2>
<p>Upload your resume and paste a job description to see how well you match.</p>
</div>
""", unsafe_allow_html=True)

# ---------- PRIVACY POLICY PAGE (open to everyone) ----------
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
    st.markdown("[← Back to CVMatch AI](/)")
    st.stop()

# =========================================================
# 5. RESUME MATCHER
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
        quick_tab, ai_tab = st.tabs(["Quick match", "AI analysis"])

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
            client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
            prompt = f"""
You are a career coach. Compare this resume with this job description.
Give:
1. A match score out of 100
2. Skills the resume already has for this job
3. Important skills missing from the resume
4. 3 short, honest suggestions to improve the resume for this job

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_text}
"""
            with st.spinner("AI is reading your resume..."):
                response = client.models.generate_content(
                    model="gemini-3.8-flash",
                    contents=prompt,
                )
            st.markdown(response.text)
