from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from db import get_db
from audit import log_action

followups_bp = Blueprint("followups", __name__, url_prefix="/followups")


@followups_bp.route("/")
@login_required
def list_followups():
    db = get_db()
    status = request.args.get("status", "")
    page = max(1, int(request.args.get("page", 1)))
    per_page = 20
    offset = (page - 1) * per_page

    where = "WHERE 1=1"
    params = []

    # Patients only see their own follow-ups
    if current_user.role == "patient":
        if not current_user.patient_id:
            return render_template("followups/list.html",
                followups=[], status_filter=status, page=1, total=0, per_page=per_page)
        where += " AND f.patient_id=?"
        params.append(current_user.patient_id)

    if status:
        where += " AND f.status=?"
        params.append(status)

    total = db.execute(f"SELECT COUNT(*) FROM followups f {where}", params).fetchone()[0]
    followups = db.execute(f"""
        SELECT f.*, p.name as patient_name, p.patient_uid, u.full_name as scheduled_by_name
        FROM followups f
        JOIN patients p ON f.patient_id=p.id
        LEFT JOIN users u ON f.scheduled_by=u.id
        {where}
        ORDER BY f.scheduled_date ASC LIMIT ? OFFSET ?
    """, params + [per_page, offset]).fetchall()

    return render_template("followups/list.html",
        followups=followups, status_filter=status,
        page=page, total=total, per_page=per_page,
    )


@followups_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_followup():
    db = get_db()
    patients = db.execute("SELECT id, patient_uid, name FROM patients ORDER BY name").fetchall()
    patient_id = request.args.get("patient_id", type=int)

    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        scheduled_date = request.form.get("scheduled_date", "").strip()
        notes = request.form.get("notes", "").strip()

        if not patient_id or not scheduled_date:
            flash("Patient and scheduled date are required.", "danger")
            return render_template("followups/form.html",
                patients=patients, form=request.form, patient_id=patient_id)

        db.execute(
            "INSERT INTO followups (patient_id, scheduled_by, scheduled_date, notes) VALUES (?,?,?,?)",
            (patient_id, current_user.id, scheduled_date, notes or None),
        )
        db.commit()
        f_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        log_action("CREATE_FOLLOWUP", "followup", f_id)
        flash("Follow-up scheduled successfully.", "success")
        return redirect(url_for("patients.detail", patient_id=patient_id))

    return render_template("followups/form.html",
        patients=patients, form={}, patient_id=patient_id)


@followups_bp.route("/<int:followup_id>/complete", methods=["POST"])
@login_required
def complete(followup_id):
    if current_user.role == "patient":
        flash("You do not have permission to update follow-up status.", "danger")
        return redirect(url_for("followups.list_followups"))
    db = get_db()
    db.execute(
        "UPDATE followups SET status='completed', completed_at=datetime('now') WHERE id=?",
        (followup_id,),
    )
    db.commit()
    log_action("COMPLETE_FOLLOWUP", "followup", followup_id)
    flash("Follow-up marked as completed.", "success")
    return redirect(request.referrer or url_for("followups.list_followups"))


@followups_bp.route("/<int:followup_id>/miss", methods=["POST"])
@login_required
def miss(followup_id):
    if current_user.role == "patient":
        flash("You do not have permission to update follow-up status.", "danger")
        return redirect(url_for("followups.list_followups"))
    db = get_db()
    db.execute("UPDATE followups SET status='missed' WHERE id=?", (followup_id,))
    db.commit()
    log_action("MISS_FOLLOWUP", "followup", followup_id)
    flash("Follow-up marked as missed.", "warning")
    return redirect(request.referrer or url_for("followups.list_followups"))
