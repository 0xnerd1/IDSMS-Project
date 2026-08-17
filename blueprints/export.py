import csv
import io
from datetime import datetime
from flask import Blueprint, Response, abort, request, render_template
from flask_login import login_required, current_user
from db import get_db

export_bp = Blueprint("export", __name__, url_prefix="/export")


@export_bp.route("/")
@login_required
def index():
    _require_export_role()
    return render_template("export/index.html")

ALLOWED_ROLES = {"admin", "lhw", "data_entry"}


def _require_export_role():
    if current_user.role not in ALLOWED_ROLES:
        abort(403)


# ── helpers ──────────────────────────────────────────────────────────────────

def _csv_response(rows, headers, filename):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([row[h] if h in row.keys() else "" for h in headers])
    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


def _xlsx_response(rows, headers, filename):
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        abort(500, "openpyxl not installed")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = filename.replace(".xlsx", "")[:31]

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(fill_type="solid", fgColor="1E3A5F")

    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=h.replace("_", " ").title())
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = max(len(h) + 4, 14)

    for row_idx, row in enumerate(rows, start=2):
        for col_idx, h in enumerate(headers, start=1):
            val = row[h] if h in row.keys() else ""
            ws.cell(row=row_idx, column=col_idx, value=val)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return Response(
        buf.getvalue(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


def _make_response(rows, headers, base_filename, fmt):
    ts = datetime.now().strftime("%Y%m%d_%H%M")
    if fmt == "xlsx":
        return _xlsx_response(rows, headers, f"{base_filename}_{ts}.xlsx")
    return _csv_response(rows, headers, f"{base_filename}_{ts}.csv")


# ── routes ────────────────────────────────────────────────────────────────────

@export_bp.route("/patients")
@login_required
def export_patients():
    _require_export_role()
    fmt = request.args.get("fmt", "csv")
    db = get_db()
    rows = db.execute("""
        SELECT p.patient_uid, p.name, p.age, p.gender, p.contact,
               p.district, p.address,
               p.latitude, p.longitude,
               (SELECT total_score FROM assessments WHERE patient_id=p.id ORDER BY assessed_at DESC LIMIT 1) as latest_phq9,
               (SELECT severity   FROM assessments WHERE patient_id=p.id ORDER BY assessed_at DESC LIMIT 1) as latest_severity,
               (SELECT COUNT(*)   FROM assessments WHERE patient_id=p.id) as total_assessments,
               u.full_name as registered_by, p.created_at
        FROM patients p LEFT JOIN users u ON p.created_by=u.id
        ORDER BY p.created_at DESC
    """).fetchall()
    headers = ["patient_uid","name","age","gender","contact","district","address",
               "latitude","longitude","latest_phq9","latest_severity",
               "total_assessments","registered_by","created_at"]
    return _make_response(rows, headers, "patients", fmt)


@export_bp.route("/assessments")
@login_required
def export_assessments():
    _require_export_role()
    fmt = request.args.get("fmt", "csv")
    db = get_db()
    rows = db.execute("""
        SELECT a.id, p.patient_uid, p.name as patient_name, p.age, p.gender, p.district,
               a.total_score, a.severity,
               a.gad7_score, a.anxiety_severity,
               a.q1,a.q2,a.q3,a.q4,a.q5,a.q6,a.q7,a.q8,a.q9,
               a.functional_impairment, a.sleep_hours, a.physical_activity,
               a.social_support, a.life_events, a.substance_use,
               a.notes, a.assessed_at,
               u.full_name as assessed_by
        FROM assessments a
        JOIN patients p ON a.patient_id=p.id
        LEFT JOIN users u ON a.assessed_by=u.id
        ORDER BY a.assessed_at DESC
    """).fetchall()
    headers = ["id","patient_uid","patient_name","age","gender","district",
               "total_score","severity","gad7_score","anxiety_severity",
               "q1","q2","q3","q4","q5","q6","q7","q8","q9",
               "functional_impairment","sleep_hours","physical_activity",
               "social_support","life_events","substance_use",
               "notes","assessed_at","assessed_by"]
    return _make_response(rows, headers, "assessments", fmt)


@export_bp.route("/alerts")
@login_required
def export_alerts():
    _require_export_role()
    fmt = request.args.get("fmt", "csv")
    db = get_db()
    rows = db.execute("""
        SELECT a.id, p.patient_uid, p.name as patient_name, p.district,
               a.alert_type, a.message, a.status,
               a.created_at, a.updated_at,
               ack.full_name as acknowledged_by,
               res.full_name as resolved_by
        FROM alerts a
        JOIN patients p ON a.patient_id=p.id
        LEFT JOIN users ack ON a.acknowledged_by=ack.id
        LEFT JOIN users res ON a.resolved_by=res.id
        ORDER BY a.created_at DESC
    """).fetchall()
    headers = ["id","patient_uid","patient_name","district","alert_type","message",
               "status","created_at","updated_at","acknowledged_by","resolved_by"]
    return _make_response(rows, headers, "alerts", fmt)


@export_bp.route("/followups")
@login_required
def export_followups():
    _require_export_role()
    fmt = request.args.get("fmt", "csv")
    db = get_db()
    rows = db.execute("""
        SELECT f.id, p.patient_uid, p.name as patient_name, p.district,
               f.scheduled_date, f.status,
               f.notes, f.completed_at, f.created_at,
               u.full_name as scheduled_by
        FROM followups f
        JOIN patients p ON f.patient_id=p.id
        LEFT JOIN users u ON f.scheduled_by=u.id
        ORDER BY f.scheduled_date DESC
    """).fetchall()
    headers = ["id","patient_uid","patient_name","district",
               "scheduled_date","status","notes","completed_at","created_at","scheduled_by"]
    return _make_response(rows, headers, "followups", fmt)
