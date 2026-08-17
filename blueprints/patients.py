from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from db import get_db
from audit import log_action

patients_bp = Blueprint("patients", __name__, url_prefix="/patients")

DISTRICTS = [
    "Gulberg", "Model Town", "DHA", "Iqbal Town", "Samanabad",
    "Johar Town", "Garden Town", "Shahdara", "Cantt", "Ravi Town",
    "Shadman", "Anarkali", "Faisal Town", "Wapda Town", "Allama Iqbal Town",
    "Other",
]

MARITAL_OPTIONS = ["Single", "Married", "Divorced", "Widowed"]
EDUCATION_OPTIONS = [
    "No formal education", "Primary (1–5)",
    "Secondary (6–10)", "Higher Secondary (11–12)",
    "Graduate", "Post-Graduate",
]
OCCUPATION_OPTIONS = [
    "Unemployed", "Homemaker", "Labourer / Daily wages", "Farmer",
    "Self-employed / Business", "Government employee",
    "Private sector employee", "Student", "Retired", "Other",
]


def generate_uid(db):
    from datetime import datetime
    year = datetime.now().year
    last = db.execute(
        "SELECT patient_uid FROM patients WHERE patient_uid LIKE ? ORDER BY id DESC LIMIT 1",
        (f"IPH-{year}-%",)
    ).fetchone()
    if last:
        num = int(last["patient_uid"].split("-")[-1]) + 1
    else:
        num = 1
    return f"IPH-{year}-{num:04d}"


@patients_bp.route("/")
@login_required
def list_patients():
    db = get_db()
    search = request.args.get("q", "").strip()
    district_filter = request.args.get("district", "")
    page = max(1, int(request.args.get("page", 1)))
    per_page = 20
    offset = (page - 1) * per_page

    base_query = """
        SELECT p.*, u.full_name as created_by_name,
               (SELECT total_score FROM assessments WHERE patient_id=p.id ORDER BY assessed_at DESC LIMIT 1) as latest_score,
               (SELECT severity FROM assessments WHERE patient_id=p.id ORDER BY assessed_at DESC LIMIT 1) as latest_severity,
               (SELECT COUNT(*) FROM assessments WHERE patient_id=p.id) as assessment_count
        FROM patients p LEFT JOIN users u ON p.created_by = u.id
    """
    count_query = "SELECT COUNT(*) FROM patients p"
    params = []
    conditions = []

    if search:
        conditions.append("(p.name LIKE ? OR p.patient_uid LIKE ? OR p.contact LIKE ?)")
        params += [f"%{search}%", f"%{search}%", f"%{search}%"]
    if district_filter:
        conditions.append("p.district=?")
        params.append(district_filter)

    if conditions:
        where = " WHERE " + " AND ".join(conditions)
        base_query += where
        count_query += where

    total = db.execute(count_query, params).fetchone()[0]
    patients = db.execute(base_query + " ORDER BY p.created_at DESC LIMIT ? OFFSET ?",
                          params + [per_page, offset]).fetchall()

    from phq9 import SEVERITY_BADGE, SEVERITY_DISPLAY
    return render_template("patients/list.html",
        patients=patients, search=search,
        district_filter=district_filter, districts=DISTRICTS,
        page=page, total=total, per_page=per_page,
        severity_badge=SEVERITY_BADGE, severity_display=SEVERITY_DISPLAY,
    )


@patients_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_patient():
    db = get_db()
    if request.method == "POST":
        name = request.form["name"].strip()
        age = request.form["age"]
        gender = request.form["gender"]
        contact = request.form.get("contact", "").strip()
        address = request.form.get("address", "").strip()
        district = request.form.get("district", "").strip()
        latitude = request.form.get("latitude", "").strip()
        longitude = request.form.get("longitude", "").strip()
        marital_status = request.form.get("marital_status", "").strip()
        education = request.form.get("education", "").strip()
        occupation = request.form.get("occupation", "").strip()

        errors = []
        if not name:
            errors.append("Full name is required.")
        try:
            age = int(age)
            if age < 1 or age > 120:
                errors.append("Age must be between 1 and 120.")
        except (ValueError, TypeError):
            errors.append("Valid age is required.")
        if gender not in ("Male", "Female", "Other"):
            errors.append("Gender is required.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("patients/form.html", form=request.form,
                                   districts=DISTRICTS, marital_options=MARITAL_OPTIONS,
                                   education_options=EDUCATION_OPTIONS,
                                   occupation_options=OCCUPATION_OPTIONS)

        try:
            latitude = float(latitude) if latitude else None
            longitude = float(longitude) if longitude else None
        except ValueError:
            latitude = longitude = None

        uid = generate_uid(db)
        db.execute("""
            INSERT INTO patients
            (patient_uid, name, age, gender, contact, address,
             district, latitude, longitude,
             marital_status, education, occupation, created_by)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (uid, name, age, gender, contact, address,
              district or None, latitude, longitude,
              marital_status or None, education or None, occupation or None,
              current_user.id))
        db.commit()
        pid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        log_action("CREATE_PATIENT", "patient", pid,
                   f"Registered {uid} — {name}, {age}y, {gender}, {district or 'no district'}")
        flash(f"Patient {uid} registered successfully.", "success")
        return redirect(url_for("patients.detail", patient_id=pid))

    return render_template("patients/form.html", form={},
                           districts=DISTRICTS, marital_options=MARITAL_OPTIONS,
                           education_options=EDUCATION_OPTIONS,
                           occupation_options=OCCUPATION_OPTIONS)


@patients_bp.route("/<int:patient_id>")
@login_required
def detail(patient_id):
    db = get_db()
    patient = db.execute(
        "SELECT p.*, u.full_name as created_by_name FROM patients p LEFT JOIN users u ON p.created_by=u.id WHERE p.id=?",
        (patient_id,)
    ).fetchone()
    if not patient:
        flash("Patient not found.", "danger")
        return redirect(url_for("patients.list_patients"))

    assessments = db.execute("""
        SELECT a.*, u.full_name as assessor
        FROM assessments a LEFT JOIN users u ON a.assessed_by=u.id
        WHERE a.patient_id=? ORDER BY a.assessed_at DESC
    """, (patient_id,)).fetchall()

    alerts = db.execute(
        "SELECT * FROM alerts WHERE patient_id=? ORDER BY created_at DESC", (patient_id,)
    ).fetchall()

    referrals = db.execute("""
        SELECT r.*, f.name as facility_name, u.full_name as referred_by_name
        FROM referrals r
        LEFT JOIN facilities f ON r.facility_id=f.id
        LEFT JOIN users u ON r.referred_by=u.id
        WHERE r.patient_id=? ORDER BY r.created_at DESC
    """, (patient_id,)).fetchall()

    followups = db.execute("""
        SELECT f.*, u.full_name as scheduled_by_name
        FROM followups f LEFT JOIN users u ON f.scheduled_by=u.id
        WHERE f.patient_id=? ORDER BY f.scheduled_date DESC
    """, (patient_id,)).fetchall()

    # Nearby facilities if patient has GPS location
    nearby_facilities = []
    if patient["latitude"] and patient["longitude"]:
        from phq9 import haversine_km
        facilities = db.execute(
            "SELECT * FROM facilities WHERE latitude IS NOT NULL AND latitude != 0"
        ).fetchall()
        scored = [(haversine_km(patient["latitude"], patient["longitude"],
                                f["latitude"], f["longitude"]), f)
                  for f in facilities]
        scored.sort(key=lambda x: x[0])
        nearby_facilities = [(round(d, 1), f) for d, f in scored[:5]]

    from phq9 import SEVERITY_BADGE, SEVERITY_DISPLAY, GAD7_SEVERITY_BADGE, GAD7_SEVERITY_DISPLAY
    return render_template("patients/detail.html",
        patient=patient,
        assessments=assessments,
        alerts=alerts,
        referrals=referrals,
        followups=followups,
        nearby_facilities=nearby_facilities,
        severity_badge=SEVERITY_BADGE,
        severity_display=SEVERITY_DISPLAY,
        gad7_severity_badge=GAD7_SEVERITY_BADGE,
        gad7_severity_display=GAD7_SEVERITY_DISPLAY,
    )


@patients_bp.route("/<int:patient_id>/edit", methods=["GET", "POST"])
@login_required
def edit_patient(patient_id):
    db = get_db()
    patient = db.execute("SELECT * FROM patients WHERE id=?", (patient_id,)).fetchone()
    if not patient:
        flash("Patient not found.", "danger")
        return redirect(url_for("patients.list_patients"))

    if request.method == "POST":
        name = request.form["name"].strip()
        age = request.form["age"]
        gender = request.form["gender"]
        contact = request.form.get("contact", "").strip()
        address = request.form.get("address", "").strip()
        district = request.form.get("district", "").strip()
        latitude = request.form.get("latitude", "").strip()
        longitude = request.form.get("longitude", "").strip()
        marital_status = request.form.get("marital_status", "").strip()
        education = request.form.get("education", "").strip()
        occupation = request.form.get("occupation", "").strip()

        try:
            age = int(age)
        except (ValueError, TypeError):
            flash("Valid age is required.", "danger")
            return render_template("patients/form.html", form=request.form, patient=patient,
                                   districts=DISTRICTS, marital_options=MARITAL_OPTIONS,
                                   education_options=EDUCATION_OPTIONS,
                                   occupation_options=OCCUPATION_OPTIONS)

        try:
            latitude = float(latitude) if latitude else None
            longitude = float(longitude) if longitude else None
        except ValueError:
            latitude = longitude = None

        db.execute("""
            UPDATE patients
            SET name=?, age=?, gender=?, contact=?, address=?,
                district=?, latitude=?, longitude=?,
                marital_status=?, education=?, occupation=?
            WHERE id=?
        """, (name, age, gender, contact, address,
              district or None, latitude, longitude,
              marital_status or None, education or None, occupation or None,
              patient_id))
        db.commit()
        log_action("UPDATE_PATIENT", "patient", patient_id,
                   f"Updated {patient['patient_uid']}")
        flash("Patient updated successfully.", "success")
        return redirect(url_for("patients.detail", patient_id=patient_id))

    return render_template("patients/form.html", form=dict(patient), patient=patient,
                           districts=DISTRICTS, marital_options=MARITAL_OPTIONS,
                           education_options=EDUCATION_OPTIONS,
                           occupation_options=OCCUPATION_OPTIONS)
