from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from db import get_db
from audit import log_action

approvals_bp = Blueprint("approvals", __name__, url_prefix="/admin/approvals")


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "admin":
            flash("Administrator access required.", "danger")
            return redirect(url_for("dashboard.index"))
        return f(*args, **kwargs)
    return decorated


@approvals_bp.route("/")
@login_required
@admin_required
def list_approvals():
    db = get_db()
    status_filter = request.args.get("status", "pending")

    where = "WHERE u.role IN ('clinician','lhw','data_entry')"
    params = []
    if status_filter == "pending":
        where += " AND (u.approval_status='pending' OR (u.approval_status IS NULL AND u.is_active=0))"
    elif status_filter == "approved":
        where += " AND u.approval_status='approved' AND u.is_active=1"
    elif status_filter == "rejected":
        where += " AND u.approval_status='rejected'"

    users = db.execute(f"""
        SELECT u.id, u.username, u.full_name, u.email, u.role,
               u.is_active, u.approval_status, u.rejection_reason, u.created_at,
               c.qualifications, c.degrees, c.institution, c.experience_years,
               c.cnic_number, c.notes as cred_notes
        FROM users u
        LEFT JOIN clinician_credentials c ON c.user_id=u.id
        {where}
        ORDER BY u.created_at DESC
    """, params).fetchall()

    pending_count = db.execute("""
        SELECT COUNT(*) FROM users
        WHERE role IN ('clinician','lhw','data_entry')
          AND (approval_status='pending' OR (approval_status IS NULL AND is_active=0))
    """).fetchone()[0]

    return render_template("admin/approvals.html",
        users=users,
        status_filter=status_filter,
        pending_count=pending_count,
    )


@approvals_bp.route("/<int:user_id>/approve", methods=["POST"])
@login_required
@admin_required
def approve(user_id):
    db = get_db()
    user = db.execute("SELECT id, full_name, email, role FROM users WHERE id=?", (user_id,)).fetchone()
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("approvals.list_approvals"))

    db.execute(
        "UPDATE users SET is_active=1, approval_status='approved', rejection_reason=NULL WHERE id=?",
        (user_id,)
    )
    db.commit()
    log_action("APPROVE_USER", "user", user_id, f"Approved {user['role']} account: {user['email']}")
    flash(f"{user['full_name']} ({user['role']}) has been approved and can now log in.", "success")
    return redirect(url_for("approvals.list_approvals"))


@approvals_bp.route("/<int:user_id>/reject", methods=["POST"])
@login_required
@admin_required
def reject(user_id):
    db = get_db()
    user = db.execute("SELECT id, full_name, email, role FROM users WHERE id=?", (user_id,)).fetchone()
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("approvals.list_approvals"))

    reason = request.form.get("reason", "").strip()

    db.execute(
        "UPDATE users SET is_active=0, approval_status='rejected', rejection_reason=? WHERE id=?",
        (reason or None, user_id)
    )
    db.commit()
    log_action("REJECT_USER", "user", user_id, f"Rejected {user['role']} account: {user['email']}. Reason: {reason}")
    flash(f"{user['full_name']}'s registration has been rejected.", "warning")
    return redirect(url_for("approvals.list_approvals"))


@approvals_bp.route("/<int:user_id>/credentials")
@login_required
@admin_required
def view_credentials(user_id):
    db = get_db()
    user = db.execute("""
        SELECT u.id, u.full_name, u.email, u.role, u.approval_status,
               c.qualifications, c.degrees, c.institution, c.experience_years,
               c.cnic_number, c.cnic_image, c.certificate_1, c.certificate_2, c.notes as cred_notes
        FROM users u
        LEFT JOIN clinician_credentials c ON c.user_id=u.id
        WHERE u.id=?
    """, (user_id,)).fetchone()
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("approvals.list_approvals"))
    return render_template("admin/credentials.html", user=user)
