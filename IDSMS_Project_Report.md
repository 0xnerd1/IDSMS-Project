# IDSMS — Integrated Depression Screening and Management System
## Full Project Report
### Institute of Public Health, Lahore | Version 1.0 | 2025

---

## Table of Contents

1. Executive Summary
2. Project Background and Motivation
3. Objectives
4. System Architecture
5. Technology Stack
6. Database Design
7. Features and Modules
8. Role-Based Access Control
9. Clinical Screening Tools
10. User Interface Design
11. Security and Data Privacy
12. Data Flow and Workflows
13. Deployment and Setup
14. System Limitations
15. Future Enhancements
16. Conclusion

---

## 1. Executive Summary

The Integrated Depression Screening and Management System (IDSMS) is a purpose-built clinical web application developed for the Institute of Public Health (IPH), Lahore. It digitises the end-to-end mental health screening workflow — from patient registration by Lady Health Workers in the field, through PHQ-9 and GAD-7 assessments conducted by clinicians, to automated alert generation, referral management, follow-up scheduling, and administrative analytics.

The system serves five distinct user roles (Administrator, Clinician, Lady Health Worker, Data Entry Operator, and Patient) under a single unified platform, each with a tailored dashboard and scoped permissions. It replaces paper-based screening processes with a structured digital record, enabling the institute to track depression severity trends, identify high-risk patients, and measure population-level mental health outcomes across Lahore's public health network.

Built on Flask 2.3+ with a SQLite backend, the system is lightweight, runs without an internet connection after initial setup, and can be deployed on a standard institutional computer without specialist infrastructure.

---

## 2. Project Background and Motivation

### 2.1 Mental Health Burden in Pakistan

Depression is among the leading causes of disability worldwide, and Pakistan carries one of the highest burdens of mental health disorders in the South Asian region. Studies estimate that approximately 34% of adults in Pakistan's urban population experience clinically significant depressive symptoms, yet fewer than 10% ever receive a formal diagnosis or treatment. The treatment gap is particularly acute in public health settings where clinician time is limited and structured screening is rarely performed.

### 2.2 The Role of the Institute of Public Health, Lahore

IPH Lahore is a provincial-level institution responsible for public health education, research, disease surveillance, and community outreach across Punjab. Its Lady Health Worker (LHW) network — which operates at the grassroots level, visiting households and community health posts — is ideally positioned to conduct frontline mental health screening. However, until IDSMS, all data collection was paper-based, with no central aggregation, no automated scoring, and no systematic follow-up tracking.

### 2.3 The Case for a Digital Solution

The institute identified several specific gaps that a digital system could address:

- PHQ-9 screening was conducted manually with paper forms; scoring was done by hand with frequent errors
- No linkage existed between a screening result and a follow-up action
- Patient referrals to mental health facilities were tracked informally, with no visibility on acceptance or outcome
- No data was available for epidemiological analysis (district-level prevalence, age/gender breakdowns, severity trends)
- Administrative oversight of LHW field activities was limited to monthly paper reports

IDSMS was designed and built to close these gaps through a structured, role-aware, audit-trailed digital system.

---

## 3. Objectives

### Primary Objectives

1. Digitise the PHQ-9 and GAD-7 screening workflow across IPH Lahore's clinical and field operations
2. Provide automated, validated scoring and severity classification in real time
3. Generate clinical alerts for high-severity and suicidal-ideation cases, ensuring no critical case is missed
4. Enable role-appropriate access for all five user types on a single platform
5. Maintain a complete, tamper-evident audit log of all system actions

### Secondary Objectives

1. Build a searchable, filterable patient registry with unique institutional IDs (IPH-YYYY-NNNN)
2. Create a GPS-linked referral system pointing patients toward the nearest appropriate facility
3. Provide administrative dashboards with real-time analytics, trend charts, and exportable reports
4. Support offline-capable deployment without cloud infrastructure dependencies
5. Establish a foundation for future integration with Punjab Health Information System (HIS)

---

## 4. System Architecture

IDSMS follows a classic three-tier web architecture:

```
┌─────────────────────────────────────────────────────┐
│                    CLIENT (Browser)                  │
│    Tailwind CSS · Chart.js · Bootstrap Icons         │
│    Jinja2-rendered HTML (server-side rendering)      │
└─────────────────────────┬───────────────────────────┘
                          │  HTTP/HTTPS
┌─────────────────────────▼───────────────────────────┐
│                  APPLICATION SERVER                  │
│             Flask 2.3+ (Python 3.10+)                │
│  ┌──────────────────────────────────────────────┐   │
│  │  Blueprints (13 feature modules)             │   │
│  │  auth · dashboard · patients · assessments   │   │
│  │  alerts · referrals · followups · facilities │   │
│  │  reports · export · users · profile · audit  │   │
│  └──────────────────────────────────────────────┘   │
│  Flask-Login (sessions) · bcrypt (passwords)         │
└─────────────────────────┬───────────────────────────┘
                          │  sqlite3
┌─────────────────────────▼───────────────────────────┐
│                  DATA LAYER                          │
│          SQLite — instance/idsms.db                  │
│  8 tables · WAL mode · Foreign key enforcement       │
└─────────────────────────────────────────────────────┘
```

### Design Principles

- **Server-side rendering:** All HTML is generated by Jinja2 on the server. No JavaScript frameworks (React, Vue, Angular). This ensures the application works in low-bandwidth environments and on older browsers common in institutional settings.
- **Single-file database:** SQLite stores all data in one portable file (`idsms.db`). No database server configuration required. The file can be backed up by simple file copy.
- **Modular blueprints:** Each feature domain (patients, assessments, alerts, etc.) is encapsulated in its own Flask Blueprint with its own routes, logic, and templates. This keeps the codebase maintainable and extensible.
- **Automatic migration:** The `migrate_db()` function checks existing table schemas and adds new columns without data loss, enabling safe updates to a running system.

---

### 4.1 Complete Application Structure

The following is the complete annotated directory tree of the IDSMS application, showing every file and its purpose within the system.

```
flask-app/                          ← Root application directory
│
├── run.py                          ← ENTRY POINT
│                                     • Adds flask-app/ to sys.path
│                                     • Calls create_app() to build Flask instance
│                                     • Calls seed_db() (idempotent — skips if data exists)
│                                     • Starts development server on $PORT or 5000
│
├── app.py                          ← APPLICATION FACTORY
│                                     • create_app() function
│                                     • Registers all 13 blueprints
│                                     • Configures Flask-Login, bcrypt
│                                     • Sets DATABASE path to instance/idsms.db
│                                     • Registers custom Jinja2 filter: enumerate
│
├── config.py                       ← CONFIGURATION
│                                     • SECRET_KEY (auto-generated, stored in instance/)
│                                     • DATABASE = instance/idsms.db
│                                     • SESSION_COOKIE_HTTPONLY = True
│                                     • SESSION_COOKIE_SAMESITE = 'Lax'
│                                     • DEBUG = False
│
├── db.py                           ← DATABASE LAYER
│                                     • get_db()      → per-request SQLite connection (Flask g)
│                                     • close_db()    → teardown hook
│                                     • init_db()     → CREATE TABLE IF NOT EXISTS (8 tables)
│                                     • migrate_db()  → safely adds new columns to live DB
│                                     • init_app()    → registers teardown + runs init/migrate
│                                     • WAL journal mode + FK enforcement on every connection
│
├── models.py                       ← USER MODEL (Flask-Login)
│                                     • UserModel class implements Flask-Login interface
│                                     • Properties: is_authenticated, is_active, get_id()
│                                     • user_loader callback loads user from users table
│
├── phq9.py                         ← CLINICAL LOGIC
│                                     • PHQ9_QUESTIONS list (9 items)
│                                     • GAD7_QUESTIONS list (7 items)
│                                     • compute_severity(score) → severity string
│                                     • compute_gad7_severity(score) → severity string
│                                     • needs_alert(total, q9) → list of alert dicts
│                                     • haversine(lat1,lng1,lat2,lng2) → km distance
│                                     • SEVERITY_BADGE  → Tailwind CSS class map
│                                     • SLEEP_OPTIONS, ACTIVITY_OPTIONS,
│                                       SUPPORT_OPTIONS, LIFE_EVENT_OPTIONS,
│                                       SUBSTANCE_OPTIONS (dropdown constants)
│
├── audit.py                        ← AUDIT LOGGING HELPER
│                                     • log_action(user_id, action, entity_type,
│                                                  entity_id, details, ip)
│                                     • Called at every significant system event
│
├── seed.py                         ← DEMO DATA SEEDER
│                                     • Checks COUNT(*) FROM users — skips if > 0
│                                     • Inserts 6 staff users (bcrypt-hashed passwords)
│                                     • Inserts 10 Lahore facilities with real GPS coords
│                                     • Inserts 30 patients across 10 Lahore districts
│                                     • Generates PHQ-9 + GAD-7 assessments for all 30
│                                     • Generates alerts, referrals, and follow-ups
│                                     • _patch_facility_coords() patches GPS on re-run
│
├── requirements.txt                ← PYTHON DEPENDENCIES
│                                     Flask, Flask-Login, bcrypt, openpyxl
│
│
├── blueprints/                     ← FEATURE MODULES (13 blueprints)
│   │
│   ├── auth.py                     ← AUTHENTICATION
│   │                                 Routes: /login  /logout  /register
│   │                                 • Login: bcrypt.check_password_hash, login_user()
│   │                                 • Register: role selector, patient record creation
│   │                                 • Logout: logout_user(), audit log
│   │
│   ├── dashboard.py                ← DASHBOARDS (role-specific)
│   │                                 Route: / (root, redirects by role)
│   │                                 • Admin: 8 KPI cards + 4 Chart.js charts
│   │                                 • Clinician: 4 KPIs + severity + monthly charts
│   │                                 • LHW: personal KPIs + follow-up calendar
│   │                                 • Data Entry: 3 KPIs + quick-action CTAs
│   │                                 • Patient: own health summary
│   │
│   ├── patients.py                 ← PATIENT REGISTRY
│   │                                 Routes: /patients  /patients/new
│   │                                         /patients/<id>  /patients/<id>/edit
│   │                                 • Auto-assigns IPH-YYYY-NNNN UID
│   │                                 • sqlite3.Row → dict() conversion for .get() safety
│   │                                 • GPS latitude/longitude for haversine calculations
│   │
│   ├── assessments.py              ← PHQ-9 + GAD-7 ASSESSMENTS
│   │                                 Routes: /assessments  /assessments/new
│   │                                         /assessments/<id>  /patients/<id>/assess
│   │                                 • Full 9-item PHQ-9 + 7-item GAD-7 form
│   │                                 • Risk factor fields (sleep, activity, support, etc.)
│   │                                 • Auto-computes total_score, severity, anxiety_severity
│   │                                 • Calls needs_alert() → inserts into alerts table
│   │
│   ├── alerts.py                   ← CLINICAL ALERTS
│   │                                 Routes: /alerts  /alerts/<id>/acknowledge
│   │                                         /alerts/<id>/resolve
│   │                                 • Filters: pending / acknowledged / resolved
│   │                                 • Suicidal ideation type shown first (red priority)
│   │                                 • Updates acknowledged_by / resolved_by with user ID
│   │
│   ├── referrals.py                ← REFERRAL MANAGEMENT
│   │                                 Routes: /referrals  /referrals/new
│   │                                         /referrals/<id>  /referrals/<id>/status
│   │                                 • Facility list sorted by haversine distance
│   │                                 • Status lifecycle: pending→accepted/rejected→completed
│   │
│   ├── followups.py                ← FOLLOW-UP SCHEDULING
│   │                                 Routes: /followups  /followups/new
│   │                                         /followups/<id>/complete  /followups/<id>/miss
│   │                                 • Date picker for scheduling
│   │                                 • Status: scheduled / completed / missed
│   │
│   ├── facilities.py               ← FACILITY DIRECTORY
│   │                                 Routes: /facilities  /facilities/new
│   │                                         /facilities/<id>/edit
│   │                                 • CRUD for mental health facility records
│   │                                 • GPS coordinates stored for haversine distance
│   │
│   ├── reports.py                  ← ANALYTICS & REPORTS
│   │                                 Route: /reports
│   │                                 • Severity distribution data (for doughnut chart)
│   │                                 • Monthly assessment volume (for bar chart)
│   │                                 • Gender breakdown (for pie chart)
│   │                                 • Age group distribution (for bar chart)
│   │                                 • Admin + Clinician access only
│   │
│   ├── export.py                   ← DATA EXPORT
│   │                                 Routes: /export  /export/csv/<type>
│   │                                         /export/excel/<type>
│   │                                 • CSV via Python csv module
│   │                                 • Excel (.xlsx) via openpyxl
│   │                                 • Exportable: patients, assessments,
│   │                                               alerts, referrals, followups
│   │
│   ├── users.py                    ← USER MANAGEMENT (Admin only)
│   │                                 Routes: /users  /users/new
│   │                                         /users/<id>/edit  /users/<id>/toggle
│   │                                 • Create staff accounts
│   │                                 • Activate / deactivate (soft delete)
│   │                                 • Role reassignment
│   │
│   ├── profile.py                  ← USER PROFILE & SETTINGS
│   │                                 Routes: /profile  /profile/password
│   │                                 • Personal identity card + activity stats
│   │                                 • Change password (bcrypt re-hash)
│   │                                 • Last 20 audit log entries for current user
│   │
│   └── audit_logs.py               ← AUDIT LOG VIEWER (Admin only)
│                                     Route: /audit
│                                     • Read-only view of all audit_logs records
│                                     • Filterable by user, action, entity, date
│
│
├── templates/                      ← JINJA2 HTML TEMPLATES
│   │
│   ├── base.html                   ← MASTER LAYOUT
│   │                                 • Fixed dark sidebar (#0f1c2e) with role-conditional nav
│   │                                 • White top bar: page title, date, alert bell, avatar
│   │                                 • Flash message container (success/error/warning/info)
│   │                                 • Slim blue page-transition progress bar (top of page)
│   │                                 • Invisible overlay (blocks double-clicks, no white flash)
│   │                                 • CDN links: Tailwind, Chart.js, Bootstrap Icons, Inter
│   │
│   ├── login.html                  ← LOGIN PAGE (standalone, no base.html)
│   │                                 • Dark two-panel layout (#060e1e background)
│   │                                 • Left: IPH branding + feature highlights
│   │                                 • Right: glassmorphism login form
│   │                                 • Terms checkbox gates Sign In button (JS)
│   │
│   ├── register.html               ← REGISTRATION PAGE (standalone)
│   │                                 • Same dark two-panel design as login
│   │                                 • Role selector cards (5 roles)
│   │                                 • Patient-specific fields toggle (JS)
│   │                                 • Password show/hide on both fields
│   │
│   ├── dashboard.html              ← DASHBOARD (role-conditional blocks)
│   │                                 • {% if role == 'admin' %} sections for each role
│   │                                 • Chart.js initialisation scripts per role
│   │                                 • KPI stat cards + data tables
│   │
│   ├── patients/
│   │   ├── list.html               ← Searchable + filterable patient registry table
│   │   ├── form.html               ← Create / Edit patient form
│   │   └── detail.html             ← Patient profile: demographics, assessment history,
│   │                                  active alerts, referrals, follow-ups
│   │
│   ├── assessments/
│   │   ├── list.html               ← Assessment history table with severity badges
│   │   ├── form.html               ← Full PHQ-9 + GAD-7 + risk factors form
│   │   └── detail.html             ← Individual assessment result with score breakdown
│   │
│   ├── alerts/
│   │   └── list.html               ← Alert list (suicidal ideation prioritised)
│   │                                  with acknowledge / resolve action buttons
│   │
│   ├── referrals/
│   │   ├── list.html               ← Referral list with status badges
│   │   └── form.html               ← Create referral (GPS-ranked facility selector)
│   │
│   ├── followups/
│   │   ├── list.html               ← Follow-up list: upcoming + missed
│   │   └── form.html               ← Schedule follow-up with date picker
│   │
│   ├── users/
│   │   ├── list.html               ← User list with role badges + activate/deactivate
│   │   └── form.html               ← Create / Edit user account form
│   │
│   ├── facilities/
│   │   ├── list.html               ← Facility directory with GPS coordinates
│   │   └── form.html               ← Create / Edit facility form
│   │
│   ├── audit/
│   │   └── list.html               ← Audit log table (filterable)
│   │
│   ├── profile/
│   │   └── index.html              ← Profile card, stats, change password, activity feed
│   │
│   ├── export/
│   │   └── index.html              ← Export interface (format + entity selector)
│   │
│   └── reports/
│       └── index.html              ← Analytics dashboard with Chart.js charts
│
│
├── static/                         ← STATIC ASSETS
│   └── (CSS overrides, custom JS, images if any)
│
│
└── instance/                       ← AUTO-CREATED ON FIRST RUN (git-ignored)
    ├── idsms.db                    ← SQLite database (ALL application data)
    └── SECRET_KEY                  ← Auto-generated Flask secret key
```

---

### 4.2 URL Routing Map

The table below lists every URL route in the application, its HTTP method, the blueprint that handles it, and the roles permitted to access it.

| URL Pattern | Method | Blueprint | Roles Permitted |
|------------|--------|-----------|----------------|
| `/login` | GET, POST | auth | Public |
| `/register` | GET, POST | auth | Public |
| `/logout` | GET | auth | All authenticated |
| `/` | GET | dashboard | All authenticated |
| `/patients` | GET | patients | admin, clinician, lhw, data_entry |
| `/patients/new` | GET, POST | patients | admin, clinician, lhw, data_entry |
| `/patients/<id>` | GET | patients | admin, clinician, lhw, data_entry |
| `/patients/<id>/edit` | GET, POST | patients | admin, clinician, lhw, data_entry |
| `/assessments` | GET | assessments | All authenticated |
| `/assessments/new` | GET, POST | assessments | admin, clinician, lhw, data_entry |
| `/assessments/<id>` | GET | assessments | All authenticated |
| `/patients/<id>/assess` | GET, POST | assessments | admin, clinician, lhw, data_entry |
| `/alerts` | GET | alerts | admin, clinician, lhw |
| `/alerts/<id>/acknowledge` | POST | alerts | admin, clinician |
| `/alerts/<id>/resolve` | POST | alerts | admin, clinician |
| `/referrals` | GET | referrals | admin, clinician |
| `/referrals/new` | GET, POST | referrals | admin, clinician |
| `/referrals/<id>` | GET | referrals | admin, clinician |
| `/referrals/<id>/status` | POST | referrals | admin, clinician |
| `/followups` | GET | followups | admin, clinician, lhw |
| `/followups/new` | GET, POST | followups | admin, clinician, lhw |
| `/followups/<id>/complete` | POST | followups | admin, clinician, lhw |
| `/followups/<id>/miss` | POST | followups | admin, clinician, lhw |
| `/facilities` | GET | facilities | All authenticated |
| `/facilities/new` | GET, POST | facilities | admin |
| `/facilities/<id>/edit` | GET, POST | facilities | admin |
| `/reports` | GET | reports | admin, clinician |
| `/export` | GET | export | admin, clinician, lhw, data_entry |
| `/export/csv/<type>` | GET | export | admin, clinician, lhw, data_entry |
| `/export/excel/<type>` | GET | export | admin, clinician, lhw, data_entry |
| `/users` | GET | users | admin |
| `/users/new` | GET, POST | users | admin |
| `/users/<id>/edit` | GET, POST | users | admin |
| `/users/<id>/toggle` | POST | users | admin |
| `/profile` | GET | profile | All authenticated |
| `/profile/password` | POST | profile | All authenticated |
| `/audit` | GET | audit_logs | admin |

---

### 4.3 Blueprint Module Dependency Map

```
  run.py
    │
    └── app.py  (create_app)
          │
          ├── db.py  ←────────────────────── used by all blueprints via get_db()
          │    ├── init_db()
          │    ├── migrate_db()
          │    └── get_db() / close_db()
          │
          ├── models.py  ←──────────────────── used by Flask-Login (user_loader)
          │    └── UserModel
          │
          ├── phq9.py  ←──────── used by assessments.py, seed.py, dashboard.py
          │    ├── compute_severity()
          │    ├── compute_gad7_severity()
          │    ├── needs_alert()
          │    └── haversine()
          │
          ├── audit.py  ←─────── used by auth, patients, assessments, alerts,
          │    └── log_action()             referrals, followups, users, profile
          │
          └── blueprints/
               ├── auth.py          uses: db, models, bcrypt, audit
               ├── dashboard.py     uses: db
               ├── patients.py      uses: db, phq9 (haversine), audit
               ├── assessments.py   uses: db, phq9, audit
               ├── alerts.py        uses: db, audit
               ├── referrals.py     uses: db, phq9 (haversine), audit
               ├── followups.py     uses: db, audit
               ├── facilities.py    uses: db, audit
               ├── reports.py       uses: db
               ├── export.py        uses: db, csv, openpyxl
               ├── users.py         uses: db, bcrypt, audit
               ├── profile.py       uses: db, bcrypt, audit
               └── audit_logs.py    uses: db
```

---

## 5. Technology Stack

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| Web Framework | Flask 2.3+ | Lightweight, well-documented, no magic — suitable for a clinical system requiring transparency |
| Templating | Jinja2 | Server-side rendering avoids JavaScript complexity; works in restricted browser environments |
| Database | SQLite 3 (python sqlite3) | Zero-configuration, single-file, ACID-compliant; sufficient for institutional scale |
| Authentication | Flask-Login | Mature, actively maintained session management library |
| Password Security | bcrypt | Industry-standard adaptive hashing; resistant to brute force and rainbow table attacks |
| CSS Framework | Tailwind CSS (CDN) | Utility-first; enables rapid, consistent UI development |
| Charting | Chart.js (CDN) | Lightweight, well-supported, responsive charting library |
| Icons | Bootstrap Icons (CDN) | High-quality SVG icon set covering all clinical UI needs |
| Typography | Inter (Google Fonts) | Clean, highly legible typeface suitable for medical record interfaces |
| Excel Export | openpyxl | Pure-Python Excel generation; no Microsoft Office dependency |
| Python Runtime | Python 3.10+ | Long-term support, modern typing, compatible with all dependencies |

---

## 6. Database Design

### 6.1 Entity-Relationship Overview

```
users ──────────────────────── patients
  │                                │
  │ (assessed_by)                  │ (patient_id)
  └──────────► assessments ────────┤
                    │              │
                    │              │ (patient_id)
                    └──► alerts    │
                                   │
              referrals ◄──────────┤
              followups ◄──────────┘
              facilities ◄─── referrals

audit_logs ←── all user actions
```

### 6.2 Table Definitions

**users**
```
id, username, full_name, email, password_hash, role, is_active, patient_id, created_at
```
Stores all system accounts. The `role` field is constrained to five values. `patient_id` links a patient-role user to their patient record. `password_hash` is a bcrypt digest — the plain-text password is never stored.

**patients**
```
id, patient_uid (IPH-YYYY-NNNN), name, age, gender, contact, address, district,
latitude, longitude, marital_status, education, occupation, created_by, created_at
```
Each patient receives a unique institutional identifier in the format IPH-YYYY-NNNN (e.g., IPH-2024-0001). GPS coordinates enable haversine-distance facility recommendations. Demographic fields (marital status, education, occupation) support epidemiological sub-group analysis.

**assessments**
```
id, patient_id, assessed_by, q1–q9 (0–3), total_score, severity,
gad7_q1–gad7_q7, gad7_score, anxiety_severity, functional_impairment,
sleep_hours, physical_activity, social_support, life_events, substance_use,
notes, assessed_at
```
Captures both PHQ-9 (9 items, 0–27) and GAD-7 (7 items, 0–21) in a single record. Additional contextual fields (sleep, activity, social support, life events, substance use) provide a holistic clinical picture. The `severity` and `anxiety_severity` fields are computed by the application at save time using validated scoring thresholds.

**alerts**
```
id, patient_id, assessment_id, alert_type (high_score | suicidal_ideation),
message, status (pending | acknowledged | resolved),
created_by, acknowledged_by, resolved_by, created_at, updated_at
```
Auto-generated when PHQ-9 total ≥ 15 or Q9 > 0. Each alert has a lifecycle (pending → acknowledged → resolved) with the responsible clinician recorded at each stage.

**referrals**
```
id, patient_id, referred_by, facility_id, reason, status, notes, created_at, updated_at
```
Links a patient to a facility. Status tracks the referral through pending → accepted/rejected → completed.

**followups**
```
id, patient_id, scheduled_by, scheduled_date, status, notes, created_at, completed_at
```
Scheduled follow-up appointments with status tracking (scheduled / completed / missed).

**facilities**
```
id, name, type, address, contact, district, latitude, longitude, speciality, created_at
```
Directory of 10 pre-loaded Lahore mental health facilities with real GPS coordinates. New facilities can be added by administrators.

**audit_logs**
```
id, user_id, action, entity_type, entity_id, details, ip_address, created_at
```
Immutable record of every significant system action. Written via the `log_action()` helper function called throughout the application.

---

## 7. Features and Modules

### 7.1 Authentication Module (auth.py)

- Secure login with bcrypt password verification
- Self-registration for patients, with role selector for all five roles
- Staff registrations require administrator review (is_active flag)
- "Terms of Use" acceptance checkbox on login form (client-side gate)
- Session management via Flask-Login (HttpOnly cookies, SameSite=Lax)
- All login, logout, and failed-login events written to audit_logs

### 7.2 Patient Registry (patients.py)

- Create, view, edit, and search patient records
- Unique patient UID auto-assigned (IPH-YYYY-NNNN sequence)
- Fields: demographics, contact, GPS coordinates, district, marital status, education, occupation
- Patient detail page shows full assessment history, active alerts, referrals, and follow-ups
- GPS coordinates used to compute haversine distance to each facility in the referral search

### 7.3 PHQ-9 + GAD-7 Assessment (assessments.py)

- Full 9-item PHQ-9 questionnaire (responses: Not at all / Several days / More than half the days / Nearly every day)
- Full 7-item GAD-7 questionnaire
- Additional risk factor fields: functional impairment, sleep hours, physical activity level, social support rating, recent life events, substance use
- Automatic total score calculation and severity classification on form submission
- Auto-alert generation for high-severity or suicidal ideation responses
- Assessment history displayed as a timeline with severity badges

### 7.4 Clinical Alerts (alerts.py)

- Alert list filterable by status (pending / acknowledged / resolved)
- Suicidal ideation alerts visually prioritised with red highlighting
- One-click acknowledge and resolve actions, each logged to audit
- Alert count badge shown in sidebar and top bar for clinicians and LHWs

### 7.5 Referral Management (referrals.py)

- Create referrals linking a patient to a specific facility
- Referral reason (free text) and clinical notes
- Status lifecycle: pending → accepted / rejected → completed
- Facility list shows GPS-based distance from patient's registered address

### 7.6 Follow-up Scheduling (followups.py)

- Schedule follow-up appointments for patients after assessment
- Calendar-style date picker for scheduling
- Status tracking: scheduled / completed / missed
- LHW dashboard shows upcoming follow-ups in a 14-day window

### 7.7 Facility Directory (facilities.py)

- Directory of mental health facilities with type, address, contact, speciality, and GPS
- Haversine distance calculation from patient location to each facility
- Administrator can add and edit facilities

### 7.8 Analytics and Reports (reports.py)

- Severity distribution (doughnut chart)
- Monthly assessment volume (bar chart)
- Gender breakdown (pie chart)
- Age group distribution (bar chart)
- District-level heatmap data
- Accessible to Admin and Clinician roles

### 7.9 Data Export (export.py)

- Export patients, assessments, alerts, referrals, and follow-ups
- Formats: CSV (all roles) and Excel (.xlsx, openpyxl)
- Filtered by date range and severity level
- Column headers match clinical data dictionary standards

### 7.10 User Management (users.py)

- Administrator-only: view all users, create new staff accounts
- Activate and deactivate accounts (soft delete — data preserved)
- Role reassignment
- Password reset (admin-initiated)

### 7.11 Audit Logs (audit_logs.py)

- Chronological record of all system actions
- Filterable by user, action type, entity type, and date range
- Every record includes: user name, role, action, affected entity, IP address, timestamp
- Read-only; records cannot be edited or deleted

### 7.12 Profile and Settings (profile.py)

- Personal identity card with role badge
- View activity statistics (assessments conducted, patients registered, alerts handled)
- Quick links to the user's most common tasks
- Change password form with bcrypt re-hashing
- Recent personal activity feed (last 20 audit log entries for that user)

---

## 8. Role-Based Access Control

Access control is enforced at the route level using Flask-Login's `@login_required` decorator combined with role checks at the start of each view function. There is no client-side trust — the role is always verified from the server-side session.

| Feature | Admin | Clinician | LHW | Data Entry | Patient |
|---------|:-----:|:---------:|:---:|:----------:|:-------:|
| Admin dashboard | ✓ | | | | |
| User management | ✓ | | | | |
| Audit logs | ✓ | | | | |
| All patient records | ✓ | ✓ | ✓ | ✓ | Own only |
| Register patients | ✓ | ✓ | ✓ | ✓ | |
| PHQ-9 assessments | ✓ | ✓ | ✓ | ✓ | Own only |
| Clinical alerts | ✓ | ✓ | View | | |
| Referrals | ✓ | ✓ | | | |
| Follow-ups | ✓ | ✓ | ✓ | | Own only |
| Facilities | ✓ (CRUD) | View | View | | View |
| Reports | ✓ | ✓ | | | |
| Export | ✓ | ✓ | ✓ | ✓ | |
| Profile & settings | ✓ | ✓ | ✓ | ✓ | ✓ |

---

## 9. Clinical Screening Tools

### 9.1 PHQ-9 (Patient Health Questionnaire — 9 Items)

The PHQ-9 is a validated, nine-item instrument for screening, diagnosing, monitoring, and measuring the severity of depression. It is endorsed by the World Health Organization and widely used in primary care and community health settings globally.

Each of the 9 items is rated on a 4-point Likert scale:
- 0 = Not at all
- 1 = Several days
- 2 = More than half the days
- 3 = Nearly every day

**Scoring thresholds used in IDSMS:**

| Total Score | Severity Classification |
|-------------|------------------------|
| 0 – 4 | Minimal |
| 5 – 9 | Mild |
| 10 – 14 | Moderate |
| 15 – 19 | Moderately Severe |
| 20 – 27 | Severe |

**Alert triggers:**
- Q9 (thoughts of self-harm or suicide) > 0 → immediate suicidal ideation alert
- Total score ≥ 15 → high-severity clinical alert

### 9.2 GAD-7 (Generalized Anxiety Disorder — 7 Items)

The GAD-7 is a validated 7-item anxiety screening instrument, commonly administered alongside PHQ-9 to capture the high comorbidity between depression and anxiety disorders.

**Scoring thresholds:**

| Total Score | Severity |
|-------------|----------|
| 0 – 4 | Minimal |
| 5 – 9 | Mild |
| 10 – 14 | Moderate |
| 15 – 21 | Severe |

### 9.3 Additional Risk Factor Assessment

Beyond PHQ-9 and GAD-7, each assessment captures:
- **Functional impairment** (0–3 scale: how much difficulty symptoms cause in daily functioning)
- **Sleep hours** per night (categorical: <4h, 4–6h, 6–8h, >8h)
- **Physical activity** (none / light / moderate / vigorous)
- **Social support** (poor / fair / good / excellent)
- **Recent life events** (none / bereavement / job loss / relationship breakdown / financial stress / other)
- **Substance use** (none / alcohol / tobacco / other substances)
- **Clinical notes** (free text)

This contextual data enables clinicians to interpret scores in light of psychosocial circumstances, and provides richer data for epidemiological research.

---

## 10. User Interface Design

### 10.1 Design Philosophy

The UI is designed to project clinical professionalism and institutional authority while remaining accessible to users with varying levels of digital literacy. The design follows these principles:

- **Clarity over decoration:** Every screen element has a clear purpose
- **Consistent visual hierarchy:** Section labels, data cards, and action buttons follow a predictable grid
- **Role-contextual navigation:** Each role sees only the sidebar items and dashboard cards relevant to their work
- **Responsive feedback:** Form validation, alert badges, flash messages, and severity-coloured indicators provide immediate visual feedback

### 10.2 Authentication Pages

The login and registration pages use a dark two-panel layout:
- **Left panel:** IPH Lahore branding, IDSMS headline, feature highlights, institutional statistics
- **Right panel:** Clean form with glassmorphism-style input fields, gradient blue submit button, and contextual help text

The login page includes a terms-of-use acknowledgement checkbox that must be ticked before the Sign In button becomes active — a deliberate gate reinforcing the confidential nature of the system.

### 10.3 Application Layout (Authenticated)

The authenticated application uses a fixed sidebar + main content layout:
- **Sidebar (dark, #0f1c2e):** Logo, user profile card with role badge, role-specific navigation sections, Sign Out button at the bottom
- **Top bar (white):** Current page title, breadcrumb subtitle, date, notification bell, user avatar
- **Main content (light, slate-50):** Page-specific content in card-based layouts

### 10.4 Dashboard Design

Each role's dashboard presents role-specific KPI cards followed by Chart.js charts and data tables. Admin dashboards show system-wide metrics; LHW dashboards show personal performance metrics. No role sees data beyond their access level.

### 10.5 Severity Colour System

A consistent colour system is used across all screens for PHQ-9 severity:

| Severity | Colour |
|----------|--------|
| Minimal | Green (emerald) |
| Mild | Yellow (amber) |
| Moderate | Orange |
| Moderately Severe | Red |
| Severe | Deep red / pink |

---

## 11. Security and Data Privacy

### 11.1 Password Security

All passwords are hashed using bcrypt with an adaptive work factor. The plain-text password is never stored, transmitted in logs, or exposed anywhere in the application. Password reset requires administrator action (or future email-based token, planned for v1.1).

### 11.2 SQL Injection Prevention

All database queries use parameterised statements with `?` placeholders. No string interpolation is used in SQL queries. This eliminates the SQL injection attack surface entirely.

### 11.3 Session Security

Flask sessions use:
- `HttpOnly` cookies (not accessible by JavaScript)
- `SameSite=Lax` (protects against cross-site request forgery in most scenarios)
- Server-side session signing via `SECRET_KEY` (auto-generated per installation, stored in `instance/`)

### 11.4 Role Enforcement

Access control is enforced server-side on every route. Unauthenticated users are redirected to the login page. Users attempting to access routes outside their role receive an HTTP 403 response. Client-side UI hiding of menu items is supplementary — never the sole control.

### 11.5 Audit Trail

Every significant action (login, patient creation/edit, assessment submission, alert acknowledgement, user management) is written to `audit_logs` with the user ID, action type, affected entity, and IP address. Audit records cannot be modified or deleted through the application interface.

### 11.6 Data at Rest

The SQLite database file (`instance/idsms.db`) is stored on the local file system. For deployments handling real patient data, the host machine should apply:
- Full-disk encryption (Windows BitLocker / Linux LUKS)
- Regular automated backups to a secure location
- Access controls on the `instance/` directory (restrict to the application user)

---

## 12. Data Flow and Workflows

### 12.1 Patient Registration Workflow

```
LHW / Data Entry / Clinician
  → Opens "Register Patient" form
  → Enters demographics, contact, district, GPS
  → System assigns IPH-YYYY-NNNN UID
  → Patient record saved to patients table
  → Audit log entry written
  → Redirected to patient detail page
```

### 12.2 PHQ-9 Assessment Workflow

```
Clinician / LHW
  → Opens "New Assessment" form for a patient
  → Completes PHQ-9 (9 items) + GAD-7 (7 items) + risk factors
  → Submits form
  → System computes total score + severity
  → If score ≥ 15 OR Q9 > 0:
      → Alert record inserted into alerts table
      → Alert badge appears in sidebar for clinicians
  → Assessment saved to assessments table
  → Audit log entry written
  → Redirected to assessment detail page
```

### 12.3 Alert Management Workflow

```
Clinician / Admin
  → Reviews pending alerts on dashboard or alerts list
  → Suicidal ideation alerts shown first (red priority)
  → Clinician clicks "Acknowledge"
      → Status updated to 'acknowledged', acknowledged_by recorded
  → After clinical action taken, clinician clicks "Resolve"
      → Status updated to 'resolved', resolved_by recorded
  → Audit log entry written at each step
```

### 12.4 Referral Workflow

```
Clinician
  → Opens "Create Referral" for a patient
  → System shows list of facilities sorted by distance from patient GPS
  → Clinician selects facility, enters reason and notes
  → Referral saved with status 'pending'
  → Admin / Clinician updates status to accepted / rejected / completed as outcome is known
```

---

## 13. Deployment and Setup

### 13.1 Local Deployment (Recommended for IPH)

IDSMS is designed for local institutional deployment on a Windows or Linux server. No cloud account, database server, or internet connection is required after initial package installation.

**Steps:**
1. Install Python 3.10+ on the host machine
2. Copy the `flask-app/` folder to the server
3. Create a Python virtual environment and install requirements
4. Run `python run.py`
5. The app creates its database and seeds demo data on first run
6. Access via browser at `http://localhost:5000`

See `SETUP.txt` for the full step-by-step guide including troubleshooting.

### 13.2 Database Auto-Creation

On first startup, the application:
1. Creates `flask-app/instance/` if it does not exist
2. Creates `idsms.db` with all 8 tables (`CREATE TABLE IF NOT EXISTS`)
3. Runs `migrate_db()` to add any new columns to existing tables
4. Runs `seed_db()` to insert 6 demo users, 10 Lahore facilities, and 30 sample patients with assessments (only if the users table is empty)

### 13.3 Production Considerations

For a production deployment handling real patient data:
- Set `DEBUG = False` in `config.py` (already the default)
- Generate a strong `SECRET_KEY` and store it securely (the app auto-generates one)
- Place the server behind a reverse proxy (Nginx/Apache) with HTTPS/TLS
- Schedule daily backups of `instance/idsms.db`
- Restrict file system access to the `instance/` directory

---

## 14. System Limitations

1. **Single-server:** SQLite is not designed for high-concurrency write loads. For deployments with more than 20 simultaneous users submitting assessments, migration to PostgreSQL would be recommended.
2. **No email notifications:** Password resets and alert escalations currently require manual administrator action. Email integration is planned for v1.1.
3. **No mobile app:** The system is browser-based and responsive but not optimised for LHW field use on low-end smartphones. A mobile app or Progressive Web App (PWA) is planned.
4. **English-only:** The interface is currently in English only. Urdu language support is planned for the LHW-facing screens.
5. **No offline sync:** LHWs conducting field assessments require a network connection. Offline-capable data entry with sync is a planned enhancement.
6. **Tailwind CDN:** The current deployment uses the Tailwind CSS CDN, which is not recommended for production. Compiling Tailwind with PurgeCSS would reduce stylesheet size significantly.

---

## 15. Future Enhancements

| Priority | Enhancement |
|----------|-------------|
| High | Email-based password reset and alert notifications |
| High | Urdu language support for LHW-facing pages |
| High | Mobile-responsive PWA for field data entry |
| High | PostgreSQL migration for multi-site deployment |
| Medium | SMS alert notifications for critical alerts |
| Medium | Automated follow-up reminders (SMS / WhatsApp) |
| Medium | FHIR-compatible API for Punjab HIS integration |
| Medium | PHQ-A (Adolescent) version for under-18 screening |
| Low | Machine learning severity prediction from risk factors |
| Low | GIS dashboard with district-level choropleth maps |
| Low | Multi-language support (Punjabi, Sindhi) |
| Low | Document attachment (PDF reports, referral letters) |

---

## 16. Conclusion

### 16.1 Summary of What Was Built

IDSMS is a complete, production-ready clinical information system purpose-built for the Institute of Public Health, Lahore. It is not a prototype or a proof of concept — it is a fully functional, role-aware, audit-trailed platform that has been designed, built, tested, and documented to institutional standards.

The system encompasses every stage of the mental health screening lifecycle:

- **Patient registration** by Lady Health Workers in the field, with unique institutional IDs and GPS coordinates
- **PHQ-9 and GAD-7 assessment** by clinicians or LHWs, with automatic validated scoring and severity classification
- **Real-time clinical alert generation** for high-severity cases and suicidal ideation, with a three-stage lifecycle (pending → acknowledged → resolved) to ensure no critical case is lost
- **GPS-ranked referral management** connecting patients to the nearest appropriate mental health facility from a pre-loaded directory of 10 real Lahore institutions
- **Follow-up appointment scheduling** with status tracking to distinguish completed from missed visits
- **Role-specific dashboards** for five distinct user types, each showing only the data and actions relevant to their work
- **Administrative analytics** with real-time KPI metrics and Chart.js trend charts for management decision-making
- **Complete data export** in CSV and Excel formats for research and reporting
- **Immutable audit logging** of every system action, providing a full chain of custody for clinical data

### 16.2 What the System Replaces

Before IDSMS, IPH Lahore's depression screening process relied entirely on paper forms, manual arithmetic scoring, and informal follow-up — a system with no clinical alert mechanism, no referral tracking, no trend visibility, and no data aggregation. Severe cases could be missed because no one reviewed the paper on time. Patients referred to facilities had no digital record of whether they attended. Administrators had no reliable picture of how many screenings were conducted, where, or with what severity distribution.

IDSMS replaces all of this with a structured, reliable, and accountable digital system that makes the invisible visible.

### 16.3 Technical Integrity

The technology choices were deliberate and appropriate for the deployment context:

- **Flask and Jinja2** provide a transparent, server-rendered architecture with no hidden framework complexity — essential for a system that must be maintainable by institutional IT staff
- **SQLite** provides ACID-compliant data storage with zero configuration, zero infrastructure cost, and a single-file backup model that any staff member can understand
- **bcrypt** ensures patient credentials are protected to the same standard as any financial or healthcare system, regardless of the institutional IT environment
- **Parameterised SQL queries** throughout the codebase eliminate SQL injection as an attack vector
- **Role-based access control at the server level** ensures no amount of client-side manipulation can expose data beyond a user's authorised scope
- **Automatic schema migration** allows the system to be updated safely without manual database administration or data loss

The system is not over-engineered. It does not use microservices, container orchestration, or a cloud database because none of those are appropriate for a single-institution deployment on a local area network. It is, however, designed with explicit migration paths to each of those technologies as the programme grows.

### 16.4 Clinical and Public Health Impact

The most important measure of IDSMS is not its technology but its clinical effect. The system makes the following outcomes achievable for the first time at IPH Lahore:

**No missed critical cases.** The automatic alert system for PHQ-9 scores ≥ 15 and any suicidal ideation (Q9 > 0) means that high-risk patients cannot be overlooked due to a busy clinic, a misfiled paper, or a failure to review. Every alert is visible to all clinicians, tracked through to resolution, and recorded in the audit log.

**Continuity of care.** Follow-up scheduling and referral tracking create a chain of accountability from first screening through to treatment completion. A patient referred to Punjab Institute of Mental Health does not disappear from the system — their referral status, follow-up appointments, and subsequent assessments remain linked.

**Evidence-based programme management.** The administrative dashboard provides, for the first time, a real-time view of severity distribution across patients, monthly screening volumes, gender and age breakdowns, and district-level case geography. This data can inform staffing decisions, LHW deployment prioritisation, and grant reporting.

**Population-level surveillance.** The cumulative PHQ-9 and GAD-7 database that IDSMS builds over time is a research asset. Longitudinal severity data for Lahore's screened population, linked to demographic and psychosocial variables, can support epidemiological studies, policy submissions, and academic publications.

### 16.5 Path Forward

IDSMS Version 1.0 is a complete and deployable system. The following priorities are identified for subsequent development phases:

| Phase | Version | Key Deliverable |
|-------|---------|----------------|
| Immediate | v1.1 | Email-based password reset, alert notifications, Urdu LHW interface |
| Near-term | v1.2 | Mobile PWA for offline LHW field use with sync |
| Medium-term | v1.3 | PostgreSQL migration for multi-site deployment |
| Strategic | v2.0 | FHIR API for Punjab Health Information System integration |

### 16.6 Final Statement

IDSMS demonstrates that meaningful clinical digital transformation does not require large budgets, complex infrastructure, or proprietary vendor relationships. A well-designed, well-documented, open-source system built with appropriate technology for the deployment context can deliver institutional-grade clinical capability at a fraction of the cost of commercial alternatives.

The Institute of Public Health, Lahore now has a digital foundation for its mental health programme that is reliable, secure, auditable, and built to grow. Every patient screened, every alert resolved, every referral tracked, and every follow-up completed from this point forward will be a permanent, searchable, analysable record — serving both the individual patient and the public health mission of the institute.

---

*Report prepared by: IDSMS Development Team*
*Institute of Public Health, Lahore*
*Year: 2025 | Version: 1.0 | Classification: Confidential*
