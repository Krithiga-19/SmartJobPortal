import os
from functools import wraps
from pathlib import Path

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, send_from_directory
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from mysql.connector import Error

from config import SECRET_KEY, UPLOAD_FOLDER, ALLOWED_EXTENSIONS, MAX_CONTENT_LENGTH
from utils.db import get_db, fetch_one, fetch_all, execute
from utils.resume_parser import extract_text
from utils.skill_extractor import extract_skills
from utils.recommendation import calculate_match

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login"))
            if session.get("role") != role:
                flash("You are not authorized to access that page.", "danger")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)
        return wrapped
    return decorator

@app.context_processor
def inject_user():
    return {"current_user": session}

@app.route("/health")
def health():
    """Simple deployment/testing endpoint."""
    try:
        fetch_one("SELECT 1 AS ok")
        return {"status": "ok", "database": "connected"}
    except Error:
        return {"status": "error", "database": "unavailable"}, 503

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/contact")
def contact():
    return render_template("contact.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        role = request.form.get("role", "candidate")

        if not all([name, email, password, confirm]):
            flash("All fields are required.", "danger")
            return render_template("register.html")
        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")
        if role not in {"candidate", "recruiter"}:
            flash("Invalid role.", "danger")
            return render_template("register.html")

        try:
            if fetch_one("SELECT id FROM users WHERE email=%s", (email,)):
                flash("Email is already registered.", "danger")
                return render_template("register.html")

            user_id = execute(
                "INSERT INTO users (name,email,password,role) VALUES (%s,%s,%s,%s)",
                (name, email, generate_password_hash(password), role)
            )
            if role == "candidate":
                execute("INSERT INTO candidate_profiles (user_id) VALUES (%s)", (user_id,))
            else:
                execute("INSERT INTO recruiter_profiles (user_id) VALUES (%s)", (user_id,))
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))
        except Error:
            flash("Could not complete registration. Check your MySQL setup.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        try:
            user = fetch_one("SELECT * FROM users WHERE email=%s", (email,))
            if user and check_password_hash(user["password"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["name"] = user["name"]
                session["role"] = user["role"]
                flash("Welcome back!", "success")
                return redirect(url_for("dashboard"))
            flash("Invalid email or password.", "danger")
        except Error:
            flash("Unable to connect to the database.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    role = session["role"]
    if role == "candidate":
        return redirect(url_for("candidate_dashboard"))
    if role == "recruiter":
        return redirect(url_for("recruiter_dashboard"))
    return redirect(url_for("admin_dashboard"))

# ---------- candidate ----------
@app.route("/candidate/dashboard")
@role_required("candidate")
def candidate_dashboard():
    uid = session["user_id"]
    resume = fetch_one("SELECT * FROM resumes WHERE candidate_id=%s ORDER BY uploaded_at DESC LIMIT 1", (uid,))
    skill_count = fetch_one("SELECT COUNT(*) AS total FROM candidate_skills WHERE candidate_id=%s", (uid,))["total"]
    job_count = fetch_one("SELECT COUNT(*) AS total FROM jobs WHERE is_active=1")["total"]
    application_count = fetch_one("SELECT COUNT(*) AS total FROM applications WHERE candidate_id=%s", (uid,))["total"]
    applications = fetch_all("""
        SELECT a.id, a.status, a.applied_at, j.title, j.company, j.location
        FROM applications a JOIN jobs j ON j.id=a.job_id
        WHERE a.candidate_id=%s ORDER BY a.applied_at DESC LIMIT 5
    """, (uid,))
    jobs = get_recommended_jobs(uid)[:5]
    return render_template("candidate/dashboard.html", resume=resume, skill_count=skill_count,
                           job_count=job_count, application_count=application_count,
                           applications=applications, jobs=jobs)

@app.route("/candidate/profile", methods=["GET", "POST"])
@role_required("candidate")
def candidate_profile():
    uid = session["user_id"]
    if request.method == "POST":
        data = (
            request.form.get("phone","").strip(),
            request.form.get("location","").strip(),
            request.form.get("education","").strip(),
            request.form.get("experience","").strip(),
            request.form.get("bio","").strip(),
            uid
        )
        execute("""UPDATE candidate_profiles
                   SET phone=%s, location=%s, education=%s, experience=%s, bio=%s
                   WHERE user_id=%s""", data)
        execute("UPDATE users SET name=%s WHERE id=%s", (request.form.get("name","").strip(), uid))
        session["name"] = request.form.get("name","").strip()
        flash("Profile updated.", "success")
        return redirect(url_for("candidate_profile"))
    user = fetch_one("SELECT * FROM users WHERE id=%s", (uid,))
    profile = fetch_one("SELECT * FROM candidate_profiles WHERE user_id=%s", (uid,))
    skills = fetch_all("""SELECT s.name FROM candidate_skills cs
                          JOIN skills s ON s.id=cs.skill_id WHERE cs.candidate_id=%s
                          ORDER BY s.name""", (uid,))
    return render_template("candidate/profile.html", user=user, profile=profile, skills=skills)

@app.route("/candidate/upload-resume", methods=["GET", "POST"])
@role_required("candidate")
def upload_resume():
    if request.method == "POST":
        file = request.files.get("resume")
        if not file or not file.filename:
            flash("Please choose a PDF or DOCX resume.", "danger")
            return render_template("candidate/upload_resume.html")
        if not allowed_file(file.filename):
            flash("Only PDF and DOCX files are allowed.", "danger")
            return render_template("candidate/upload_resume.html")
        filename = secure_filename(file.filename)
        if not filename:
            flash("Invalid resume filename.", "danger")
            return render_template("candidate/upload_resume.html")
        # Timestamp prevents an older upload from being overwritten.
        from datetime import datetime
        stamp = datetime.now().strftime("%Y%m%d%H%M%S")
        stored = f"{session['user_id']}_{stamp}_{filename}"
        path = os.path.join(app.config["UPLOAD_FOLDER"], stored)
        file.save(path)
        try:
            text = extract_text(path)
            resume_id = execute(
                "INSERT INTO resumes (candidate_id,filename,file_path,extracted_text) VALUES (%s,%s,%s,%s)",
                (session["user_id"], filename, stored, text)
            )
            skills = extract_skills(text)
            execute("DELETE FROM candidate_skills WHERE candidate_id=%s", (session["user_id"],))
            for skill in skills:
                row = fetch_one("SELECT id FROM skills WHERE name=%s", (skill,))
                if row:
                    execute("INSERT INTO candidate_skills (candidate_id,skill_id) VALUES (%s,%s)",
                            (session["user_id"], row["id"]))
            flash(f"Resume uploaded and analyzed. {len(skills)} skills identified.", "success")
            return redirect(url_for("resume_analysis"))
        except Exception:
            if os.path.exists(path):
                os.remove(path)
            flash("Resume processing failed. Make sure the file is a readable PDF or DOCX.", "danger")
    return render_template("candidate/upload_resume.html")

@app.route("/candidate/resume-analysis")
@role_required("candidate")
def resume_analysis():
    uid = session["user_id"]
    resume = fetch_one("SELECT * FROM resumes WHERE candidate_id=%s ORDER BY uploaded_at DESC LIMIT 1", (uid,))
    skills = fetch_all("""SELECT s.name FROM candidate_skills cs JOIN skills s ON s.id=cs.skill_id
                          WHERE cs.candidate_id=%s ORDER BY s.name""", (uid,))
    return render_template("candidate/resume_analysis.html", resume=resume, skills=skills)

def ensure_recommendation_schema():
    """Add education requirement support to existing databases without destroying data."""
    try:
        row = fetch_one("""
            SELECT COUNT(*) AS n
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA=%s AND TABLE_NAME='jobs' AND COLUMN_NAME='education_required'
        """, (os.getenv("SMARTJOB_DB_NAME", "smart_job_portal"),))
        if not row or row["n"] == 0:
            execute("ALTER TABLE jobs ADD COLUMN education_required VARCHAR(255) NULL AFTER experience")
        # Give existing demo/legacy jobs a sensible generic qualification.
        execute("""
            UPDATE jobs
            SET education_required=%s
            WHERE education_required IS NULL OR TRIM(education_required)=''
        """, ("B.Tech / B.E / M.Tech / MCA",))
    except Exception as exc:
        print("Database schema update warning:", exc)

def get_candidate_education(candidate_id):
    row = fetch_one("SELECT education FROM candidate_profiles WHERE user_id=%s", (candidate_id,))
    return (row or {}).get("education") or ""

def get_candidate_skill_names(candidate_id):
    rows = fetch_all("""SELECT s.name FROM candidate_skills cs JOIN skills s ON s.id=cs.skill_id
                        WHERE cs.candidate_id=%s""", (candidate_id,))
    return [r["name"] for r in rows]

def get_job_required_skills(job_id):
    rows = fetch_all("""SELECT s.name FROM job_skills js JOIN skills s ON s.id=js.skill_id
                        WHERE js.job_id=%s""", (job_id,))
    return [r["name"] for r in rows]

def get_recommended_jobs(candidate_id):
    jobs = fetch_all("SELECT * FROM jobs WHERE is_active=1 ORDER BY created_at DESC")
    candidate = get_candidate_skill_names(candidate_id)
    candidate_education = get_candidate_education(candidate_id)
    result = []
    for job in jobs:
        required = get_job_required_skills(job["id"])
        score, matched, missing, skill_score, education_score = calculate_match(
            candidate, required, candidate_education, job.get("education_required") or ""
        )
        job = dict(job)
        job.update(
            match_score=score,
            skill_score=skill_score,
            education_score=education_score,
            matched_skills=matched,
            missing_skills=missing,
            required_skills=required,
            candidate_education=candidate_education,
        )
        result.append(job)
    result.sort(key=lambda x: (-x["match_score"], x["title"].lower()))
    return result

@app.route("/candidate/recommended-jobs")
@role_required("candidate")
def recommended_jobs():
    jobs = get_recommended_jobs(session["user_id"])
    return render_template("candidate/recommended_jobs.html", jobs=jobs)

@app.route("/candidate/job/<int:job_id>")
@role_required("candidate")
def job_details(job_id):
    job = fetch_one("""SELECT j.*, u.name AS recruiter_name FROM jobs j
                       JOIN users u ON u.id=j.recruiter_id WHERE j.id=%s""", (job_id,))
    if not job:
        flash("Job not found.", "danger")
        return redirect(url_for("recommended_jobs"))
    required = get_job_required_skills(job_id)
    candidate = get_candidate_skill_names(session["user_id"])
    candidate_education = get_candidate_education(session["user_id"])
    score, matched, missing, skill_score, education_score = calculate_match(
        candidate, required, candidate_education, job.get("education_required") or ""
    )
    applied = fetch_one("SELECT id FROM applications WHERE candidate_id=%s AND job_id=%s",
                        (session["user_id"], job_id))
    return render_template("candidate/job_details.html", job=job, score=score,
                           skill_score=skill_score, education_score=education_score,
                           matched=matched, missing=missing, applied=bool(applied))

@app.route("/candidate/skill-gap/<int:job_id>")
@role_required("candidate")
def skill_gap(job_id):
    job = fetch_one("SELECT * FROM jobs WHERE id=%s", (job_id,))
    if not job:
        flash("Job not found.", "danger")
        return redirect(url_for("recommended_jobs"))
    candidate = get_candidate_skill_names(session["user_id"])
    required = get_job_required_skills(job_id)
    candidate_education = get_candidate_education(session["user_id"])
    score, matched, missing, skill_score, education_score = calculate_match(
        candidate, required, candidate_education, job.get("education_required") or ""
    )
    resources = []
    for skill in missing:
        row = fetch_one("SELECT * FROM learning_resources WHERE skill_name=%s", (skill,))
        if row:
            resources.append(row)
    return render_template("candidate/skill_gap.html", job=job, score=score,
                           skill_score=skill_score, education_score=education_score,
                           candidate_education=candidate_education, matched=matched,
                           missing=missing, resources=resources)

@app.route("/candidate/learning")
@role_required("candidate")
def learning():
    jobs = get_recommended_jobs(session["user_id"])
    missing = []
    for job in jobs:
        missing.extend(job["missing_skills"])
    missing = sorted(set(missing))
    resources = []
    for skill in missing:
        row = fetch_one("SELECT * FROM learning_resources WHERE skill_name=%s", (skill,))
        if row:
            resources.append(row)
    return render_template("candidate/learning_recommendations.html", resources=resources, missing=missing)

@app.route("/candidate/apply/<int:job_id>", methods=["POST"])
@role_required("candidate")
def apply_job(job_id):
    job = fetch_one("SELECT id FROM jobs WHERE id=%s AND is_active=1", (job_id,))
    if not job:
        flash("This job is unavailable.", "danger")
        return redirect(url_for("recommended_jobs"))
    existing = fetch_one("SELECT id FROM applications WHERE candidate_id=%s AND job_id=%s",
                         (session["user_id"], job_id))
    if existing:
        flash("You have already applied for this job.", "warning")
    else:
        execute("INSERT INTO applications (candidate_id,job_id,status) VALUES (%s,%s,'Applied')",
                (session["user_id"], job_id))
        flash("Application submitted successfully.", "success")
    return redirect(url_for("job_details", job_id=job_id))

@app.route("/candidate/applications")
@role_required("candidate")
def candidate_applications():
    applications = fetch_all("""
        SELECT a.*, j.title, j.company, j.location, j.job_type
        FROM applications a JOIN jobs j ON j.id=a.job_id
        WHERE a.candidate_id=%s ORDER BY a.applied_at DESC
    """, (session["user_id"],))
    return render_template("candidate/applications.html", applications=applications)

# ---------- recruiter ----------
@app.route("/recruiter/dashboard")
@role_required("recruiter")
def recruiter_dashboard():
    uid = session["user_id"]
    total_jobs = fetch_one("SELECT COUNT(*) AS n FROM jobs WHERE recruiter_id=%s", (uid,))["n"]
    active_jobs = fetch_one("SELECT COUNT(*) AS n FROM jobs WHERE recruiter_id=%s AND is_active=1", (uid,))["n"]
    apps = fetch_one("""SELECT COUNT(*) AS n FROM applications a JOIN jobs j ON j.id=a.job_id
                        WHERE j.recruiter_id=%s""", (uid,))["n"]
    shortlisted = fetch_one("""SELECT COUNT(*) AS n FROM applications a JOIN jobs j ON j.id=a.job_id
                              WHERE j.recruiter_id=%s AND a.status='Shortlisted'""", (uid,))["n"]
    return render_template("recruiter/dashboard.html", total_jobs=total_jobs, active_jobs=active_jobs,
                           applications=apps, shortlisted=shortlisted)

@app.route("/recruiter/profile", methods=["GET", "POST"])
@role_required("recruiter")
def recruiter_profile():
    uid = session["user_id"]
    if request.method == "POST":
        execute("""UPDATE recruiter_profiles SET company_name=%s, phone=%s, company_description=%s,
                   website=%s WHERE user_id=%s""",
                (request.form.get("company_name","").strip(), request.form.get("phone","").strip(),
                 request.form.get("company_description","").strip(), request.form.get("website","").strip(), uid))
        execute("UPDATE users SET name=%s WHERE id=%s", (request.form.get("name","").strip(), uid))
        session["name"] = request.form.get("name","").strip()
        flash("Recruiter profile updated.", "success")
        return redirect(url_for("recruiter_profile"))
    user = fetch_one("SELECT * FROM users WHERE id=%s", (uid,))
    profile = fetch_one("SELECT * FROM recruiter_profiles WHERE user_id=%s", (uid,))
    return render_template("recruiter/profile.html", user=user, profile=profile)

@app.route("/recruiter/post-job", methods=["GET", "POST"])
@role_required("recruiter")
def post_job():
    if request.method == "POST":
        required = [request.form.get("title","").strip(), request.form.get("company","").strip(),
                    request.form.get("location","").strip(), request.form.get("job_type","").strip(),
                    request.form.get("description","").strip()]
        skills = [s.strip() for s in request.form.get("skills","").split(",") if s.strip()]
        if not all(required) or not skills:
            flash("Please complete all job fields and provide at least one skill.", "danger")
            return render_template("recruiter/post_job.html")
        job_id = execute("""INSERT INTO jobs
            (recruiter_id,title,company,location,job_type,salary,experience,education_required,description,deadline)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (session["user_id"], required[0], required[1], required[2], required[3],
             request.form.get("salary","").strip(), request.form.get("experience","").strip(),
             request.form.get("education_required","").strip(),
             required[4], request.form.get("deadline") or None))
        for skill in skills:
            row = fetch_one("SELECT id FROM skills WHERE LOWER(name)=LOWER(%s)", (skill,))
            if not row:
                execute("INSERT INTO skills (name) VALUES (%s)", (skill,))
                row = fetch_one("SELECT id FROM skills WHERE name=%s", (skill,))
            execute("INSERT IGNORE INTO job_skills (job_id,skill_id) VALUES (%s,%s)", (job_id,row["id"]))
        flash("Job posted successfully.", "success")
        return redirect(url_for("manage_jobs"))
    return render_template("recruiter/post_job.html")

@app.route("/recruiter/jobs")
@role_required("recruiter")
def manage_jobs():
    jobs = fetch_all("SELECT * FROM jobs WHERE recruiter_id=%s ORDER BY created_at DESC", (session["user_id"],))
    return render_template("recruiter/manage_jobs.html", jobs=jobs)

@app.route("/recruiter/job/edit/<int:job_id>", methods=["GET", "POST"])
@role_required("recruiter")
def edit_job(job_id):
    job = fetch_one("SELECT * FROM jobs WHERE id=%s AND recruiter_id=%s", (job_id, session["user_id"]))
    if not job:
        flash("Job not found or not owned by you.", "danger")
        return redirect(url_for("manage_jobs"))
    if request.method == "POST":
        execute("""UPDATE jobs SET title=%s, company=%s, location=%s, job_type=%s, salary=%s,
                   experience=%s, description=%s, deadline=%s, is_active=%s
                   WHERE id=%s AND recruiter_id=%s""",
                (request.form.get("title","").strip(), request.form.get("company","").strip(),
                 request.form.get("location","").strip(), request.form.get("job_type","").strip(),
                 request.form.get("salary","").strip(), request.form.get("experience","").strip(),
                 request.form.get("description","").strip(), request.form.get("deadline") or None,
                 1 if request.form.get("is_active") == "1" else 0, job_id, session["user_id"]))
        skills = [s.strip() for s in request.form.get("skills","").split(",") if s.strip()]
        execute("DELETE FROM job_skills WHERE job_id=%s", (job_id,))
        for skill in skills:
            row = fetch_one("SELECT id FROM skills WHERE LOWER(name)=LOWER(%s)", (skill,))
            if not row:
                execute("INSERT INTO skills (name) VALUES (%s)", (skill,))
                row = fetch_one("SELECT id FROM skills WHERE name=%s", (skill,))
            execute("INSERT IGNORE INTO job_skills (job_id,skill_id) VALUES (%s,%s)", (job_id,row["id"]))
        flash("Job updated.", "success")
        return redirect(url_for("manage_jobs"))
    skills = get_job_required_skills(job_id)
    return render_template("recruiter/edit_job.html", job=job, skills=skills)

@app.route("/recruiter/job/delete/<int:job_id>", methods=["POST"])
@role_required("recruiter")
def delete_job(job_id):
    job = fetch_one("SELECT id FROM jobs WHERE id=%s AND recruiter_id=%s", (job_id, session["user_id"]))
    if not job:
        flash("Job not found or not owned by you.", "danger")
    else:
        execute("DELETE FROM jobs WHERE id=%s AND recruiter_id=%s", (job_id, session["user_id"]))
        flash("Job deleted.", "success")
    return redirect(url_for("manage_jobs"))

@app.route("/recruiter/applications")
@role_required("recruiter")
def recruiter_applications():
    rows = fetch_all("""
        SELECT a.id, a.status, a.applied_at, j.title, u.id AS candidate_id,
               u.name AS candidate_name, u.email
        FROM applications a
        JOIN jobs j ON j.id=a.job_id
        JOIN users u ON u.id=a.candidate_id
        WHERE j.recruiter_id=%s ORDER BY a.applied_at DESC
    """, (session["user_id"],))
    return render_template("recruiter/applications.html", applications=rows)

@app.route("/recruiter/application/<int:application_id>/status", methods=["POST"])
@role_required("recruiter")
def update_application_status(application_id):
    allowed = {"Applied", "Under Review", "Shortlisted", "Rejected", "Selected"}
    status = request.form.get("status")
    if status not in allowed:
        flash("Invalid application status.", "danger")
        return redirect(url_for("recruiter_applications"))
    owned = fetch_one("""SELECT a.id FROM applications a JOIN jobs j ON j.id=a.job_id
                         WHERE a.id=%s AND j.recruiter_id=%s""", (application_id, session["user_id"]))
    if not owned:
        flash("Application not found or not owned by you.", "danger")
    else:
        execute("UPDATE applications SET status=%s, updated_at=CURRENT_TIMESTAMP WHERE id=%s",
                (status, application_id))
        flash("Application status updated.", "success")
    return redirect(url_for("recruiter_applications"))

@app.route("/recruiter/candidate/<int:candidate_id>")
@role_required("recruiter")
def candidate_details(candidate_id):
    candidate = fetch_one("""SELECT u.id,u.name,u.email,cp.* FROM users u
                             LEFT JOIN candidate_profiles cp ON cp.user_id=u.id
                             WHERE u.id=%s AND u.role='candidate'""", (candidate_id,))
    if not candidate:
        flash("Candidate not found.", "danger")
        return redirect(url_for("recruiter_applications"))
    skills = get_candidate_skill_names(candidate_id)
    resume = fetch_one("SELECT * FROM resumes WHERE candidate_id=%s ORDER BY uploaded_at DESC LIMIT 1", (candidate_id,))
    return render_template("recruiter/candidate_details.html", candidate=candidate, skills=skills, resume=resume)

@app.route("/uploads/resumes/<path:filename>")
@login_required
def uploaded_resume(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=True)

# ---------- admin ----------
@app.route("/admin/dashboard")
@role_required("admin")
def admin_dashboard():
    stats = {
        "users": fetch_one("SELECT COUNT(*) AS n FROM users")["n"],
        "candidates": fetch_one("SELECT COUNT(*) AS n FROM users WHERE role='candidate'")["n"],
        "recruiters": fetch_one("SELECT COUNT(*) AS n FROM users WHERE role='recruiter'")["n"],
        "jobs": fetch_one("SELECT COUNT(*) AS n FROM jobs")["n"],
        "applications": fetch_one("SELECT COUNT(*) AS n FROM applications")["n"],
    }
    return render_template("admin/dashboard.html", stats=stats)

@app.route("/admin/users")
@role_required("admin")
def admin_users():
    users = fetch_all("SELECT id,name,email,role,created_at FROM users ORDER BY created_at DESC")
    return render_template("admin/users.html", users=users)

@app.route("/admin/jobs")
@role_required("admin")
def admin_jobs():
    jobs = fetch_all("""SELECT j.*, u.name AS recruiter_name FROM jobs j
                        JOIN users u ON u.id=j.recruiter_id ORDER BY j.created_at DESC""")
    return render_template("admin/jobs.html", jobs=jobs)

@app.route("/admin/jobs/delete/<int:job_id>", methods=["POST"])
@role_required("admin")
def admin_delete_job(job_id):
    execute("DELETE FROM jobs WHERE id=%s", (job_id,))
    flash("Job removed by administrator.", "success")
    return redirect(url_for("admin_jobs"))

@app.errorhandler(413)
def too_large(_):
    flash("Resume is too large. Maximum size is 5 MB.", "danger")
    return redirect(url_for("upload_resume"))

if __name__ == "__main__":
    ensure_recommendation_schema()
    app.run(debug=True)
