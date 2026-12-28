import os
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from dotenv import load_dotenv
from werkzeug.security import check_password_hash, generate_password_hash
from database import get_db, init_db
from gmail_service import make_flow, save_credentials, fetch_recent_messages, disconnect_gmail
from email_parser import parse_job_email

load_dotenv()
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-development-secret")
login_manager = LoginManager(app)
login_manager.login_view = "login"
STATUSES = ["Applied", "Assessment", "Interview", "Selected", "Offer", "Rejected", "On Hold"]

class User(UserMixin):
    def __init__(self, row):
        self.id = row["id"]
        self.name = row["name"]
        self.email = row["email"]

@login_manager.user_loader
def load_user(user_id):
    with get_db() as db:
        row = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return User(row) if row else None

@app.context_processor
def inject_globals():
    return {"STATUSES": STATUSES}

@app.route("/")
def index():
    return redirect(url_for("dashboard") if current_user.is_authenticated else url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, email, password = request.form.get("name","").strip(), request.form.get("email","").strip().lower(), request.form.get("password","")
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email and a password of at least 8 characters.", "danger")
        else:
            try:
                with get_db() as db:
                    cur = db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                                     (name, email, generate_password_hash(password)))
                    user_id = cur.lastrowid
                with get_db() as db:
                    row = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
                login_user(User(row))
                return redirect(url_for("dashboard"))
            except Exception:
                flash("That email may already be registered.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip().lower()
        with get_db() as db:
            row = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if row and check_password_hash(row["password_hash"], request.form.get("password","")):
            login_user(User(row))
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    with get_db() as db:
        apps = db.execute("SELECT * FROM applications WHERE user_id=? ORDER BY id DESC", (current_user.id,)).fetchall()
        pending = db.execute("SELECT COUNT(*) n FROM processed_emails WHERE user_id=? AND decision='Pending'", (current_user.id,)).fetchone()["n"]
        counts = {s: 0 for s in STATUSES}
        for row in db.execute("SELECT status, COUNT(*) n FROM applications WHERE user_id=? GROUP BY status", (current_user.id,)):
            counts[row["status"]] = row["n"]
        total = len(apps)
    return render_template("dashboard.html", apps=apps[:5], counts=counts, total=total, pending=pending)

@app.route("/applications")
@login_required
def applications():
    q = request.args.get("q","").strip()
    status = request.args.get("status","")
    sql = "SELECT * FROM applications WHERE user_id=?"
    params = [current_user.id]
    if q:
        sql += " AND (company LIKE ? OR role LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    if status in STATUSES:
        sql += " AND status=?"
        params.append(status)
    sql += " ORDER BY id DESC"
    with get_db() as db:
        rows = db.execute(sql, params).fetchall()
    return render_template("applications.html", apps=rows, q=q, selected_status=status)

@app.route("/applications/new", methods=["GET","POST"])
@app.route("/applications/<int:app_id>/edit", methods=["GET","POST"])
@login_required
def application_form(app_id=None):
    item = None
    if app_id:
        with get_db() as db:
            item = db.execute("SELECT * FROM applications WHERE id=? AND user_id=?", (app_id,current_user.id)).fetchone()
        if not item:
            flash("Application not found.", "danger")
            return redirect(url_for("applications"))
    if request.method == "POST":
        company, role = request.form.get("company","").strip(), request.form.get("role","").strip()
        if not company or not role:
            flash("Company and role are required.", "danger")
        else:
            values = (company, role, request.form.get("job_link",""), request.form.get("location",""),
                      request.form.get("applied_date",""), request.form.get("status","Applied"),
                      request.form.get("notes",""))
            with get_db() as db:
                if app_id:
                    old = db.execute("SELECT status FROM applications WHERE id=? AND user_id=?", (app_id,current_user.id)).fetchone()
                    db.execute("""UPDATE applications SET company=?,role=?,job_link=?,location=?,applied_date=?,status=?,notes=?
                                  WHERE id=? AND user_id=?""", values + (app_id,current_user.id))
                    if old and old["status"] != values[5]:
                        db.execute("INSERT INTO status_history(user_id,application_id,old_status,new_status,source) VALUES(?,?,?,?,?)",
                                   (current_user.id,app_id,old["status"],values[5],"Manual"))
                else:
                    cur = db.execute("""INSERT INTO applications(user_id,company,role,job_link,location,applied_date,status,notes)
                                        VALUES(?,?,?,?,?,?,?,?)""", (current_user.id,) + values)
                    db.execute("INSERT INTO status_history(user_id,application_id,old_status,new_status,source) VALUES(?,?,?,?,?)",
                               (current_user.id,cur.lastrowid,None,values[5],"Manual"))
            flash("Application saved.", "success")
            return redirect(url_for("applications"))
    return render_template("application_form.html", item=item)

@app.route("/applications/<int:app_id>/delete", methods=["POST"])
@login_required
def delete_application(app_id):
    with get_db() as db:
        db.execute("DELETE FROM applications WHERE id=? AND user_id=?", (app_id,current_user.id))
    flash("Application deleted.", "success")
    return redirect(url_for("applications"))

@app.route("/interviews", methods=["GET","POST"])
@login_required
def interviews():
    if request.method == "POST":
        with get_db() as db:
            db.execute("""INSERT INTO interviews(user_id,application_id,interview_date,interview_type,details)
                          VALUES(?,?,?,?,?)""", (current_user.id, request.form.get("application_id") or None,
                          request.form.get("interview_date",""), request.form.get("interview_type",""),
                          request.form.get("details","")))
    with get_db() as db:
        rows = db.execute("""SELECT i.*, a.company, a.role FROM interviews i
                             LEFT JOIN applications a ON a.id=i.application_id
                             WHERE i.user_id=? ORDER BY i.interview_date""", (current_user.id,)).fetchall()
        apps = db.execute("SELECT id,company,role FROM applications WHERE user_id=?", (current_user.id,)).fetchall()
    return render_template("interviews.html", interviews=rows, apps=apps)

@app.route("/gmail")
@login_required
def gmail_settings():
    with get_db() as db:
        connected = db.execute("SELECT 1 FROM gmail_accounts WHERE user_id=?", (current_user.id,)).fetchone() is not None
    return render_template("gmail_settings.html", connected=connected)

@app.route("/gmail/connect")
@login_required
def gmail_connect():
    try:
        flow = make_flow(url_for("gmail_callback", _external=True))
        authorization_url, state = flow.authorization_url(access_type="offline", include_granted_scopes="true", prompt="consent")
        session["oauth_state"] = state
        return redirect(authorization_url)
    except Exception as e:
        flash(str(e), "danger")
        return redirect(url_for("gmail_settings"))

@app.route("/gmail/callback")
@login_required
def gmail_callback():
    try:
        state = session.pop("oauth_state", None)
        if not state or request.args.get("state") != state:
            raise RuntimeError("OAuth state validation failed. Please connect Gmail again.")
        flow = make_flow(url_for("gmail_callback", _external=True))
        flow.fetch_token(authorization_response=request.url)
        save_credentials(current_user.id, flow.credentials)
        flash("Gmail connected securely.", "success")
    except Exception as e:
        flash(f"Gmail connection failed: {e}", "danger")
    return redirect(url_for("gmail_settings"))

@app.route("/gmail/disconnect", methods=["POST"])
@login_required
def gmail_disconnect():
    disconnect_gmail(current_user.id)
    flash("Gmail disconnected.", "success")
    return redirect(url_for("gmail_settings"))

@app.route("/gmail/scan", methods=["POST"])
@login_required
def gmail_scan():
    try:
        messages = fetch_recent_messages(current_user.id, 50)
        added = 0
        with get_db() as db:
            for msg in messages:
                parsed = parse_job_email(
    msg["subject"],
    msg["sender"],
    msg["body"],
    msg["snippet"],
    msg.get("recipient", ""),
    msg.get("direction", "received")
)
                if not parsed["status"]:
                    continue
                exists = db.execute("SELECT 1 FROM processed_emails WHERE user_id=? AND gmail_message_id=?",
                                    (current_user.id,msg["id"])).fetchone()
                if exists:
                    continue
                db.execute("""INSERT INTO processed_emails(user_id,gmail_message_id,subject,sender,received_at,
                              suggested_status,suggested_company,suggested_role,suggested_interview_date,snippet)
                              VALUES(?,?,?,?,?,?,?,?,?,?)""",
                           (current_user.id,msg["id"],msg["subject"],msg["sender"],msg["date"],
                            parsed["status"],parsed["company"],parsed["role"],parsed["interview_date"],msg["snippet"]))
                added += 1
        flash(f"Scan complete. {added} new email update(s) need your review.", "success")
    except Exception as e:
        flash(f"Could not scan Gmail: {e}", "danger")
    return redirect(url_for("review_emails"))

@app.route("/emails/review")
@login_required
def review_emails():
    with get_db() as db:
        rows = db.execute("SELECT * FROM processed_emails WHERE user_id=? ORDER BY id DESC", (current_user.id,)).fetchall()
        apps = db.execute("SELECT id,company,role FROM applications WHERE user_id=? ORDER BY company", (current_user.id,)).fetchall()
    return render_template("review_emails.html", emails=rows, apps=apps)

@app.route("/emails/<int:email_id>/approve", methods=["POST"])
@login_required
def approve_email(email_id):
    with get_db() as db:
        email = db.execute("SELECT * FROM processed_emails WHERE id=? AND user_id=?", (email_id,current_user.id)).fetchone()
        if not email or email["decision"] != "Pending":
            flash("Email suggestion not found or already reviewed.", "warning")
            return redirect(url_for("review_emails"))
        app_id = request.form.get("application_id", type=int)
        if app_id:
            application = db.execute("SELECT * FROM applications WHERE id=? AND user_id=?", (app_id,current_user.id)).fetchone()
            if not application:
                flash("Invalid application selected.", "danger")
                return redirect(url_for("review_emails"))
            new_status = request.form.get("status") or email["suggested_status"]
            db.execute("UPDATE applications SET status=? WHERE id=? AND user_id=?", (new_status,app_id,current_user.id))
            if new_status != application["status"]:
                db.execute("INSERT INTO status_history(user_id,application_id,old_status,new_status,source) VALUES(?,?,?,?,?)",
                           (current_user.id,app_id,application["status"],new_status,"Gmail review"))
            if email["suggested_interview_date"]:
                db.execute("INSERT INTO interviews(user_id,application_id,interview_date,interview_type,details) VALUES(?,?,?,?,?)",
                           (current_user.id,app_id,email["suggested_interview_date"],"From Gmail",email["subject"]))
        else:
            company = (email["suggested_company"] or "").strip()
            role = (email["suggested_role"] or "").strip()
            if not company:
                company = request.form.get("new_company","").strip()
            if not role:
                role = request.form.get("new_role","").strip()
            if not company or not role:
                flash("Select an existing application or enter both company and role.", "danger")
                return redirect(url_for("review_emails"))
            new_status = request.form.get("status") or email["suggested_status"]
            cur = db.execute("""INSERT INTO applications(user_id,company,role,status,applied_date,notes)
                                VALUES(?,?,?,?,?,?)""",
                             (current_user.id,company,role,new_status,datetime.now().date().isoformat(),
                              "Created from reviewed Gmail message"))
            app_id = cur.lastrowid
            db.execute("INSERT INTO status_history(user_id,application_id,old_status,new_status,source) VALUES(?,?,?,?,?)",
                       (current_user.id,app_id,None,new_status,"Gmail review"))
            if email["suggested_interview_date"]:
                db.execute("INSERT INTO interviews(user_id,application_id,interview_date,interview_type,details) VALUES(?,?,?,?,?)",
                           (current_user.id,app_id,email["suggested_interview_date"],"From Gmail",email["subject"]))
        db.execute("UPDATE processed_emails SET decision='Approved', application_id=? WHERE id=? AND user_id=?",
                   (app_id,email_id,current_user.id))
    flash("Email update approved and application updated.", "success")
    return redirect(url_for("review_emails"))

@app.route("/emails/<int:email_id>/ignore", methods=["POST"])
@login_required
def ignore_email(email_id):
    with get_db() as db:
        db.execute("UPDATE processed_emails SET decision='Ignored' WHERE id=? AND user_id=?",
                   (email_id,current_user.id))
    return redirect(url_for("review_emails"))

@app.route("/applications/export")
@login_required
def export_csv():
    import csv, io
    from flask import Response
    with get_db() as db:
        rows = db.execute("SELECT company,role,job_link,location,applied_date,status,notes FROM applications WHERE user_id=?",
                          (current_user.id,)).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Company","Role","Job link","Location","Applied date","Status","Notes"])
    writer.writerows([tuple(r) for r in rows])
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition":"attachment; filename=jobtrack_applications.csv"})

if __name__ == "__main__":
    init_db()
    app.run(debug=os.getenv("FLASK_DEBUG","0") == "1")
