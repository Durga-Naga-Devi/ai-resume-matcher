"""Automated tests for CVMatch AI.

They run the real app.py with a fake database (mongomock) and a fake Gemini AI,
so they need no internet, no API keys and cost nothing.
Run them with:  python -m pytest
"""
import json
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import mongomock
import pymongo
import pytest
import requests
import streamlit as st
from google import genai
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
RESUME = ("Durga Naga Devi. gembalirajitha@gmail.com. B.Tech CSE, Parul University. "
          "Projects: CVMatch AI (Python, Streamlit, MongoDB Atlas), AI-DE (React, Node.js). Skills: Python, SQL.")
JOB = "Cloud Web Application Engineer. Python, SQL and NoSQL databases, authentication, cloud deployment."

FAKE_SECRETS = {
    "GEMINI_API_KEY": "test-key",
    "MONGO_URI": "mongodb://test",
    "TAVILY_API_KEY": "tvly-test",
    "auth": {
        "redirect_uri": "http://localhost:8501/oauth2callback",
        "cookie_secret": "test-cookie-secret",
        "client_id": "test.apps.googleusercontent.com",
        "client_secret": "test-secret",
        "server_metadata_url": "https://accounts.google.com/.well-known/openid-configuration",
    },
}


class FakeGemini:
    """Pretends to be Gemini: picks a ready-made answer by looking at the prompt."""

    fail_with = None  # set to an error message to make every call fail

    def __init__(self, *args, **kwargs):
        self.models = self

    def generate_content(self, model, contents, config=None):
        if FakeGemini.fail_with:
            raise Exception(FakeGemini.fail_with)
        prompt = str(contents)
        if "Write a cover letter" in prompt:
            answer = {"letter": "Dear Hiring Manager,\n\nI built CVMatch AI.\n\nRegards,\nDurga Naga Devi",
                      "email_subject": "Application", "email_body": "Resume attached.",
                      "facts_used": ["Built CVMatch AI"]}
        elif "Improve this candidate's resume" in prompt:
            answer = {"lines": [{"before": "Built an app", "after": "Built CVMatch AI with Python", "why": "Clearer"}],
                      "missing_keywords": ["Docker"]}
        else:
            answer = {"score": 72, "summary": "Good fit for the role.", "matched_skills": ["Python", "SQL"],
                      "missing_skills": ["Docker"], "strengths": ["Cloud project"], "tips": ["Add numbers"]}
        return SimpleNamespace(text=json.dumps(answer))

    def generate_content_stream(self, model, contents, config=None):
        yield SimpleNamespace(text="Tell me about CVMatch AI.")


@pytest.fixture
def database(monkeypatch):
    """A fresh fake MongoDB for every test, plus the fake AI."""
    fake_db = mongomock.MongoClient()
    monkeypatch.setattr(pymongo, "MongoClient", lambda *args, **kwargs: fake_db)
    monkeypatch.setattr(genai, "Client", FakeGemini)
    monkeypatch.setattr(requests, "post", lambda *args, **kwargs: pytest.fail("No real web requests in tests"))
    FakeGemini.fail_with = None
    st.cache_resource.clear()
    st.cache_data.clear()
    yield fake_db["resume_matcher"]
    st.cache_resource.clear()


def open_app(page=None, logged_in=True, resume=RESUME):
    at = AppTest.from_file(APP, default_timeout=30)
    for key, value in FAKE_SECRETS.items():
        at.secrets[key] = value
    if logged_in:
        at.session_state["user_name"] = "Durga Naga Devi"
        at.session_state["user_id"] = "durga@test.com"
    if page:
        at.session_state["nav"] = page
    if resume:
        at.session_state["saved_resume"] = {"name": "resume.pdf", "text": resume}
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def click(at, label):
    at.button[[b.label for b in at.button].index(label)].click().run()
    assert not at.exception, [e.value for e in at.exception]


def page_text(at):
    return " ".join(m.value for m in at.markdown)


# ---------------- Login ----------------

def test_login_page_is_shown_first(database):
    at = open_app(logged_in=False)
    labels = [b.label for b in at.button]
    assert "Sign In" in labels and "Create Account" in labels
    assert "Welcome," not in page_text(at)
    # Google sign-in needs real settings, so in tests the app must hide that button instead of crashing
    assert "Continue with Google" not in labels


def test_sign_up_then_sign_in(database):
    at = open_app(logged_in=False)
    at.text_input(key="signup_name").input("Durga Naga Devi")
    at.text_input(key="signup_id").input("durga@test.com")
    at.text_input(key="signup_pw").input("secret123")
    at.text_input(key="signup_confirm").input("secret123")
    click(at, "Create Account")
    user = database["users"].find_one({"_id": "durga@test.com"})
    assert user and user["password_hash"] != "secret123"  # the password is stored as a hash, never as text

    at.text_input(key="signin_id").input("durga@test.com")
    at.text_input(key="signin_pw").input("secret123")
    click(at, "Sign In")
    assert "Welcome, Durga" in page_text(at)


def test_wrong_password_is_rejected(database):
    at = open_app(logged_in=False)
    at.text_input(key="signup_name").input("Durga")
    at.text_input(key="signup_id").input("durga@test.com")
    at.text_input(key="signup_pw").input("secret123")
    at.text_input(key="signup_confirm").input("secret123")
    click(at, "Create Account")
    at.text_input(key="signin_id").input("durga@test.com")
    at.text_input(key="signin_pw").input("not-my-password")
    click(at, "Sign In")
    assert any("Wrong" in e.value for e in at.error)
    assert "Welcome," not in page_text(at)


# ---------------- Analyse + history ----------------

def test_analysis_shows_score_and_saves_history(database):
    at = open_app("✨ Analyse")
    at.text_input(key="job_title").input("Cloud Web Application Engineer – Google")
    at.text_area(key="job_text").input(JOB)
    click(at, "✨ Analyse match")
    assert "72" in page_text(at)
    saved = database["analyses"].find_one({"user": "durga@test.com"})
    assert saved and saved["score"] == 72 and "resume" not in saved  # results saved, resume text not stored


def test_ai_errors_are_explained_to_the_user(database):
    FakeGemini.fail_with = "429 RESOURCE_EXHAUSTED"
    at = open_app("✨ Analyse")
    at.text_area(key="job_text").input(JOB)
    click(at, "✨ Analyse match")
    assert any("free AI limit" in e.value for e in at.error)


def test_text_from_users_is_escaped(database):
    at = open_app("✨ Analyse")
    at.text_input(key="job_title").input("<script>alert(1)</script>")
    at.text_area(key="job_text").input(JOB)
    click(at, "✨ Analyse match")
    history = open_app("📊 My history")
    assert "<script>" not in page_text(history) and "&lt;script&gt;" in page_text(history)


# ---------------- Job tracker ----------------

def test_job_tracker_add_and_change_status(database):
    at = open_app("📋 Job tracker", resume=None)
    fields = {t.label: t for t in at.text_input}
    fields["Company *"].input("Nxtwave")
    fields["Role *"].input("Python Trainee")
    click(at, "💾 Save job")
    job = database["applications"].find_one({"user": "durga@test.com"})
    assert job and job["status"] == "To apply"

    at.selectbox(key=f"status_{job['_id']}").set_value("Interview").run()
    job = database["applications"].find_one({"_id": job["_id"]})
    assert job["status"] == "Interview" and job["applied_on"] is not None


def test_job_tracker_needs_company_and_role(database):
    at = open_app("📋 Job tracker", resume=None)
    click(at, "💾 Save job")
    assert any("company and the role" in e.value for e in at.error)
    assert database["applications"].count_documents({}) == 0


def test_users_only_see_their_own_jobs(database):
    database["applications"].insert_one({"user": "someone@else.com", "company": "Secret Co", "role": "Engineer",
                                         "status": "Applied"})
    at = open_app("📋 Job tracker", resume=None)
    assert "Secret Co" not in page_text(at)


# ---------------- Cover letter + Improve ----------------

def test_cover_letter_is_written_and_editable(database):
    at = open_app("✉️ Cover letter")
    at.text_area(key="job_text").input(JOB).run()  # the page's buttons appear once there is a job description
    click(at, "✍️ Write my cover letter")
    assert "I built CVMatch AI" in at.text_area(key="cover_text").value
    labels = [d.proto.label for d in at.get("download_button")]
    assert "⬇ Download for Word (.rtf)" in labels


def test_improve_shows_before_and_after(database):
    at = open_app("🚀 Improve")
    at.text_area(key="job_text").input(JOB).run()  # the page's buttons appear once there is a job description
    at.button(key="improve_lines_btn").click().run()
    text = page_text(at)
    assert "Built an app" in text and "Built CVMatch AI with Python" in text and "Docker" in text


# ---------------- Interview prep ----------------

def test_mock_interview_starts(database):
    at = open_app("🎤 Interview prep")
    at.text_area(key="job_text").input(JOB).run()  # the page's buttons appear once there is a job description
    at.button(key="start_mock").click().run()
    assert at.session_state["chat"][0]["text"] == "Tell me about CVMatch AI."


# ---------------- Demo mode ----------------

def test_demo_needs_no_account_and_cleans_up(database):
    at = open_app(logged_in=False, resume=None)
    click(at, "👀 Try the demo – no sign-up needed")
    assert "Welcome, Demo" in page_text(at)
    assert at.text_area(key="job_text").value  # a sample job is already filled in
    demo_id = at.session_state["user_id"]
    assert demo_id.startswith("demo-")

    click(at, "✨ Analyse match")  # works straight away with the sample resume
    assert "72" in page_text(at)
    saved = list(database["analyses"].find({"user": demo_id}))
    assert len(saved) == 3 and all("demo_expires_at" in item for item in saved)  # 2 samples + 1 new, all expire
    assert database["applications"].count_documents({"user": demo_id, "demo_expires_at": {"$exists": True}}) == 2

    click(at, "Exit demo")
    assert "Sign In" in [b.label for b in at.button]


def test_real_accounts_never_expire(database):
    at = open_app("✨ Analyse")
    at.text_area(key="job_text").input(JOB)
    click(at, "✨ Analyse match")
    assert "demo_expires_at" not in database["analyses"].find_one({"user": "durga@test.com"})


# ---------------- Profile picture ----------------

def test_pick_a_cartoon_avatar_and_log_out_from_profile_menu(database):
    at = open_app("✨ Analyse")
    at.button(key="pick_0").click().run()
    saved = database["profiles"].find_one({"_id": "durga@test.com"})
    assert saved["avatar"] == {"style": "adventurer", "seed": "Asha"}
    assert '<img class="avatar-sm avatar-img" src="https://api.dicebear.com/9.x/adventurer/svg?seed=Asha' in page_text(at)

    at.button(key="reset_avatar").click().run()
    assert database["profiles"].find_one({"_id": "durga@test.com"})["avatar"] is None

    click(at, "Log out")
    assert "Sign In" in [b.label for b in at.button]


def test_a_tampered_avatar_is_never_shown(database):
    database["profiles"].insert_one({"_id": "durga@test.com",
                                     "avatar": {"style": "adventurer", "seed": '"><script>alert(1)</script>'}})
    at = open_app("✨ Analyse")
    header = next(m.value for m in at.markdown if 'class="user-chip"' in m.value)
    assert "<script>" not in header and "dicebear" not in header  # the bad avatar is ignored
    assert '<span class="avatar-sm">D</span>' in header  # and the first letter of the name is shown instead


def test_only_real_pictures_are_accepted_as_photos():
    source = Path(APP).read_text(encoding="utf-8")
    start = source.index("def photo_as_data_url(data):")
    end = source.index("def avatar_html(", start)
    namespace = {"base64": __import__("base64")}
    exec(source[start:end], namespace)
    check = namespace["photo_as_data_url"]
    assert check(b"\x89PNG\r\n\x1a\n" + b"rest of image").startswith("data:image/png;base64,")
    assert check(b"\xff\xd8\xff\xe0" + b"jpeg").startswith("data:image/jpeg;base64,")
    assert check(b"<svg onload='alert(1)'></svg>") is None  # an SVG could hide a script, so it is refused
    assert check(b"%PDF-1.7") is None


def test_big_photos_are_shrunk_to_a_small_square():
    from io import BytesIO
    from PIL import Image
    source = Path(APP).read_text(encoding="utf-8")
    start = source.index("def shrink_photo(data):")
    end = source.index("def avatar_html(", start)
    namespace = {"io": __import__("io")}
    exec(source[start:end], namespace)
    big = BytesIO()
    Image.new("RGB", (3000, 2000), (79, 70, 229)).save(big, "PNG")
    small = namespace["shrink_photo"](big.getvalue())
    assert Image.open(BytesIO(small)).size == (160, 160) and len(small) < 30_000
    assert namespace["shrink_photo"](b"not a picture") is None


def test_demo_has_a_limited_number_of_ai_actions(database):
    at = open_app(logged_in=False, resume=None)
    click(at, "👀 Try the demo – no sign-up needed")
    at.session_state["demo_ai_used"] = 25  # pretend this visitor already used them all
    at.run()
    click(at, "✨ Analyse match")
    assert any("used all the AI actions in this demo" in e.value for e in at.error)
    assert any("left in this demo: 0 of 25" in i.value for i in at.info)


def test_demo_daily_limit_protects_the_free_ai_allowance(database):
    from datetime import datetime, timedelta, timezone
    today = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")
    database["usage"].insert_one({"_id": f"demo-{today}", "count": 200})  # all demo visitors together used today's share
    at = open_app(logged_in=False, resume=None)
    click(at, "👀 Try the demo – no sign-up needed")
    click(at, "✨ Analyse match")
    assert any("used all the AI actions in this demo" in e.value for e in at.error)


def test_real_accounts_are_never_limited(database):
    at = open_app("✨ Analyse")
    at.session_state["demo_ai_used"] = 999
    at.text_area(key="job_text").input(JOB)
    click(at, "✨ Analyse match")
    assert "72" in page_text(at)
