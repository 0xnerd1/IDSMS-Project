import base64
import bcrypt
from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from db import get_db
from audit import log_action

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
MAX_SIZE = 2 * 1024 * 1024  # 2 MB


@profile_bp.route("/")
@login_required
def index():
    db = get_db()
    user = db.execute(
        "SELECT id, username, full_name, email, role, is_active, created_at, avatar FROM users WHERE id=?",
        (current_user.id,)
    ).fetchone()

    recent_activity = db.execute("""
        SELECT action, entity_type, entity_id, details, created_at
        FROM audit_logs WHERE user_id=?
        ORDER BY created_at DESC LIMIT 20
    """, (current_user.id,)).fetchall()

    my_stats = {}
    if current_user.role in ("lhw", "data_entry"):
        my_stats["patients_registered"] = db.execute(
            "SELECT COUNT(*) FROM patients WHERE created_by=?", (current_user.id,)
        ).fetchone()[0]
    if current_user.role in ("lhw", "clinician"):
        my_stats["assessments_done"] = db.execute(
            "SELECT COUNT(*) FROM assessments WHERE assessed_by=?", (current_user.id,)
        ).fetchone()[0]
        my_stats["followups_scheduled"] = db.execute(
            "SELECT COUNT(*) FROM followups WHERE scheduled_by=?", (current_user.id,)
        ).fetchone()[0]

    return render_template("profile/index.html",
        user=user, recent_activity=recent_activity, my_stats=my_stats)


@profile_bp.route("/upload-avatar", methods=["POST"])
@login_required
def upload_avatar():
    f = request.files.get("avatar")
    if not f or not f.filename:
        flash("No file selected.", "danger")
        return redirect(url_for("profile.index"))

    mime = f.mimetype
    if mime not in ALLOWED_TYPES:
        flash("Only JPEG, PNG, GIF, or WebP images are allowed.", "danger")
        return redirect(url_for("profile.index"))

    data = f.read()
    if len(data) > MAX_SIZE:
        flash("Image must be smaller than 2 MB.", "danger")
        return redirect(url_for("profile.index"))

    b64 = base64.b64encode(data).decode("utf-8")
    data_uri = f"data:{mime};base64,{b64}"

    db = get_db()
    db.execute("UPDATE users SET avatar=? WHERE id=?", (data_uri, current_user.id))
    db.commit()
    current_user.avatar = data_uri
    log_action("UPDATE_AVATAR", "user", current_user.id, "Profile picture updated")
    flash("Profile picture updated successfully.", "success")
    return redirect(url_for("profile.index"))


@profile_bp.route("/remove-avatar", methods=["POST"])
@login_required
def remove_avatar():
    db = get_db()
    db.execute("UPDATE users SET avatar=NULL WHERE id=?", (current_user.id,))
    db.commit()
    current_user.avatar = None
    log_action("REMOVE_AVATAR", "user", current_user.id, "Profile picture removed")
    flash("Profile picture removed.", "success")
    return redirect(url_for("profile.index"))


@profile_bp.route("/change-password", methods=["POST"])
@login_required
def change_password():
    db = get_db()
    current_pw = request.form.get("current_password", "")
    new_pw = request.form.get("new_password", "")
    confirm_pw = request.form.get("confirm_password", "")

    row = db.execute("SELECT password_hash FROM users WHERE id=?", (current_user.id,)).fetchone()
    if not row or not bcrypt.checkpw(current_pw.encode(), row["password_hash"].encode()):
        flash("Current password is incorrect.", "danger")
        return redirect(url_for("profile.index"))
    if len(new_pw) < 8:
        flash("New password must be at least 8 characters.", "danger")
        return redirect(url_for("profile.index"))
    if new_pw != confirm_pw:
        flash("New passwords do not match.", "danger")
        return redirect(url_for("profile.index"))

    pw_hash = bcrypt.hashpw(new_pw.encode(), bcrypt.gensalt()).decode()
    db.execute("UPDATE users SET password_hash=? WHERE id=?", (pw_hash, current_user.id))
    db.commit()
    log_action("CHANGE_PASSWORD", "user", current_user.id)
    flash("Password changed successfully.", "success")
    return redirect(url_for("profile.index"))
