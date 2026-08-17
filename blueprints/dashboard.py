from flask import Blueprint, render_template
from flask_login import login_required, current_user
from db import get_db

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    db = get_db()
    role = current_user.role
    uid = current_user.id

    # --- Shared global stats ---
    stats = {
        "total_patients": db.execute("SELECT COUNT(*) FROM patients").fetchone()[0],
        "total_assessments": db.execute("SELECT COUNT(*) FROM assessments").fetchone()[0],
        "pending_alerts": db.execute("SELECT COUNT(*) FROM alerts WHERE status='pending'").fetchone()[0],
        "pending_referrals": db.execute("SELECT COUNT(*) FROM referrals WHERE status='pending'").fetchone()[0],
    }

    severity_counts = db.execute("SELECT severity, COUNT(*) as cnt FROM assessments GROUP BY severity").fetchall()
    severity_data = {r["severity"]: r["cnt"] for r in severity_counts}

    monthly_counts_rows = db.execute("""
        SELECT strftime('%Y-%m', assessed_at) as month, COUNT(*) as cnt
        FROM assessments WHERE assessed_at >= date('now', '-6 months')
        GROUP BY month ORDER BY month
    """).fetchall()
    monthly_counts = [{"month": r["month"], "cnt": r["cnt"]} for r in monthly_counts_rows]

    # --- ADMIN-specific ---
    admin_data = {}
    if role == "admin":
        admin_data["total_users"] = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        admin_data["total_facilities"] = db.execute("SELECT COUNT(*) FROM facilities").fetchone()[0]
        admin_data["active_users"] = db.execute("SELECT COUNT(*) FROM users WHERE is_active=1").fetchone()[0]
        admin_data["severe_cases"] = db.execute(
            "SELECT COUNT(*) FROM assessments WHERE severity IN ('moderately_severe','severe')"
        ).fetchone()[0]
        admin_data["suicidal_alerts"] = db.execute(
            "SELECT COUNT(*) FROM alerts WHERE alert_type='suicidal_ideation' AND status='pending'"
        ).fetchone()[0]
        admin_data["recent_audit"] = db.execute("""
            SELECT al.action, al.entity_type, al.details, al.created_at,
                   u.full_name as user_name
            FROM audit_logs al LEFT JOIN users u ON al.user_id=u.id
            ORDER BY al.created_at DESC LIMIT 8
        """).fetchall()
        admin_data["user_breakdown"] = db.execute("""
            SELECT role, COUNT(*) as cnt FROM users WHERE is_active=1 GROUP BY role
        """).fetchall()
        admin_data["referral_breakdown"] = db.execute("""
            SELECT status, COUNT(*) as cnt FROM referrals GROUP BY status
        """).fetchall()
        admin_data["pending_alerts_list"] = db.execute("""
            SELECT a.*, p.name as patient_name, p.patient_uid
            FROM alerts a JOIN patients p ON a.patient_id=p.id
            WHERE a.status='pending'
            ORDER BY CASE a.alert_type WHEN 'suicidal_ideation' THEN 0 ELSE 1 END, a.created_at DESC
            LIMIT 6
        """).fetchall()
        admin_data["gender_dist"] = [
            {"gender": r["gender"], "cnt": r["cnt"]}
            for r in db.execute("SELECT gender, COUNT(*) as cnt FROM patients GROUP BY gender").fetchall()
        ]
        admin_data["age_dist"] = [
            {"age_group": r["age_group"], "cnt": r["cnt"]}
            for r in db.execute("""
                SELECT CASE WHEN age<26 THEN '18-25' WHEN age<36 THEN '26-35'
                            WHEN age<46 THEN '36-45' WHEN age<56 THEN '46-55' ELSE '56+' END as age_group,
                       COUNT(*) as cnt FROM patients GROUP BY age_group ORDER BY age_group
            """).fetchall()
        ]

    # --- CLINICIAN-specific ---
    clinician_data = {}
    if role == "clinician":
        clinician_data["my_assessments"] = db.execute(
            "SELECT COUNT(*) FROM assessments WHERE assessed_by=?", (uid,)
        ).fetchone()[0]
        clinician_data["my_referrals"] = db.execute(
            "SELECT COUNT(*) FROM referrals WHERE referred_by=?", (uid,)
        ).fetchone()[0]
        clinician_data["critical_alerts"] = db.execute(
            "SELECT COUNT(*) FROM alerts WHERE alert_type='suicidal_ideation' AND status='pending'"
        ).fetchone()[0]
        clinician_data["pending_alerts_list"] = db.execute("""
            SELECT a.*, p.name as patient_name, p.patient_uid
            FROM alerts a JOIN patients p ON a.patient_id=p.id
            WHERE a.status='pending'
            ORDER BY CASE a.alert_type WHEN 'suicidal_ideation' THEN 0 ELSE 1 END, a.created_at DESC
            LIMIT 6
        """).fetchall()
        clinician_data["recent_assessments"] = db.execute("""
            SELECT a.*, p.name as patient_name, p.patient_uid
            FROM assessments a JOIN patients p ON a.patient_id=p.id
            WHERE a.assessed_by=?
            ORDER BY a.assessed_at DESC LIMIT 8
        """, (uid,)).fetchall()
        clinician_data["upcoming_followups"] = db.execute("""
            SELECT f.*, p.name as patient_name, p.patient_uid
            FROM followups f JOIN patients p ON f.patient_id=p.id
            WHERE f.status='scheduled' AND f.scheduled_date <= date('now', '+14 days')
            ORDER BY f.scheduled_date ASC LIMIT 6
        """).fetchall()
        clinician_data["severity_week"] = db.execute("""
            SELECT severity, COUNT(*) as cnt FROM assessments
            WHERE assessed_at >= date('now', '-7 days') GROUP BY severity
        """).fetchall()

    # --- LHW-specific ---
    lhw_data = {}
    if role == "lhw":
        lhw_data["my_patients"] = db.execute(
            "SELECT COUNT(*) FROM patients WHERE created_by=?", (uid,)
        ).fetchone()[0]
        lhw_data["my_assessments"] = db.execute(
            "SELECT COUNT(*) FROM assessments WHERE assessed_by=?", (uid,)
        ).fetchone()[0]
        lhw_data["my_followups_pending"] = db.execute(
            "SELECT COUNT(*) FROM followups WHERE scheduled_by=? AND status='scheduled'", (uid,)
        ).fetchone()[0]
        lhw_data["my_followups_missed"] = db.execute(
            "SELECT COUNT(*) FROM followups WHERE scheduled_by=? AND status='missed'", (uid,)
        ).fetchone()[0]
        lhw_data["upcoming_followups"] = db.execute("""
            SELECT f.*, p.name as patient_name, p.patient_uid, p.age, p.gender
            FROM followups f JOIN patients p ON f.patient_id=p.id
            WHERE f.scheduled_by=? AND f.status='scheduled'
            ORDER BY f.scheduled_date ASC LIMIT 8
        """, (uid,)).fetchall()
        lhw_data["my_recent_assessments"] = db.execute("""
            SELECT a.*, p.name as patient_name, p.patient_uid, p.age
            FROM assessments a JOIN patients p ON a.patient_id=p.id
            WHERE a.assessed_by=?
            ORDER BY a.assessed_at DESC LIMIT 6
        """, (uid,)).fetchall()
        lhw_data["my_patients_list"] = db.execute("""
            SELECT p.*,
              (SELECT total_score FROM assessments WHERE patient_id=p.id ORDER BY assessed_at DESC LIMIT 1) as latest_score,
              (SELECT severity FROM assessments WHERE patient_id=p.id ORDER BY assessed_at DESC LIMIT 1) as latest_severity
            FROM patients p WHERE p.created_by=?
            ORDER BY p.created_at DESC LIMIT 10
        """, (uid,)).fetchall()
        lhw_data["my_severity_data"] = {
            r["severity"]: r["cnt"]
            for r in db.execute("""
                SELECT a.severity, COUNT(*) as cnt FROM assessments a
                WHERE a.assessed_by=? GROUP BY a.severity
            """, (uid,)).fetchall()
        }

    # --- DATA ENTRY-specific ---
    data_entry_data = {}
    if role == "data_entry":
        data_entry_data["my_registrations"] = db.execute(
            "SELECT COUNT(*) FROM patients WHERE created_by=?", (uid,)
        ).fetchone()[0]
        data_entry_data["recent_registered"] = db.execute("""
            SELECT p.* FROM patients p WHERE p.created_by=?
            ORDER BY p.created_at DESC LIMIT 10
        """, (uid,)).fetchall()
        data_entry_data["today_count"] = db.execute(
            "SELECT COUNT(*) FROM patients WHERE created_by=? AND DATE(created_at)=DATE('now')",
            (uid,)
        ).fetchone()[0]

    # --- PATIENT self-service ---
    patient_data = {}
    if role == "patient" and current_user.patient_id:
        pid = current_user.patient_id
        patient_data["my_record"] = db.execute(
            "SELECT * FROM patients WHERE id=?", (pid,)
        ).fetchone()
        patient_data["total_assessments"] = db.execute(
            "SELECT COUNT(*) FROM assessments WHERE patient_id=?", (pid,)
        ).fetchone()[0]
        patient_data["latest_assessment"] = db.execute("""
            SELECT * FROM assessments WHERE patient_id=? ORDER BY assessed_at DESC LIMIT 1
        """, (pid,)).fetchone()
        patient_data["assessment_history"] = db.execute("""
            SELECT * FROM assessments WHERE patient_id=? ORDER BY assessed_at DESC LIMIT 8
        """, (pid,)).fetchall()
        patient_data["upcoming_followups"] = db.execute("""
            SELECT f.*, p.name as patient_name
            FROM followups f JOIN patients p ON f.patient_id=p.id
            WHERE f.patient_id=? AND f.status='scheduled'
            ORDER BY f.scheduled_date ASC LIMIT 5
        """, (pid,)).fetchall()
        patient_data["nearby_facilities"] = db.execute("""
            SELECT * FROM facilities ORDER BY name LIMIT 6
        """).fetchall()

    # Pending alerts (shared for non-admin roles that don't have own list)
    recent_alerts = db.execute("""
        SELECT a.*, p.name as patient_name, p.patient_uid
        FROM alerts a JOIN patients p ON a.patient_id=p.id
        WHERE a.status='pending'
        ORDER BY a.created_at DESC LIMIT 5
    """).fetchall()

    recent_assessments = db.execute("""
        SELECT a.*, p.name as patient_name, p.patient_uid, u.full_name as assessor
        FROM assessments a JOIN patients p ON a.patient_id=p.id
        LEFT JOIN users u ON a.assessed_by=u.id
        ORDER BY a.assessed_at DESC LIMIT 8
    """).fetchall()

    followups_due = db.execute("""
        SELECT f.*, p.name as patient_name, p.patient_uid
        FROM followups f JOIN patients p ON f.patient_id=p.id
        WHERE f.status='scheduled' AND f.scheduled_date <= date('now', '+7 days')
        ORDER BY f.scheduled_date ASC LIMIT 5
    """).fetchall()

    return render_template("dashboard.html",
        stats=stats,
        severity_data=severity_data,
        monthly_counts=monthly_counts,
        recent_alerts=recent_alerts,
        recent_assessments=recent_assessments,
        followups_due=followups_due,
        admin_data=admin_data,
        clinician_data=clinician_data,
        lhw_data=lhw_data,
        data_entry_data=data_entry_data,
        patient_data=patient_data,
    )
