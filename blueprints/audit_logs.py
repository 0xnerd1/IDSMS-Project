from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
from flask import redirect, url_for, flash
from db import get_db

audit_bp = Blueprint("audit", __name__, url_prefix="/audit")


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "admin":
            flash("Administrator access required.", "danger")
            return redirect(url_for("dashboard.index"))
        return f(*args, **kwargs)
    return decorated


@audit_bp.route("/")
@login_required
@admin_required
def list_logs():
    db = get_db()
    page = max(1, int(request.args.get("page", 1)))
    per_page = 50
    offset = (page - 1) * per_page
    action_filter = request.args.get("action", "").strip()
    user_filter = request.args.get("user_id", "")

    where = "WHERE 1=1"
    params = []
    if action_filter:
        where += " AND al.action LIKE ?"
        params.append(f"%{action_filter}%")
    if user_filter:
        where += " AND al.user_id=?"
        params.append(int(user_filter))

    total = db.execute(f"SELECT COUNT(*) FROM audit_logs al {where}", params).fetchone()[0]
    logs = db.execute(f"""
        SELECT al.*, u.full_name as user_name, u.email as user_email
        FROM audit_logs al
        LEFT JOIN users u ON al.user_id=u.id
        {where}
        ORDER BY al.created_at DESC LIMIT ? OFFSET ?
    """, params + [per_page, offset]).fetchall()

    users = db.execute("SELECT id, full_name, email FROM users ORDER BY full_name").fetchall()

    return render_template("audit/list.html",
        logs=logs,
        users=users,
        action_filter=action_filter,
        user_filter=user_filter,
        page=page, total=total, per_page=per_page,
    )
