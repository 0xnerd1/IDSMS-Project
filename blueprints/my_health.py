from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from db import get_db
from audit import log_action
from phq9 import (
    PHQ9_QUESTIONS, GAD7_QUESTIONS, FUNCTIONAL_QUESTION, FUNCTIONAL_OPTIONS,
    ANSWER_OPTIONS, SLEEP_OPTIONS, ACTIVITY_OPTIONS, SUPPORT_OPTIONS,
    LIFE_EVENT_OPTIONS, SUBSTANCE_OPTIONS,
    compute_severity, compute_gad7_severity, needs_alert,
    SEVERITY_BADGE, SEVERITY_DISPLAY, GAD7_SEVERITY_BADGE, GAD7_SEVERITY_DISPLAY,
)

my_health_bp = Blueprint("my_health", __name__, url_prefix="/my-health")


def _ensure_patient_record():
    """Auto-create a minimal patient record for a patient user who doesn't have one yet."""
    from datetime import datetime
    db = get_db()
    year = datetime.now().year
    last = db.execute(
        "SELECT patient_uid FROM patients WHERE patient_uid LIKE ? ORDER BY id DESC LIMIT 1",
        (f"IPH-{year}-%",)
    ).fetchone()
    num = (int(last["patient_uid"].split("-")[-1]) + 1) if last else 1
    patient_uid = f"IPH-{year}-{num:04d}"
    db.execute(
        "INSERT INTO patients (patient_uid, name, age, gender, created_by) VALUES (?,?,?,?,?)",
        (patient_uid, current_user.full_name, None, None, current_user.id)
    )
    db.commit()
    patient_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
    db.execute("UPDATE users SET patient_id=? WHERE id=?", (patient_id, current_user.id))
    db.commit()


def patient_required(f):
    from functools import wraps
    from flask import request as flask_request
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if current_user.role != "patient":
            flash("This section is only for patients.", "danger")
            return redirect(url_for("dashboard.index"))
        if not current_user.patient_id:
            _ensure_patient_record()
            return redirect(flask_request.url)
        return f(*args, **kwargs)
    return decorated


@my_health_bp.route("/")
@login_required
@patient_required
def index():
    db = get_db()
    pid = current_user.patient_id

    patient = db.execute("SELECT * FROM patients WHERE id=?", (pid,)).fetchone()

    assessments = db.execute("""
        SELECT * FROM assessments WHERE patient_id=?
        ORDER BY assessed_at DESC LIMIT 10
    """, (pid,)).fetchall()

    latest = assessments[0] if assessments else None

    followups = db.execute("""
        SELECT f.*, p.name as patient_name
        FROM followups f JOIN patients p ON f.patient_id=p.id
        WHERE f.patient_id=? AND f.status='scheduled'
        ORDER BY f.scheduled_date ASC LIMIT 5
    """, (pid,)).fetchall()

    alerts = db.execute("""
        SELECT * FROM alerts WHERE patient_id=? AND status='pending'
        ORDER BY created_at DESC LIMIT 5
    """, (pid,)).fetchall()

    facilities = db.execute("SELECT * FROM facilities ORDER BY name LIMIT 6").fetchall()

    total_assessments = len(assessments)

    score_history = db.execute("""
        SELECT total_score, severity, gad7_score, anxiety_severity, assessed_at
        FROM assessments WHERE patient_id=?
        ORDER BY assessed_at ASC LIMIT 10
    """, (pid,)).fetchall()

    return render_template("my_health/index.html",
        patient=patient,
        latest=latest,
        assessments=assessments,
        followups=followups,
        alerts=alerts,
        facilities=facilities,
        total_assessments=total_assessments,
        score_history=score_history,
        SEVERITY_BADGE=SEVERITY_BADGE,
        SEVERITY_DISPLAY=SEVERITY_DISPLAY,
        GAD7_SEVERITY_BADGE=GAD7_SEVERITY_BADGE,
        GAD7_SEVERITY_DISPLAY=GAD7_SEVERITY_DISPLAY,
    )


@my_health_bp.route("/assessment/new", methods=["GET", "POST"])
@login_required
@patient_required
def new_assessment():
    db = get_db()
    pid = current_user.patient_id
    patient = db.execute(
        "SELECT id, patient_uid, name, age, gender, district FROM patients WHERE id=?", (pid,)
    ).fetchone()

    if not patient:
        flash("Patient record not found.", "danger")
        return redirect(url_for("my_health.index"))

    if request.method == "POST":
        errors = []
        phq_answers = []
        for i in range(1, 10):
            val = request.form.get(f"phq{i}", "")
            if val == "":
                errors.append(f"Please answer question {i} of PHQ-9.")
            else:
                phq_answers.append(int(val))

        gad_answers = []
        for i in range(1, 8):
            val = request.form.get(f"gad{i}", "0")
            gad_answers.append(int(val) if val != "" else 0)

        functional = request.form.get("functional_impairment", "0")
        functional = int(functional) if functional != "" else 0

        sleep_hours = request.form.get("sleep_hours", "")
        physical_activity = request.form.get("physical_activity", "")
        social_support = request.form.get("social_support", "")
        life_events = request.form.get("life_events", "")
        substance_use = request.form.get("substance_use", "")
        notes = request.form.get("notes", "").strip()

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("my_health/assessment_form.html",
                questions=PHQ9_QUESTIONS, gad7_questions=GAD7_QUESTIONS,
                functional_question=FUNCTIONAL_QUESTION, functional_options=FUNCTIONAL_OPTIONS,
                options=ANSWER_OPTIONS,
                sleep_options=SLEEP_OPTIONS, activity_options=ACTIVITY_OPTIONS,
                support_options=SUPPORT_OPTIONS, life_event_options=LIFE_EVENT_OPTIONS,
                substance_options=SUBSTANCE_OPTIONS,
                patient=patient, form=request.form)

        total = sum(phq_answers)
        severity = compute_severity(total)
        gad_score = sum(gad_answers)
        anxiety_severity = compute_gad7_severity(gad_score)

        db.execute("""
            INSERT INTO assessments
            (patient_id, assessed_by,
             q1,q2,q3,q4,q5,q6,q7,q8,q9, total_score, severity,
             gad7_q1,gad7_q2,gad7_q3,gad7_q4,gad7_q5,gad7_q6,gad7_q7,
             gad7_score, anxiety_severity,
             functional_impairment,
             sleep_hours, physical_activity, social_support, life_events, substance_use, notes)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            pid, current_user.id,
            *phq_answers, total, severity,
            *gad_answers, gad_score, anxiety_severity,
            functional,
            sleep_hours or None, physical_activity or None,
            social_support or None, life_events or None, substance_use or None,
            notes or None,
        ))
        db.commit()
        a_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]

        alert_list = needs_alert(total, phq_answers[8])
        for alert in alert_list:
            db.execute("""
                INSERT INTO alerts (patient_id, assessment_id, alert_type, message, created_by)
                VALUES (?,?,?,?,?)
            """, (pid, a_id, alert["type"], alert["message"], current_user.id))
        db.commit()

        log_action("SELF_ASSESSMENT", "assessment", a_id,
                   f"Self-assessment PHQ-9={total}/{severity}, GAD-7={gad_score}/{anxiety_severity}")

        if alert_list:
            flash(f"Assessment saved. {len(alert_list)} clinical alert(s) have been raised — a clinician will follow up.", "warning")
        else:
            flash("Your assessment has been saved successfully.", "success")

        return redirect(url_for("my_health.view_assessment", assessment_id=a_id))

    return render_template("my_health/assessment_form.html",
        questions=PHQ9_QUESTIONS, gad7_questions=GAD7_QUESTIONS,
        functional_question=FUNCTIONAL_QUESTION, functional_options=FUNCTIONAL_OPTIONS,
        options=ANSWER_OPTIONS,
        sleep_options=SLEEP_OPTIONS, activity_options=ACTIVITY_OPTIONS,
        support_options=SUPPORT_OPTIONS, life_event_options=LIFE_EVENT_OPTIONS,
        substance_options=SUBSTANCE_OPTIONS,
        patient=patient, form={})


@my_health_bp.route("/assessment/<int:assessment_id>")
@login_required
@patient_required
def view_assessment(assessment_id):
    db = get_db()
    pid = current_user.patient_id

    assessment = db.execute("""
        SELECT a.*, p.name as patient_name, p.patient_uid, p.age, p.gender
        FROM assessments a JOIN patients p ON a.patient_id=p.id
        WHERE a.id=? AND a.patient_id=?
    """, (assessment_id, pid)).fetchone()

    if not assessment:
        flash("Assessment not found or access denied.", "danger")
        return redirect(url_for("my_health.index"))

    return render_template("my_health/assessment_detail.html",
        assessment=assessment,
        questions=PHQ9_QUESTIONS,
        gad7_questions=GAD7_QUESTIONS,
        functional_question=FUNCTIONAL_QUESTION,
        functional_options=FUNCTIONAL_OPTIONS,
        options=ANSWER_OPTIONS,
        SEVERITY_BADGE=SEVERITY_BADGE,
        SEVERITY_DISPLAY=SEVERITY_DISPLAY,
        GAD7_SEVERITY_BADGE=GAD7_SEVERITY_BADGE,
        GAD7_SEVERITY_DISPLAY=GAD7_SEVERITY_DISPLAY,
    )
