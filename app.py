from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import Flask, flash, redirect, render_template, request, send_file, session, url_for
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

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
ALLOWED_EXTENSIONS = {"pdf", "docx"}

app = Flask(__name__)
app.config["SECRET_KEY"] = "ai-career-mentor-demo-secret"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///career_mentor.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
db.init_app(app)

with app.app_context():
    db.create_all()


@app.context_processor
def inject_globals() -> dict[str, Any]:
    user = None
    if session.get("user_id"):
        user = User.query.get(session["user_id"])
    return {
        "current_user": user,
        "app_name": "AI Career Mentor",
        "tagline": "Analyze. Improve. Learn. Get Hired.",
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
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session["user_id"] = user.id
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "error")
        return render_template("login.html")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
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
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("register.html")
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "error")
            return render_template("register.html")

        user = User(
            full_name=full_name,
            email=email,
            password_hash=generate_password_hash(password),
            education=education or "Bachelor's Degree",
            experience_level=experience_level,
            career_interest=career_interest,
            role="Student" if experience_level == "Student" else "Job Seeker",
        )
        db.session.add(user)
        db.session.commit()

        session["user_id"] = user.id
        flash("Account created successfully.", "success")
        return redirect(url_for("dashboard"))

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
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

