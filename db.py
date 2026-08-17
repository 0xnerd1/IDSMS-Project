import sqlite3
import click
from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','clinician','lhw','data_entry','patient')),
            is_active INTEGER NOT NULL DEFAULT 1,
            patient_id INTEGER,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            address TEXT,
            contact TEXT,
            district TEXT,
            latitude REAL,
            longitude REAL,
            speciality TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_uid TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            age INTEGER NOT NULL,
            gender TEXT NOT NULL CHECK(gender IN ('Male','Female','Other')),
            contact TEXT,
            address TEXT,
            district TEXT,
            latitude REAL,
            longitude REAL,
            marital_status TEXT,
            education TEXT,
            occupation TEXT,
            created_by INTEGER REFERENCES users(id),
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL REFERENCES patients(id),
            assessed_by INTEGER REFERENCES users(id),
            q1 INTEGER NOT NULL CHECK(q1 BETWEEN 0 AND 3),
            q2 INTEGER NOT NULL CHECK(q2 BETWEEN 0 AND 3),
            q3 INTEGER NOT NULL CHECK(q3 BETWEEN 0 AND 3),
            q4 INTEGER NOT NULL CHECK(q4 BETWEEN 0 AND 3),
            q5 INTEGER NOT NULL CHECK(q5 BETWEEN 0 AND 3),
            q6 INTEGER NOT NULL CHECK(q6 BETWEEN 0 AND 3),
            q7 INTEGER NOT NULL CHECK(q7 BETWEEN 0 AND 3),
            q8 INTEGER NOT NULL CHECK(q8 BETWEEN 0 AND 3),
            q9 INTEGER NOT NULL CHECK(q9 BETWEEN 0 AND 3),
            total_score INTEGER NOT NULL,
            severity TEXT NOT NULL,
            gad7_q1 INTEGER DEFAULT 0,
            gad7_q2 INTEGER DEFAULT 0,
            gad7_q3 INTEGER DEFAULT 0,
            gad7_q4 INTEGER DEFAULT 0,
            gad7_q5 INTEGER DEFAULT 0,
            gad7_q6 INTEGER DEFAULT 0,
            gad7_q7 INTEGER DEFAULT 0,
            gad7_score INTEGER DEFAULT 0,
            anxiety_severity TEXT DEFAULT 'minimal',
            functional_impairment INTEGER DEFAULT 0,
            sleep_hours TEXT,
            physical_activity TEXT,
            social_support TEXT,
            life_events TEXT,
            substance_use TEXT,
            notes TEXT,
            assessed_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL REFERENCES patients(id),
            assessment_id INTEGER REFERENCES assessments(id),
            alert_type TEXT NOT NULL CHECK(alert_type IN ('high_score','suicidal_ideation')),
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','acknowledged','resolved')),
            created_by INTEGER REFERENCES users(id),
            acknowledged_by INTEGER REFERENCES users(id),
            resolved_by INTEGER REFERENCES users(id),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL REFERENCES patients(id),
            referred_by INTEGER REFERENCES users(id),
            facility_id INTEGER REFERENCES facilities(id),
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','rejected','completed')),
            notes TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS followups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL REFERENCES patients(id),
            scheduled_by INTEGER REFERENCES users(id),
            scheduled_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'scheduled' CHECK(status IN ('scheduled','completed','missed')),
            notes TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            completed_at TEXT
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id),
            action TEXT NOT NULL,
            entity_type TEXT,
            entity_id INTEGER,
            details TEXT,
            ip_address TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS clinician_credentials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id),
            qualifications TEXT,
            degrees TEXT,
            institution TEXT,
            experience_years INTEGER,
            cnic_number TEXT,
            cnic_image TEXT,
            certificate_1 TEXT,
            certificate_2 TEXT,
            notes TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
    """)
    db.commit()


def _migrate_users_table(db):
    """Recreate users table to add 'patient' role and patient_id column."""
    schema_row = db.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='users'"
    ).fetchone()
    if not schema_row:
        return
    schema_sql = schema_row["sql"]
    if "'patient'" in schema_sql and "patient_id" in schema_sql:
        return  # Already migrated

    db.executescript("""
        PRAGMA foreign_keys=OFF;
        BEGIN TRANSACTION;
        CREATE TABLE IF NOT EXISTS users_migration_tmp (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            patient_id INTEGER,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        INSERT OR IGNORE INTO users_migration_tmp
            (id, username, full_name, email, password_hash, role, is_active, created_at)
            SELECT id, username, full_name, email, password_hash, role, is_active, created_at FROM users;
        DROP TABLE users;
        ALTER TABLE users_migration_tmp RENAME TO users;
        COMMIT;
        PRAGMA foreign_keys=ON;
    """)


def _migrate_patients_optional_fields(db):
    """Make age and gender nullable so patients can self-register without them."""
    info = {r["name"]: r["notnull"] for r in db.execute("PRAGMA table_info(patients)").fetchall()}
    if info.get("age", 0) == 0:
        return  # Already nullable, nothing to do
    db.executescript("""
        PRAGMA foreign_keys=OFF;
        BEGIN TRANSACTION;
        CREATE TABLE IF NOT EXISTS patients_migration_tmp (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_uid TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            contact TEXT,
            address TEXT,
            district TEXT,
            latitude REAL,
            longitude REAL,
            marital_status TEXT,
            education TEXT,
            occupation TEXT,
            created_by INTEGER REFERENCES users(id),
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        INSERT OR IGNORE INTO patients_migration_tmp
            SELECT id, patient_uid, name, age, gender, contact, address,
                   district, latitude, longitude, marital_status, education,
                   occupation, created_by, created_at
            FROM patients;
        DROP TABLE patients;
        ALTER TABLE patients_migration_tmp RENAME TO patients;
        COMMIT;
        PRAGMA foreign_keys=ON;
    """)


def migrate_db():
    """Add new columns to existing tables without data loss."""
    db = get_db()

    _migrate_users_table(db)
    _migrate_patients_optional_fields(db)

    def add_col_if_missing(table, col, coltype):
        cols = {r["name"] for r in db.execute(f"PRAGMA table_info({table})").fetchall()}
        if col not in cols:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {coltype}")

    # users
    add_col_if_missing("users", "avatar", "TEXT")
    add_col_if_missing("users", "approval_status", "TEXT DEFAULT 'approved'")
    add_col_if_missing("users", "rejection_reason", "TEXT")

    # clinician_credentials table
    db.execute("""
        CREATE TABLE IF NOT EXISTS clinician_credentials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id),
            qualifications TEXT,
            degrees TEXT,
            institution TEXT,
            experience_years INTEGER,
            cnic_number TEXT,
            cnic_image TEXT,
            certificate_1 TEXT,
            certificate_2 TEXT,
            notes TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    # patients
    for col, typ in [
        ("district", "TEXT"),
        ("latitude", "REAL"),
        ("longitude", "REAL"),
        ("marital_status", "TEXT"),
        ("education", "TEXT"),
        ("occupation", "TEXT"),
    ]:
        add_col_if_missing("patients", col, typ)

    # facilities
    for col, typ in [
        ("district", "TEXT"),
        ("latitude", "REAL"),
        ("longitude", "REAL"),
        ("speciality", "TEXT"),
    ]:
        add_col_if_missing("facilities", col, typ)

    # assessments
    for col, typ in [
        ("gad7_q1", "INTEGER DEFAULT 0"),
        ("gad7_q2", "INTEGER DEFAULT 0"),
        ("gad7_q3", "INTEGER DEFAULT 0"),
        ("gad7_q4", "INTEGER DEFAULT 0"),
        ("gad7_q5", "INTEGER DEFAULT 0"),
        ("gad7_q6", "INTEGER DEFAULT 0"),
        ("gad7_q7", "INTEGER DEFAULT 0"),
        ("gad7_score", "INTEGER DEFAULT 0"),
        ("anxiety_severity", "TEXT DEFAULT 'minimal'"),
        ("functional_impairment", "INTEGER DEFAULT 0"),
        ("sleep_hours", "TEXT"),
        ("physical_activity", "TEXT"),
        ("social_support", "TEXT"),
        ("life_events", "TEXT"),
        ("substance_use", "TEXT"),
    ]:
        add_col_if_missing("assessments", col, typ)

    db.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
        migrate_db()
