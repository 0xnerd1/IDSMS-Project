import bcrypt
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from db import get_db
from audit import log_action

users_bp = Blueprint("users", __name__, url_prefix="/users")


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "admin":
            flash("Administrator access required.", "danger")
            return redirect(url_for("dashboard.index"))
        return f(*args, **kwargs)
    return decorated


@users_bp.route("/")
@login_required
@admin_required
def list_users():
    db = get_db()
    users = db.execute(
        "SELECT id, username, full_name, email, role, is_active, created_at FROM users ORDER BY created_at DESC"
    ).fetchall()
    return render_template("users/list.html", users=users)


@users_bp.route("/new", methods=["GET", "POST"])
@login_required
@admin_required
def new_user():
    db = get_db()
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role", "")
        password = request.form.get("password", "")

        errors = []
        if not username:
            errors.append("Username is required.")
        if not full_name:
            errors.append("Full name is required.")
        if not email:
            errors.append("Email is required.")
        if role not in ("admin", "clinician", "lhw", "data_entry"):
            errors.append("Valid role is required.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")

        if not errors:
            existing = db.execute("SELECT id FROM users WHERE email=? OR username=?", (email, username)).fetchone()
            if existing:
                errors.append("A user with this email or username already exists.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("users/form.html", form=request.form)

        pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        db.execute(
            "INSERT INTO users (username, full_name, email, password_hash, role) VALUES (?,?,?,?,?)",
            (username, full_name, email, pw_hash, role),
        )
        db.commit()
        uid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        log_action("CREATE_USER", "user", uid, f"Created user {email}")
        flash(f"User {full_name} created successfully.", "success")
        return redirect(url_for("users.list_users"))

    return render_template("users/form.html", form={})


@users_bp.route("/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_user(user_id):
    db = get_db()
    user = db.execute(
        "SELECT id, username, full_name, email, role, is_active, patient_id FROM users WHERE id=?",
        (user_id,)
    ).fetchone()
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("users.list_users"))

    patients = db.execute(
        "SELECT id, patient_uid, name FROM patients ORDER BY name"
    ).fetchall()

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role", "")
        patient_id_raw = request.form.get("patient_id", "").strip()
        patient_id = int(patient_id_raw) if patient_id_raw else None

        errors = []
        if not full_name:
            errors.append("Full name is required.")
        if not email:
            errors.append("Email is required.")
        if role not in ("admin", "clinician", "lhw", "data_entry", "patient"):
            errors.append("Valid role is required.")

        if not errors:
            conflict = db.execute(
                "SELECT id FROM users WHERE email=? AND id!=?", (email, user_id)
            ).fetchone()
            if conflict:
                errors.append("Another account already uses this email.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("users/edit.html", user=dict(user),
                                   patients=patients, form=request.form)

        db.execute(
            "UPDATE users SET full_name=?, email=?, role=?, patient_id=? WHERE id=?",
            (full_name, email, role, patient_id, user_id)
        )
        db.commit()
        log_action("EDIT_USER", "user", user_id, f"Updated user {email}")
        flash(f"{full_name}'s account updated.", "success")
        return redirect(url_for("users.list_users"))

    return render_template("users/edit.html", user=dict(user),
                           patients=patients, form=None)


@users_bp.route("/<int:user_id>/toggle", methods=["POST"])
@login_required
@admin_required
def toggle_active(user_id):
    db = get_db()
    if user_id == current_user.id:
        flash("You cannot deactivate your own account.", "danger")
        return redirect(url_for("users.list_users"))
    user = db.execute("SELECT is_active FROM users WHERE id=?", (user_id,)).fetchone()
    if user:
        new_state = 0 if user["is_active"] else 1
        db.execute("UPDATE users SET is_active=? WHERE id=?", (new_state, user_id))
        db.commit()
        log_action("TOGGLE_USER", "user", user_id, f"Set active={new_state}")
        flash("User status updated.", "success")
    return redirect(url_for("users.list_users"))


@users_bp.route("/<int:user_id>/reset-password", methods=["POST"])
@login_required
@admin_required
def reset_password(user_id):
    db = get_db()
    new_password = request.form.get("new_password", "")
    if len(new_password) < 8:
        flash("Password must be at least 8 characters.", "danger")
        return redirect(url_for("users.list_users"))
    pw_hash = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
    db.execute("UPDATE users SET password_hash=? WHERE id=?", (pw_hash, user_id))
    db.commit()
    log_action("RESET_PASSWORD", "user", user_id)
    flash("Password reset successfully.", "success")
    return redirect(url_for("users.list_users"))
