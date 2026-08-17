from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from db import get_db
from audit import log_action

facilities_bp = Blueprint("facilities", __name__, url_prefix="/facilities")

FACILITY_MANAGER_ROLES = ("admin", "lhw", "data_entry")


def facility_manager_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in FACILITY_MANAGER_ROLES:
            flash("You do not have permission to manage facilities.", "danger")
            return redirect(url_for("dashboard.index"))
        return f(*args, **kwargs)
    return decorated


@facilities_bp.route("/")
@login_required
def list_facilities():
    db = get_db()
    rows = db.execute("""
        SELECT f.*,
               (SELECT COUNT(*) FROM referrals WHERE facility_id=f.id) as referral_count
        FROM facilities f ORDER BY f.name
    """).fetchall()
    facilities = [dict(r) for r in rows]
    return render_template("facilities/list.html", facilities=facilities)


@facilities_bp.route("/new", methods=["GET", "POST"])
@login_required
@facility_manager_required
def new_facility():
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        ftype = request.form.get("type", "").strip()
        address = request.form.get("address", "").strip()
        contact = request.form.get("contact", "").strip()

        if not name or not ftype:
            flash("Name and type are required.", "danger")
            return render_template("facilities/form.html", form=request.form)

        db.execute(
            "INSERT INTO facilities (name, type, address, contact) VALUES (?,?,?,?)",
            (name, ftype, address or None, contact or None),
        )
        db.commit()
        fid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        log_action("CREATE_FACILITY", "facility", fid, f"Created facility {name}")
        flash(f"Facility '{name}' added successfully.", "success")
        return redirect(url_for("facilities.list_facilities"))

    return render_template("facilities/form.html", form={})


@facilities_bp.route("/<int:facility_id>/edit", methods=["GET", "POST"])
@login_required
@facility_manager_required
def edit_facility(facility_id):
    db = get_db()
    row = db.execute("SELECT * FROM facilities WHERE id=?", (facility_id,)).fetchone()
    if not row:
        flash("Facility not found.", "danger")
        return redirect(url_for("facilities.list_facilities"))

    facility = dict(row)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        ftype = request.form.get("type", "").strip()
        address = request.form.get("address", "").strip()
        contact = request.form.get("contact", "").strip()

        if not name or not ftype:
            flash("Name and type are required.", "danger")
            return render_template("facilities/form.html", form=request.form, facility=facility)

        db.execute(
            "UPDATE facilities SET name=?, type=?, address=?, contact=? WHERE id=?",
            (name, ftype, address or None, contact or None, facility_id),
        )
        db.commit()
        log_action("UPDATE_FACILITY", "facility", facility_id, f"Updated facility {name}")
        flash("Facility updated successfully.", "success")
        return redirect(url_for("facilities.list_facilities"))

    return render_template("facilities/form.html", form=facility, facility=facility)
