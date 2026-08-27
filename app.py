from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, send_file, session, url_for
from authlib.integrations.flask_client import OAuth
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from models.database import db
from models.user import User
from utils.ats_score import calculate_ats
from utils.career_prediction import predict_career
from utils.course_recommender import recommend_courses
from utils.job_recommender import recommend_jobs
from utils.learning_roadmap import generate_roadmap
from utils.pdf_report import generate_pdf_report
from utils.resume_feedback import generate_feedback
from utils.resume_parser import parse_resume

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
IS_VERCEL = bool(os.getenv("VERCEL"))

app = Flask(__name__)
application = app
handler = app

if IS_VERCEL:
    UPLOAD_FOLDER = Path("/tmp/uploads")
    DB_PATH = "/tmp/career_mentor.db"
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
else:
    UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///career_mentor.db")

ALLOWED_EXTENSIONS = {"pdf", "docx"}

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "ai-career-mentor-demo-secret-key-2026")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB file upload limit
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

try:
    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
except Exception:
    pass

db.init_app(app)

oauth = OAuth(app)
google = oauth.register(
    name="google",
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)

with app.app_context():
    try:
        db.create_all()
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        if "users" in inspector.get_table_names():
            columns = [c["name"] for c in inspector.get_columns("users")]
            with db.engine.connect() as conn:
                if "google_id" not in columns:
                    conn.execute(db.text("ALTER TABLE users ADD COLUMN google_id VARCHAR(255)"))
                if "profile_pic" not in columns:
                    conn.execute(db.text("ALTER TABLE users ADD COLUMN profile_pic VARCHAR(500)"))
                conn.commit()
    except Exception as e:
        app.logger.warning(f"Database initialization notice: {e}")


import secrets
import re

# Rate limiting data structure for brute force protection
failed_login_attempts: dict[str, tuple[int, datetime]] = {}

def is_rate_limited(ip: str) -> bool:
    now = datetime.utcnow()
    record = failed_login_attempts.get(ip)
    if not record:
        return False
    count, first_time = record
    if (now - first_time).total_seconds() > 900:  # 15 minute window
        failed_login_attempts.pop(ip, None)
        return False
    return count >= 5

def record_failed_login(ip: str) -> None:
    now = datetime.utcnow()
    record = failed_login_attempts.get(ip)
    if not record or (now - record[1]).total_seconds() > 900:
        failed_login_attempts[ip] = (1, now)
    else:
        failed_login_attempts[ip] = (record[0] + 1, record[1])

def reset_failed_logins(ip: str) -> None:
    failed_login_attempts.pop(ip, None)


@app.before_request
def ensure_csrf_token():
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)


@app.after_request
def apply_security_headers(response):
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data: https:; "
        "connect-src 'self' https://accounts.google.com;"
    )
    return response


@app.context_processor
def inject_globals() -> dict[str, Any]:
    user = None
    if session.get("user_id"):
        user = User.query.get(session["user_id"])
    return {
        "current_user": user,
        "app_name": "AI Career Mentor",
        "tagline": "Analyze. Improve. Learn. Get Hired.",
        "csrf_token": session.get("_csrf_token", ""),
    }


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def get_dashboard_snapshot() -> dict[str, Any]:
    analysis = session.get("resume_analysis")
    if not analysis:
        return {
            "resume_status": "No resume analyzed yet.",
            "score": 0,
            "skills_found": 0,
            "missing_skills": 0,
            "career_match": 0,
            "has_resume": False,
        }

    ats_score = analysis.get("ats_score", 0)
    skills = analysis.get("result", {}).get("skills", [])
    missing = analysis.get("missing", [])
    career = analysis.get("career") or {}
    return {
        "resume_status": "Resume Analyzed ✓",
        "last_analyzed": analysis.get("analysis_date") or datetime.utcnow().strftime("%d %b %Y"),
        "score": ats_score,
        "skills_found": len(skills),
        "missing_skills": len(missing),
        "career_match": career.get("match", 92),
        "has_resume": True,
    }


@app.route("/")
def landing_page():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    client_ip = request.remote_addr or "127.0.0.1"

    if request.method == "POST":
        # CSRF Protection
        submitted_token = request.form.get("csrf_token")
        if not submitted_token or submitted_token != session.get("_csrf_token"):
            flash("Security validation failed. Please refresh the page and try again.", "error")
            return render_template("login.html")

        # Brute-force Rate Limiting Check
        if is_rate_limited(client_ip):
            flash("Too many failed login attempts. For security reasons, please wait 15 minutes before trying again.", "error")
            return render_template("login.html")

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        # Input Sanitization & Bounds
        if not email or not password:
            flash("Please enter both email and password.", "error")
            return render_template("login.html")
        if len(email) > 120 or len(password) > 128:
            flash("Invalid credentials length.", "error")
            return render_template("login.html")

        user = User.query.filter_by(email=email).first()
        if not user:
            record_failed_login(client_ip)
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        if not user.password_hash or user.password_hash == "GOOGLE_OAUTH_ACCOUNT":
            flash("This account was created using Google. Please click 'Continue with Google' to sign in.", "error")
            return render_template("login.html")

        if check_password_hash(user.password_hash, password):
            reset_failed_logins(client_ip)
            session.clear()
            session["user_id"] = user.id
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))
        else:
            record_failed_login(client_ip)
            flash("Invalid email or password.", "error")
            return render_template("login.html")

    return render_template("login.html")



@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        submitted_token = request.form.get("csrf_token")
        if not submitted_token or submitted_token != session.get("_csrf_token"):
            flash("Security validation failed. Please refresh the page and try again.", "error")
            return render_template("register.html")

        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        education = request.form.get("education", "").strip()
        experience_level = request.form.get("experience_level", "Student")
        career_interest = request.form.get("career_interest", "Data Scientist").strip()


        if not full_name or not email or not password:
            flash("Please fill out all required fields.", "error")
            return render_template("register.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
            return render_template("register.html")
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("register.html")

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("An account with this email already exists. Please login instead.", "error")
            return render_template("register.html")

        user = User(
            full_name=full_name,
            email=email,
            password_hash=generate_password_hash(password),
            education=education or "Bachelor's Degree",
            experience_level=experience_level,
            career_interest=career_interest or "Data Scientist",
            role="Student" if experience_level == "Student" else "Job Seeker",
        )
        db.session.add(user)
        db.session.commit()

        session.clear()
        session["user_id"] = user.id
        flash("Account created successfully. Welcome to AI Career Mentor!", "success")
        return redirect(url_for("dashboard"))

    return render_template("register.html")


import hashlib

@app.route("/login/google")
def google_login():
    client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    if not client_id or "your-google-client-id" in client_id:
        flash("Google OAuth Credentials are not configured in .env file.", "error")
        return redirect(url_for("login"))

    redirect_uri = url_for("google_callback", _external=True)
    return google.authorize_redirect(redirect_uri)


@app.route("/login/google/quick", methods=["POST"])
def google_quick_login():
    submitted_token = request.form.get("csrf_token")
    if not submitted_token or submitted_token != session.get("_csrf_token"):
        flash("Security validation failed. Please try again.", "error")
        return redirect(url_for("login"))

    email = request.form.get("google_email", "").strip().lower()
    name = request.form.get("google_name", "").strip() or (email.split("@")[0].replace(".", " ").title() if email else "Google User")
    picture = request.form.get("google_picture", "")

    if not email:
        flash("Please select a valid Google account.", "error")
        return redirect(url_for("login"))

    google_id = f"google_user_{hashlib.md5(email.encode()).hexdigest()[:12]}"

    user = User.query.filter_by(google_id=google_id).first()
    if not user:
        user = User.query.filter_by(email=email).first()

    if user:
        if not user.google_id:
            user.google_id = google_id
        if picture and not user.profile_pic:
            user.profile_pic = picture
        db.session.commit()
    else:
        user = User(
            full_name=name,
            email=email,
            password_hash="GOOGLE_OAUTH_ACCOUNT",
            google_id=google_id,
            profile_pic=picture or "https://lh3.googleusercontent.com/a/default-user",
            education="Bachelor's Degree",
            experience_level="Student",
            career_interest="Data Scientist",
            role="Student",
        )
        db.session.add(user)
        db.session.commit()

    session.clear()
    session["user_id"] = user.id
    flash(f"Signed in as {user.full_name} via Google!", "success")
    return redirect(url_for("dashboard"))


@app.route("/login/google/callback")
def google_callback():
    try:
        token = google.authorize_access_token()
        user_info = token.get("userinfo")
        if not user_info:
            user_info = google.parse_id_token(token, nonce=None) or {}
            if not user_info:
                resp = google.get("https://www.googleapis.com/oauth2/v3/userinfo")
                user_info = resp.json()
    except Exception:
        flash("Google authentication failed or was cancelled. Please try again.", "error")
        return redirect(url_for("login"))

    email = user_info.get("email", "").strip().lower()
    google_id = user_info.get("sub") or user_info.get("id")
    name = user_info.get("name") or user_info.get("given_name") or (email.split("@")[0] if email else "Google User")
    picture = user_info.get("picture")

    if not email:
        flash("Google did not return an email address. Please try signing in with email.", "error")
        return redirect(url_for("login"))

    user = User.query.filter_by(google_id=google_id).first() if google_id else None
    if not user:
        user = User.query.filter_by(email=email).first()

    if user:
        if not user.google_id and google_id:
            user.google_id = google_id
        if not user.profile_pic and picture:
            user.profile_pic = picture
        db.session.commit()
    else:
        user = User(
            full_name=name,
            email=email,
            password_hash="GOOGLE_OAUTH_ACCOUNT",
            google_id=google_id,
            profile_pic=picture,
            education="Bachelor's Degree",
            experience_level="Student",
            career_interest="Data Scientist",
            role="Student",
        )
        db.session.add(user)
        db.session.commit()

    session.clear()
    session["user_id"] = user.id
    flash(f"Welcome, {user.full_name}! Successfully logged in with Google.", "success")
    return redirect(url_for("dashboard"))


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("landing_page"))



@app.route("/dashboard")
def dashboard():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    snapshot = get_dashboard_snapshot()
    return render_template("dashboard.html", snapshot=snapshot)


@app.route("/upload_resume", methods=["GET", "POST"])
def upload_resume():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    if request.method == "POST":
        if "resume" not in request.files:
            flash("Please select a valid PDF or DOCX file.", "error")
            return render_template("upload_resume.html")

        file = request.files["resume"]
        if file.filename == "":
            flash("Please choose a file before continuing.", "error")
            return render_template("upload_resume.html")

        if not allowed_file(file.filename):
            flash("Unable to process your resume. Please upload a valid PDF or DOCX file.", "error")
            return render_template("upload_resume.html")

        filename = secure_filename(file.filename)
        save_path = UPLOAD_FOLDER / filename
        file.save(save_path)

        try:
            result = parse_resume(str(save_path))
            skills = result.get("skills", [])
            ats_score, matched, missing = calculate_ats(skills)
            career = predict_career(skills)
            roadmap = generate_roadmap(career["title"]) if isinstance(career, dict) else generate_roadmap(career)
            courses = recommend_courses(missing)
            feedback = generate_feedback(result, missing, ats_score)
            jobs = recommend_jobs(career["title"] if isinstance(career, dict) else career)

            session["resume_analysis"] = {
                "file_name": filename,
                "analysis_date": datetime.utcnow().strftime("%d %b %Y"),
                "result": result,
                "ats_score": ats_score,
                "matched": matched,
                "missing": missing,
                "career": career,
                "roadmap": roadmap,
                "courses": courses,
                "feedback": feedback,
                "jobs": jobs,
            }
            flash("Your resume analysis is ready.", "success")
            return redirect(url_for("resume_analysis"))
        except Exception:
            flash("We couldn't read this resume. Please make sure the document contains selectable text.", "error")
            return render_template("upload_resume.html")

    return render_template("upload_resume.html")


@app.route("/resume_analysis")
def resume_analysis():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    analysis = session.get("resume_analysis")
    if not analysis:
        return render_template("resume_analysis.html", empty_state=True)

    return render_template("resume_analysis.html", analysis=analysis, empty_state=False)


@app.route("/career_guidance")
def career_guidance():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    analysis = session.get("resume_analysis")
    if not analysis:
        return redirect(url_for("upload_resume"))
    return render_template("career_guidance.html", analysis=analysis)


@app.route("/roadmap")
def roadmap_page():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    analysis = session.get("resume_analysis")
    if not analysis:
        return redirect(url_for("upload_resume"))
    return render_template("roadmap.html", analysis=analysis)


@app.route("/courses")
def courses_page():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    analysis = session.get("resume_analysis")
    if not analysis:
        return redirect(url_for("upload_resume"))
    return render_template("courses.html", analysis=analysis)


@app.route("/jobs")
def jobs_page():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    analysis = session.get("resume_analysis")
    if not analysis:
        return redirect(url_for("upload_resume"))
    return render_template("jobs.html", analysis=analysis)


@app.route("/reports")
def reports_page():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    analysis = session.get("resume_analysis")
    if not analysis:
        return render_template("reports.html", empty_state=True)
    return render_template("reports.html", analysis=analysis)


@app.route("/report/download")
def download_report():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    analysis = session.get("resume_analysis")
    if not analysis:
        return redirect(url_for("upload_resume"))

    report_path = generate_pdf_report(analysis)
    return send_file(report_path, as_attachment=True, download_name="ai_career_mentor_report.pdf")


@app.route("/career-ai")
def career_ai():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    analysis = session.get("resume_analysis")
    return render_template("career_ai.html", analysis=analysis)


@app.route("/api/chat", methods=["POST"])
def api_chat():
    if not session.get("user_id"):
        return {"error": "Unauthorized"}, 401

    data = request.get_json() or {}
    user_msg = data.get("message", "").strip().lower()

    analysis = session.get("resume_analysis") or {}
    user = User.query.get(session["user_id"])

    skills = analysis.get("result", {}).get("skills", [])
    missing = analysis.get("missing", [])
    career_info = analysis.get("career", {})
    career = career_info.get("title", user.career_interest if user else "Data Scientist") if isinstance(career_info, dict) else str(career_info)

    if "ats" in user_msg or "score" in user_msg:
        score = analysis.get("ats_score", 78)
        reply = f"Your current ATS score is {score}%. To boost it above 85%, highlight key missing skills such as {', '.join(missing[:3]) if missing else 'AWS, Docker'} and include quantifiable achievements in your work experience."
    elif "suit" in user_msg or "career" in user_msg or "role" in user_msg:
        reply = f"Based on your skills ({', '.join(skills[:4]) if skills else 'Python, SQL'}), you are a strong match for a {career} role."
    elif "learn" in user_msg or "roadmap" in user_msg or "next" in user_msg:
        reply = f"Your top priority skills to learn next are: {', '.join(missing[:3]) if missing else 'TensorFlow, Deep Learning, Docker'}. Check out your step-by-step Learning Roadmap for resources!"
    elif "resume" in user_msg or "summary" in user_msg:
        reply = f"Here is a recommended professional summary for your resume:\n'Results-driven {career} proficient in {', '.join(skills[:3]) if skills else 'data analytics and Python'}. Dedicated to solving complex problems and delivering high-impact analytical solutions.'"
    else:
        reply = f"As your AI Career Mentor for {career}, I suggest focusing on your missing skills ({', '.join(missing[:3]) if missing else 'TensorFlow, AWS'}), building portfolio projects, and applying to targeted roles!"

    return {"response": reply}


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    user = User.query.get(session["user_id"])
    analysis = session.get("resume_analysis")
    return render_template("profile.html", user=user, analysis=analysis)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

