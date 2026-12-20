# CVMatch AI — AI Resume–Job Matcher

[![Tests](https://github.com/Durga-Naga-Devi/ai-resume-matcher/actions/workflows/tests.yml/badge.svg)](https://github.com/Durga-Naga-Devi/ai-resume-matcher/actions/workflows/tests.yml)

**Live app:** https://cvmatch-ai.streamlit.app (click **👀 Try the demo** to use it without signing up)

CVMatch AI helps students and job seekers check how well their resume fits a job, improve it, prepare for the interview, write an honest cover letter and keep track of every application. Upload a resume (PDF), paste a job description, and the app does the rest.

## Features

| Feature | What it does |
| --- | --- |
| ✨ **Match report** | AI score out of 100, matched and missing skills, strengths and specific tips, shown as a visual report. A quick keyword match is included too. |
| 🚀 **Improve** | Rewrites the weakest resume lines for the job (before and after, using only real facts) and lists missing keywords. Also makes a 2 or 4 week learning plan with free resources for skills the job needs. |
| 📊 **My history** | Every analysis is saved to the user's account, with a score trend chart, average and best score. Results can be deleted. |
| 🎤 **Interview prep** | Finds real interview experiences that candidates shared online (with source links), creates questions on the user's own resume with sample answers, and runs an AI mock interview with feedback and a score. |
| ✉️ **Cover letter** | Writes a cover letter using only facts from the resume, in a chosen tone and length. It can be edited in the app and downloaded for Word, with a short application email. |
| 📋 **Job tracker** | Saves every job being applied to (company, role, status, dates, link, notes), with reminders before closing dates and one-click adding from a match report. |
| 🔐 **Accounts** | Google sign-in, or email/mobile accounts with hashed passwords. Users stay signed in for 30 days. |

## Tech stack

- **Frontend and app:** Python, Streamlit, custom CSS
- **AI:** Google Gemini API (Flash-Lite models, JSON output, streaming chat, automatic failover across 3 models)
- **Web search:** Tavily Search API
- **Database:** MongoDB Atlas (cloud, Mumbai region)
- **Login:** Google OAuth 2.0 / OpenID Connect (Google Cloud Console), PBKDF2 password hashing
- **Hosting:** Streamlit Community Cloud, deployed automatically from GitHub
- **Testing:** pytest, Streamlit AppTest, mongomock, GitHub Actions

## How it works

```mermaid
flowchart LR
    U[User] --> A[Streamlit app]
    A -->|Google sign-in| G[Google OAuth]
    A -->|users, history, sessions| M[(MongoDB Atlas)]
    A -->|match, questions, interview, cover letter| AI[Gemini API]
    A -->|real interview experiences| T[Tavily Search]
```

## Automated tests

`tests/test_app.py` runs the real app with a fake database (mongomock) and a fake AI, so it needs no keys or internet. It checks sign-up and sign-in, wrong passwords, the match report and history, friendly AI error messages, HTML escaping, the job tracker (including that users only see their own jobs), the cover letter, the Improve page and the mock interview.

GitHub Actions runs the tests on every push (`.github/workflows/tests.yml`). To run them on your computer:

```
python -m pip install pytest mongomock
python -m pytest
```

## Security and privacy

- Passwords are stored only as salted PBKDF2-SHA256 hashes, never as plain text.
- Login sessions are random tokens. The database keeps only a SHA-256 fingerprint of each one, and old sessions expire automatically.
- API keys and database passwords live in Streamlit secrets and are never in the code.
- Resume and job description text is not stored. Only the match results are saved, and users can delete them.
- User-supplied and AI-generated text is escaped before it is shown, to prevent HTML injection.

## Run it locally

1. Install Python 3.12 or newer, then install the packages:
   ```
   python -m pip install -r requirements.txt
   ```
2. Create a file `.streamlit/secrets.toml` with your own keys:
   ```toml
   GEMINI_API_KEY = "your-gemini-api-key"
   MONGO_URI = "your-mongodb-atlas-connection-string"
   TAVILY_API_KEY = "your-tavily-api-key"

   [auth]
   redirect_uri = "http://localhost:8501/oauth2callback"
   cookie_secret = "any-long-random-text"
   client_id = "your-google-oauth-client-id"
   client_secret = "your-google-oauth-client-secret"
   server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
   ```
3. Start the app:
   ```
   python -m streamlit run app.py
   ```

## Author

**Gembali Durga Naga Devi** — B.Tech Computer Science & Engineering, Parul University (batch of 2027)

[LinkedIn](https://www.linkedin.com/in/durga-naga-devi-gembali-cse) · [GitHub](https://github.com/Durga-Naga-Devi)
