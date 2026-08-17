from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from db import get_db
from phq9 import (PHQ9_QUESTIONS, GAD7_QUESTIONS, FUNCTIONAL_QUESTION,
                  FUNCTIONAL_OPTIONS, ANSWER_OPTIONS,
                  SLEEP_OPTIONS, ACTIVITY_OPTIONS, SUPPORT_OPTIONS,
                  LIFE_EVENT_OPTIONS, SUBSTANCE_OPTIONS,
                  compute_severity, compute_gad7_severity, needs_alert,
                  SEVERITY_BADGE, SEVERITY_DISPLAY, SEVERITY_KEYS,
                  GAD7_SEVERITY_BADGE, GAD7_SEVERITY_DISPLAY,
                  haversine_km)
from audit import log_action

assessments_bp = Blueprint("assessments", __name__, url_prefix="/assessments")


@assessments_bp.route("/")
@login_required
def list_assessments():
    db = get_db()
    severity = request.args.get("severity", "")
    page = max(1, int(request.args.get("page", 1)))
    per_page = 20
    offset = (page - 1) * per_page

    where = "WHERE 1=1"
    params = []

    # Patients only see their own assessments
    if current_user.role == "patient":
        if not current_user.patient_id:
            return render_template("assessments/list.html",
                assessments=[], severity_filter=severity,
                severity_keys=SEVERITY_KEYS, severity_badge=SEVERITY_BADGE,
                severity_display=SEVERITY_DISPLAY,
                page=1, total=0, per_page=per_page)
        where += " AND a.patient_id=?"
        params.append(current_user.patient_id)

    if severity:
        where += " AND a.severity=?"
        params.append(severity)

    total = db.execute(f"SELECT COUNT(*) FROM assessments a {where}", params).fetchone()[0]
    assessments = db.execute(f"""
        SELECT a.*, p.name as patient_name, p.patient_uid, u.full_name as assessor
        FROM assessments a
        JOIN patients p ON a.patient_id=p.id
        LEFT JOIN users u ON a.assessed_by=u.id
        {where}
        ORDER BY a.assessed_at DESC LIMIT ? OFFSET ?
    """, params + [per_page, offset]).fetchall()

    return render_template("assessments/list.html",
        assessments=assessments,
        severity_filter=severity,
        severity_keys=SEVERITY_KEYS,
        severity_badge=SEVERITY_BADGE,
        severity_display=SEVERITY_DISPLAY,
        page=page, total=total, per_page=per_page,
    )


@assessments_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_assessment():
    db = get_db()

    # Patients can only assess themselves
    if current_user.role == "patient":
        if not current_user.patient_id:
            flash("No patient record is linked to your account. Please contact your clinician.", "danger")
            return redirect(url_for("dashboard.index"))
        patient_id = current_user.patient_id
        patients = db.execute(
            "SELECT id, patient_uid, name, district FROM patients WHERE id=?",
            (current_user.patient_id,)
        ).fetchall()
    else:
        patient_id = request.args.get("patient_id", type=int)
        patients = db.execute("SELECT id, patient_uid, name, district FROM patients ORDER BY name").fetchall()

    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        # Prevent patients from submitting for a different patient
        if current_user.role == "patient" and patient_id != current_user.patient_id:
            flash("You can only submit assessments for yourself.", "danger")
            return redirect(url_for("assessments.new_assessment"))
        notes = request.form.get("notes", "").strip()

        # PHQ-9
        phq_answers = []
        errors = []
        for i in range(1, 10):
            val = request.form.get(f"q{i}")
            if val is None or val == "":
                errors.append(f"PHQ-9 Question {i} is required.")
                phq_answers.append(None)
            else:
                phq_answers.append(int(val))

        if not patient_id:
            errors.append("Patient is required.")

        # GAD-7 (optional — default to 0 if blank)
        gad_answers = []
        for i in range(1, 8):
            val = request.form.get(f"gad{i}", "0")
            gad_answers.append(int(val) if val != "" else 0)

        functional = request.form.get("functional_impairment", "0")
        functional = int(functional) if functional != "" else 0

        # Risk factor fields
        sleep_hours = request.form.get("sleep_hours", "")
        physical_activity = request.form.get("physical_activity", "")
        social_support = request.form.get("social_support", "")
        life_events = request.form.get("life_events", "")
        substance_use = request.form.get("substance_use", "")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("assessments/form.html",
                questions=PHQ9_QUESTIONS, gad7_questions=GAD7_QUESTIONS,
                functional_question=FUNCTIONAL_QUESTION, functional_options=FUNCTIONAL_OPTIONS,
                options=ANSWER_OPTIONS,
                sleep_options=SLEEP_OPTIONS, activity_options=ACTIVITY_OPTIONS,
                support_options=SUPPORT_OPTIONS, life_event_options=LIFE_EVENT_OPTIONS,
                substance_options=SUBSTANCE_OPTIONS,
                patients=patients, form=request.form, patient_id=patient_id)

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
             sleep_hours, physical_activity, social_support, life_events, substance_use,
             notes)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            patient_id, current_user.id,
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
            """, (patient_id, a_id, alert["type"], alert["message"], current_user.id))
        db.commit()

        patient = db.execute("SELECT patient_uid FROM patients WHERE id=?", (patient_id,)).fetchone()
        log_action("CREATE_ASSESSMENT", "assessment", a_id,
                   f"PHQ-9={total}/{severity}, GAD-7={gad_score}/{anxiety_severity} for {patient['patient_uid']}")

        if alert_list:
            flash(f"Assessment saved. {len(alert_list)} clinical alert(s) generated.", "warning")
        else:
            flash("Assessment saved successfully.", "success")
        return redirect(url_for("patients.detail", patient_id=patient_id))

    return render_template("assessments/form.html",
        questions=PHQ9_QUESTIONS, gad7_questions=GAD7_QUESTIONS,
        functional_question=FUNCTIONAL_QUESTION, functional_options=FUNCTIONAL_OPTIONS,
        options=ANSWER_OPTIONS,
        sleep_options=SLEEP_OPTIONS, activity_options=ACTIVITY_OPTIONS,
        support_options=SUPPORT_OPTIONS, life_event_options=LIFE_EVENT_OPTIONS,
        substance_options=SUBSTANCE_OPTIONS,
        patients=patients, form={}, patient_id=patient_id)


@assessments_bp.route("/<int:assessment_id>")
@login_required
def detail(assessment_id):
    db = get_db()
    assessment = db.execute("""
        SELECT a.*, p.name as patient_name, p.patient_uid, p.age, p.gender,
               p.district, p.latitude as pat_lat, p.longitude as pat_lng,
               u.full_name as assessor
        FROM assessments a
        JOIN patients p ON a.patient_id=p.id
        LEFT JOIN users u ON a.assessed_by=u.id
        WHERE a.id=?
    """, (assessment_id,)).fetchone()

    if not assessment:
        flash("Assessment not found.", "danger")
        return redirect(url_for("assessments.list_assessments"))

    # Patients can only view their own assessments
    if current_user.role == "patient" and assessment["patient_id"] != current_user.patient_id:
        flash("You can only view your own assessments.", "danger")
        return redirect(url_for("assessments.list_assessments"))

    # Suggested nearby facilities based on patient location
    nearby_facilities = []
    if assessment["pat_lat"] and assessment["pat_lng"]:
        facilities = db.execute(
            "SELECT * FROM facilities WHERE latitude IS NOT NULL AND latitude != 0"
        ).fetchall()
        scored = []
        for f in facilities:
            dist = haversine_km(assessment["pat_lat"], assessment["pat_lng"], f["latitude"], f["longitude"])
            scored.append((dist, f))
        scored.sort(key=lambda x: x[0])
        nearby_facilities = [(round(d, 1), f) for d, f in scored[:5]]

    return render_template("assessments/detail.html",
        assessment=assessment,
        questions=PHQ9_QUESTIONS,
        gad7_questions=GAD7_QUESTIONS,
        functional_question=FUNCTIONAL_QUESTION,
        functional_options=FUNCTIONAL_OPTIONS,
        options=ANSWER_OPTIONS,
        severity_badge=SEVERITY_BADGE,
        severity_display=SEVERITY_DISPLAY,
        gad7_severity_badge=GAD7_SEVERITY_BADGE,
        gad7_severity_display=GAD7_SEVERITY_DISPLAY,
        nearby_facilities=nearby_facilities,
    )
