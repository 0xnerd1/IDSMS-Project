import re
import base64
import bcrypt
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from models import User
from db import get_db
from audit import log_action

auth_bp = Blueprint("auth", __name__)

REGISTERABLE_ROLES = {
    "patient": "Patient (Self-Service)",
    "clinician": "Clinician",
    "lhw": "Lady Health Worker (LHW)",
    "data_entry": "Data Entry Officer",
}

# Roles that require admin approval before login
APPROVAL_REQUIRED_ROLES = {"clinician", "lhw", "data_entry"}


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        row = User.get_by_email(email)
        if row and bcrypt.checkpw(password.encode(), row["password_hash"].encode()):
            # Check approval status
            if not row["is_active"]:
                keys = row.keys() if hasattr(row, "keys") else []
                approval_status = row["approval_status"] if "approval_status" in keys else "approved"
                if approval_status == "pending" or approval_status is None:
                    flash(
                        "Your account is pending admin approval. "
                        "You will be able to log in once an administrator reviews and approves your registration.",
                        "warning",
                    )
                elif approval_status == "rejected":
                    reason = row["rejection_reason"] or ""
                    flash(
                        f"Your registration was not approved by the administrator. "
                        + (f"Reason: {reason}" if reason else "Please contact the administrator for more information."),
                        "danger",
                    )
                else:
                    flash("Your account has been deactivated. Please contact an administrator.", "danger")
                return render_template("login.html")

            user = User(row["id"], row["username"], row["full_name"], row["email"],
                        row["role"], row["is_active"],
                        row["patient_id"] if "patient_id" in row.keys() else None)
            login_user(user)
            log_action("LOGIN", "user", row["id"], f"User {row['email']} logged in")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard.index"))
        else:
            flash("Invalid email or password.", "danger")

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", "")

        # Patient-specific fields
        age = request.form.get("age", "").strip()
        gender = request.form.get("gender", "").strip()
        contact = request.form.get("contact", "").strip()
        district = request.form.get("district", "").strip()

        # Clinician credential fields
        qualifications = request.form.get("qualifications", "").strip()
        degrees = request.form.get("degrees", "").strip()
        institution = request.form.get("institution", "").strip()
        experience_years = request.form.get("experience_years", "").strip()
        cnic_number = request.form.get("cnic_number", "").strip()
        cred_notes = request.form.get("cred_notes", "").strip()

        errors = []

        if not full_name:
            errors.append("Full name is required.")
        if not email or not re.match(r"^[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}$", email):
            errors.append("A valid email address is required.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")
        if password != confirm_password:
            errors.append("Passwords do not match.")
        if role not in REGISTERABLE_ROLES:
            errors.append("Please select a valid role.")

        if role == "patient":
            if not age:
                errors.append("Age is required for patient registration.")
            else:
                try:
                    age_int = int(age)
                    if age_int < 1 or age_int > 120:
                        errors.append("Age must be between 1 and 120.")
                except ValueError:
                    errors.append("Age must be a number.")
            if gender not in ("Male", "Female", "Other"):
                errors.append("Gender is required for patient registration.")

        if role == "clinician":
            if not qualifications:
                errors.append("Qualifications are required for clinician registration.")
            if not cnic_number:
                errors.append("CNIC number is required for clinician registration.")
            if not degrees:
                errors.append("Degree information is required for clinician registration.")

        db = get_db()

        if not errors:
            existing = db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
            if existing:
                errors.append("An account with this email already exists.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("register.html",
                                   roles=REGISTERABLE_ROLES,
                                   form=request.form)

        # Generate unique username from email
        base_username = email.split("@")[0].replace(".", "_").replace("-", "_")[:30]
        username = base_username
        counter = 1
        while db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone():
            username = f"{base_username}{counter}"
            counter += 1

        pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

        patient_id = None

        if role == "patient":
            from datetime import datetime
            year = datetime.now().year
            last = db.execute(
                "SELECT patient_uid FROM patients WHERE patient_uid LIKE ? ORDER BY id DESC LIMIT 1",
                (f"IPH-{year}-%",)
            ).fetchone()
            num = (int(last["patient_uid"].split("-")[-1]) + 1) if last else 1
            patient_uid = f"IPH-{year}-{num:04d}"

            db.execute("""
                INSERT INTO patients (patient_uid, name, age, gender, contact, district)
                VALUES (?,?,?,?,?,?)
            """, (patient_uid, full_name, int(age), gender, contact or None, district or None))
            db.commit()
            patient_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]

        # Roles requiring admin approval start as inactive/pending
        needs_approval = role in APPROVAL_REQUIRED_ROLES
        is_active_val = 0 if needs_approval else 1
        approval_status_val = "pending" if needs_approval else "approved"

        db.execute("""
            INSERT INTO users (username, full_name, email, password_hash, role,
                               patient_id, is_active, approval_status)
            VALUES (?,?,?,?,?,?,?,?)
        """, (username, full_name, email, pw_hash, role,
              patient_id, is_active_val, approval_status_val))
        db.commit()
        user_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]

        if role == "patient" and patient_id:
            db.execute("UPDATE patients SET created_by=? WHERE id=?", (user_id, patient_id))
            db.commit()

        # Save clinician credentials
        if role in ("clinician", "lhw", "data_entry"):
            # Handle CNIC image upload
            cnic_image_b64 = None
            cnic_file = request.files.get("cnic_image")
            if cnic_file and cnic_file.filename:
                cnic_data = cnic_file.read()
                if len(cnic_data) <= 5 * 1024 * 1024:
                    cnic_image_b64 = f"data:{cnic_file.mimetype};base64," + base64.b64encode(cnic_data).decode()

            cert1_b64 = None
            cert1_file = request.files.get("certificate_1")
            if cert1_file and cert1_file.filename:
                cert1_data = cert1_file.read()
                if len(cert1_data) <= 5 * 1024 * 1024:
                    cert1_b64 = f"data:{cert1_file.mimetype};base64," + base64.b64encode(cert1_data).decode()

            cert2_b64 = None
            cert2_file = request.files.get("certificate_2")
            if cert2_file and cert2_file.filename:
                cert2_data = cert2_file.read()
                if len(cert2_data) <= 5 * 1024 * 1024:
                    cert2_b64 = f"data:{cert2_file.mimetype};base64," + base64.b64encode(cert2_data).decode()

            exp_years = int(experience_years) if experience_years.isdigit() else None

            db.execute("""
                INSERT INTO clinician_credentials
                (user_id, qualifications, degrees, institution, experience_years,
                 cnic_number, cnic_image, certificate_1, certificate_2, notes)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (user_id, qualifications or None, degrees or None,
                  institution or None, exp_years,
                  cnic_number or None, cnic_image_b64,
                  cert1_b64, cert2_b64, cred_notes or None))
            db.commit()

        log_action("REGISTER", "user", user_id,
                   f"New {role} account registered: {email}")

        if needs_approval:
            flash(
                "Your registration has been submitted successfully! "
                "An administrator will review your application and you will be able to "
                "log in once approved. Thank you for registering.",
                "success",
            )
        else:
            flash("Account created successfully! Please sign in.", "success")

        return redirect(url_for("auth.login"))

    return render_template("register.html", roles=REGISTERABLE_ROLES, form={})


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    log_action("LOGOUT", "user", current_user.id)
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
