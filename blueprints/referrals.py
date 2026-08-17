from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from db import get_db
from audit import log_action

referrals_bp = Blueprint("referrals", __name__, url_prefix="/referrals")


@referrals_bp.route("/")
@login_required
def list_referrals():
    db = get_db()
    status = request.args.get("status", "")
    page = max(1, int(request.args.get("page", 1)))
    per_page = 20
    offset = (page - 1) * per_page

    where = "WHERE 1=1"
    params = []
    if status:
        where += " AND r.status=?"
        params.append(status)

    total = db.execute(f"SELECT COUNT(*) FROM referrals r {where}", params).fetchone()[0]
    referrals = db.execute(f"""
        SELECT r.*, p.name as patient_name, p.patient_uid,
               f.name as facility_name, u.full_name as referred_by_name
        FROM referrals r
        JOIN patients p ON r.patient_id=p.id
        LEFT JOIN facilities f ON r.facility_id=f.id
        LEFT JOIN users u ON r.referred_by=u.id
        {where}
        ORDER BY r.created_at DESC LIMIT ? OFFSET ?
    """, params + [per_page, offset]).fetchall()

    facilities = db.execute("SELECT id, name FROM facilities ORDER BY name").fetchall()

    return render_template("referrals/list.html",
        referrals=referrals, status_filter=status,
        facilities=facilities,
        page=page, total=total, per_page=per_page,
    )


@referrals_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_referral():
    db = get_db()
    patients = db.execute("SELECT id, patient_uid, name FROM patients ORDER BY name").fetchall()
    facilities = db.execute("SELECT id, name, type FROM facilities ORDER BY name").fetchall()
    patient_id = request.args.get("patient_id", type=int)

    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        facility_id = request.form.get("facility_id", type=int)
        reason = request.form.get("reason", "").strip()
        notes = request.form.get("notes", "").strip()

        if not patient_id or not facility_id or not reason:
            flash("Patient, facility, and reason are required.", "danger")
            return render_template("referrals/form.html",
                patients=patients, facilities=facilities,
                form=request.form, patient_id=patient_id)

        db.execute(
            "INSERT INTO referrals (patient_id, referred_by, facility_id, reason, notes) VALUES (?,?,?,?,?)",
            (patient_id, current_user.id, facility_id, reason, notes or None),
        )
        db.commit()
        r_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        log_action("CREATE_REFERRAL", "referral", r_id)
        flash("Referral created successfully.", "success")
        return redirect(url_for("patients.detail", patient_id=patient_id))

    return render_template("referrals/form.html",
        patients=patients, facilities=facilities, form={}, patient_id=patient_id)


@referrals_bp.route("/<int:referral_id>/status", methods=["POST"])
@login_required
def update_status(referral_id):
    db = get_db()
    new_status = request.form.get("status")
    if new_status not in ("pending", "accepted", "rejected", "completed"):
        flash("Invalid status.", "danger")
        return redirect(request.referrer or url_for("referrals.list_referrals"))

    db.execute(
        "UPDATE referrals SET status=?, updated_at=datetime('now') WHERE id=?",
        (new_status, referral_id),
    )
    db.commit()
    log_action("UPDATE_REFERRAL", "referral", referral_id, f"Status changed to {new_status}")
    flash(f"Referral status updated to {new_status}.", "success")
    return redirect(request.referrer or url_for("referrals.list_referrals"))
