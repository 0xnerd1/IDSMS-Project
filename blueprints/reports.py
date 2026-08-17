from flask import Blueprint, render_template
from flask_login import login_required, current_user
from flask import redirect, url_for, flash
from db import get_db
from phq9 import SEVERITY_KEYS, SEVERITY_DISPLAY, SEVERITY_BADGE

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def admin_or_clinician(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ("admin", "clinician"):
            flash("Access restricted to administrators and clinicians.", "danger")
            return redirect(url_for("dashboard.index"))
        return f(*args, **kwargs)
    return decorated


@reports_bp.route("/")
@login_required
@admin_or_clinician
def index():
    db = get_db()

    severity_dist = db.execute("""
        SELECT severity, COUNT(*) as cnt FROM assessments GROUP BY severity
    """).fetchall()
    severity_data = {row["severity"]: row["cnt"] for row in severity_dist}

    gender_dist_rows = db.execute("""
        SELECT p.gender, COUNT(DISTINCT p.id) as cnt FROM patients p GROUP BY p.gender
    """).fetchall()
    gender_dist = [{"gender": r["gender"], "cnt": r["cnt"]} for r in gender_dist_rows]

    age_dist_rows = db.execute("""
        SELECT
            CASE
                WHEN age BETWEEN 18 AND 25 THEN '18-25'
                WHEN age BETWEEN 26 AND 35 THEN '26-35'
                WHEN age BETWEEN 36 AND 45 THEN '36-45'
                WHEN age BETWEEN 46 AND 55 THEN '46-55'
                ELSE '56+' END as age_group,
            COUNT(*) as cnt
        FROM patients GROUP BY age_group ORDER BY age_group
    """).fetchall()
    age_dist = [{"age_group": r["age_group"], "cnt": r["cnt"]} for r in age_dist_rows]

    monthly_trend_rows = db.execute("""
        SELECT strftime('%Y-%m', assessed_at) as month, COUNT(*) as cnt,
               AVG(total_score) as avg_score
        FROM assessments
        WHERE assessed_at >= date('now', '-12 months')
        GROUP BY month ORDER BY month
    """).fetchall()
    monthly_trend = [{"month": r["month"], "cnt": r["cnt"], "avg_score": r["avg_score"]} for r in monthly_trend_rows]

    alert_stats = db.execute("""
        SELECT alert_type, status, COUNT(*) as cnt
        FROM alerts GROUP BY alert_type, status
    """).fetchall()

    referral_stats = db.execute("""
        SELECT f.name as facility_name, r.status, COUNT(*) as cnt
        FROM referrals r LEFT JOIN facilities f ON r.facility_id=f.id
        GROUP BY f.name, r.status ORDER BY cnt DESC
    """).fetchall()

    top_scorers = db.execute("""
        SELECT p.name, p.patient_uid, a.total_score, a.severity, a.assessed_at
        FROM assessments a JOIN patients p ON a.patient_id=p.id
        ORDER BY a.total_score DESC LIMIT 10
    """).fetchall()

    summary = {
        "total_patients": db.execute("SELECT COUNT(*) FROM patients").fetchone()[0],
        "total_assessments": db.execute("SELECT COUNT(*) FROM assessments").fetchone()[0],
        "pending_alerts": db.execute("SELECT COUNT(*) FROM alerts WHERE status='pending'").fetchone()[0],
        "total_referrals": db.execute("SELECT COUNT(*) FROM referrals").fetchone()[0],
        "avg_score": db.execute("SELECT AVG(total_score) FROM assessments").fetchone()[0] or 0,
        "severe_cases": db.execute(
            "SELECT COUNT(*) FROM assessments WHERE severity IN ('moderately_severe','severe')"
        ).fetchone()[0],
    }

    return render_template("reports/index.html",
        severity_data=severity_data,
        gender_dist=gender_dist,
        age_dist=age_dist,
        monthly_trend=monthly_trend,
        alert_stats=alert_stats,
        referral_stats=referral_stats,
        top_scorers=top_scorers,
        summary=summary,
        severity_keys=SEVERITY_KEYS,
        severity_display=SEVERITY_DISPLAY,
        severity_badge=SEVERITY_BADGE,
    )
