from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from db import get_db
from audit import log_action

alerts_bp = Blueprint("alerts", __name__, url_prefix="/alerts")


@alerts_bp.route("/")
@login_required
def list_alerts():
    db = get_db()
    status = request.args.get("status", "")
    page = max(1, int(request.args.get("page", 1)))
    per_page = 20
    offset = (page - 1) * per_page

    where = "WHERE 1=1"
    params = []
    if status:
        where += " AND a.status=?"
        params.append(status)

    total = db.execute(f"SELECT COUNT(*) FROM alerts a {where}", params).fetchone()[0]
    alerts = db.execute(f"""
        SELECT a.*, p.name as patient_name, p.patient_uid,
               u1.full_name as ack_by_name, u2.full_name as res_by_name
        FROM alerts a
        JOIN patients p ON a.patient_id=p.id
        LEFT JOIN users u1 ON a.acknowledged_by=u1.id
        LEFT JOIN users u2 ON a.resolved_by=u2.id
        {where}
        ORDER BY
            CASE a.status WHEN 'pending' THEN 0 WHEN 'acknowledged' THEN 1 ELSE 2 END,
            a.created_at DESC
        LIMIT ? OFFSET ?
    """, params + [per_page, offset]).fetchall()

    return render_template("alerts/list.html",
        alerts=alerts, status_filter=status,
        page=page, total=total, per_page=per_page,
    )


@alerts_bp.route("/<int:alert_id>/acknowledge", methods=["POST"])
@login_required
def acknowledge(alert_id):
    db = get_db()
    db.execute(
        "UPDATE alerts SET status='acknowledged', acknowledged_by=?, updated_at=datetime('now') WHERE id=? AND status='pending'",
        (current_user.id, alert_id),
    )
    db.commit()
    log_action("ACKNOWLEDGE_ALERT", "alert", alert_id)
    flash("Alert acknowledged.", "success")
    return redirect(request.referrer or url_for("alerts.list_alerts"))


@alerts_bp.route("/<int:alert_id>/resolve", methods=["POST"])
@login_required
def resolve(alert_id):
    db = get_db()
    db.execute(
        "UPDATE alerts SET status='resolved', resolved_by=?, updated_at=datetime('now') WHERE id=? AND status!='resolved'",
        (current_user.id, alert_id),
    )
    db.commit()
    log_action("RESOLVE_ALERT", "alert", alert_id)
    flash("Alert resolved.", "success")
    return redirect(request.referrer or url_for("alerts.list_alerts"))
