# IDSMS — Integrated Depression Screening & Management System

A modular Flask-based web application for **depression screening, mental-health assessment, patient management, clinical alerts, referrals, follow-ups, reporting, and administrative management**.

The system is designed as an academic/project implementation for institutional mental-health workflows, with a focus on structured screening using **PHQ-9 and GAD-7**, role-based access, audit logging, and data management.

> **Project status:** Academic / Demonstration Project
> **Version:** 1.0
> **Backend:** Python + Flask
> **Database:** SQLite

---

## Table of Contents

* [Overview](#overview)
* [Key Features](#key-features)
* [Technology Stack](#technology-stack)
* [Application Architecture](#application-architecture)
* [Project Structure](#project-structure)
* [User Roles](#user-roles)
* [Database](#database)
* [Requirements](#requirements)
* [Installation](#installation)
* [Running the Application](#running-the-application)
* [Environment Variables](#environment-variables)
* [Demo Accounts](#demo-accounts)
* [First Startup](#first-startup)
* [PHQ-9 and GAD-7 Workflow](#phq-9-and-gad-7-workflow)
* [Clinical Alert Workflow](#clinical-alert-workflow)
* [Referral Workflow](#referral-workflow)
* [Clinician Approval Workflow](#clinician-approval-workflow)
* [Database Management](#database-management)
* [Resetting Demo Data](#resetting-demo-data)
* [Backup and Restore](#backup-and-restore)
* [Troubleshooting](#troubleshooting)
* [Development](#development)
* [Configuration](#configuration)
* [Security Notes](#security-notes)
* [Recommended .gitignore](#recommended-gitignore)
* [Future Improvements](#future-improvements)
* [Project Documentation](#project-documentation)
* [Disclaimer](#disclaimer)
* [License](#license)

---

## Overview

IDSMS (Integrated Depression Screening & Management System) is a Flask web application that provides a centralized workflow for mental-health screening and management, originally built for the Institute of Public Health (IPH), Lahore.

The system supports:

* Patient registration and management
* PHQ-9 depression screening
* GAD-7 anxiety screening
* Automatic severity calculation
* Automatic clinical alert generation
* Patient referrals to partner facilities
* Follow-up appointment management
* Mental-health facility directory with geolocation
* Role-specific dashboards
* Reports and analytics
* CSV/Excel exports
* User management and clinician credential approval
* Full audit logging
* Patient self-service functionality

The application uses a modular Flask Blueprint architecture so that each major feature is separated into its own module.

---

# Key Features

## Authentication

The application provides:

* Login
* Logout
* Patient self-registration
* Role-based access
* Flask-Login session management
* bcrypt password hashing
* Login/logout audit events

Passwords are never stored as plaintext. Passwords are hashed using bcrypt before being stored in the database.

---

## Role-Based Access Control

Different users receive different functionality depending on their assigned role.

Supported roles:

* Administrator
* Clinician
* Lady Health Worker (LHW)
* Data Entry
* Patient

Each role receives a different dashboard and set of permitted operations. Clinician, LHW, and Data Entry accounts require **admin approval** before their first login (see [Clinician Approval Workflow](#clinician-approval-workflow)).

---

## Patient Management

Authorized staff can manage patient records including:

* Patient registration
* Patient identifiers
* Demographic information (age, gender, marital status, education, occupation)
* Contact information
* Address and district
* Location coordinates
* Assessment history
* Referrals
* Follow-up appointments

Patient identifiers use the format:

```text
IPH-YYYY-NNNN
```

---

## PHQ-9 Screening

The system contains a complete 9-item PHQ-9 assessment workflow.

The application:

1. Presents the PHQ-9 questionnaire.
2. Records responses (each scored 0–3).
3. Calculates the total score.
4. Determines severity (`minimal`, `mild`, `moderate`, `moderately_severe`, `severe`).
5. Evaluates relevant risk conditions, including suicidal ideation (item 9).
6. Generates clinical alerts where appropriate.

Additional clinical context captured alongside PHQ-9 includes functional impairment, sleep, physical activity, social support, recent life events, and substance use.

---

## GAD-7 Screening

The application also supports the 7-item GAD-7 anxiety screening questionnaire.

The system calculates:

* Total score
* Anxiety severity (`minimal`, `mild`, `moderate`, `severe`)
* Associated assessment information

PHQ-9 and GAD-7 results are stored together with the patient's assessment history.

---

## Clinical Alerts

Assessments automatically generate alerts based on configured clinical conditions:

* Any endorsed suicidal ideation (PHQ-9 item 9 > 0)
* A high total PHQ-9 score (≥ 15) with item 9 == 0

Alerts move through the following states:

```text
Pending
   ↓
Acknowledged
   ↓
Resolved
```

The system records which users acknowledge and resolve each alert. High-priority conditions are displayed prominently in the alert workflow.

---

## Referrals

Staff can create and manage referrals for patients.

The referral workflow supports:

```text
Pending
   ↓
Accepted / Rejected
   ↓
Completed
```

Facilities can be selected based on geographic distance using stored latitude/longitude coordinates and a Haversine distance calculation.

---

## Follow-Up Management

The system provides follow-up scheduling.

Supported statuses include:

* Scheduled
* Completed
* Missed

Users can create, track, complete, and mark follow-up appointments as missed.

---

## Mental Health Facilities

The facility directory stores mental-health facility information, including type, address, contact number, district, and speciality.

Facility records include geographic coordinates.

The application uses the **Haversine formula** to calculate approximate distances between patients and facilities.

This allows facilities to be ordered based on geographic proximity for referral purposes.

---

## Reports and Analytics

The reporting module (restricted to Admin and Clinician roles) provides application-level analytics including:

* PHQ-9 severity distribution
* Gender distribution
* Age-band distribution
* Clinical trend statistics
* Follow-up and referral information

---

## CSV and Excel Export

Authorized users (Admin, LHW, Data Entry) can export supported data.

The application uses:

```text
OpenPyXL
```

for Excel workbook generation.

CSV export is also supported natively via Python's `csv` module.

---

## Clinician Credential Approval

New Clinician, LHW, and Data Entry accounts are created in a `pending` approval state and cannot log in until an administrator reviews and approves them.

Clinician registrations can include:

* Qualifications and degrees
* Institution
* Years of experience
* CNIC number and image
* Uploaded certificates

Administrators can approve, reject (with a reason), or review submitted credentials from the admin approvals dashboard.

---

## Audit Logging

Significant application actions are recorded in an audit log.

The audit system records:

* User
* Action
* Entity type
* Entity ID
* Details
* IP address
* Timestamp

Administrators can view the full audit history through the audit-log interface.

---

# Technology Stack

| Component             | Technology                    |
| ---------------------- | ------------------------------ |
| Programming Language   | Python 3.10+                   |
| Web Framework          | Flask 2.3+                     |
| Authentication         | Flask-Login                    |
| Password Hashing       | bcrypt                         |
| Database               | SQLite (WAL mode, FK enforced) |
| Database Access        | Python `sqlite3`                |
| Templates              | Jinja2                          |
| Excel Export           | OpenPyXL                        |
| Frontend               | HTML / CSS / Jinja2 templates   |
| Architecture           | Flask Blueprints (14 modules)   |
| Session Management     | Flask-Login / Flask sessions    |

---

# Application Architecture

The application follows a modular server-side architecture.

```text
                    ┌──────────────────────┐
                    │       Browser        │
                    │  HTML / CSS / Jinja2 │
                    └──────────┬───────────┘
                               │
                               │ HTTP
                               ▼
                    ┌──────────────────────┐
                    │    Flask Application │
                    │  Application Factory │
                    │       (app.py)       │
                    └──────────┬───────────┘
                               │
              ┌────────────────┼─────────────────┐
              │                │                 │
              ▼                ▼                 ▼
        Authentication     Blueprints        Reporting /
         (Flask-Login)   (14 route modules)    Export
              │                │                 │
              └────────────────┼─────────────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │      Data Layer      │
                    │        SQLite        │
                    │   instance/idsms.db  │
                    │   (WAL + FK ON)      │
                    └──────────────────────┘
```

The application uses Flask Blueprints to separate functionality into independent modules, each registered onto the app in `app.py`'s `create_app()` factory.

---

# Project Structure

```text
IDSMS-Project/
│
├── run.py                    # Entry point — starts the app
├── app.py                    # Flask application factory
├── config.py                 # App configuration
├── db.py                     # Schema, connections, migrations
├── models.py                 # User model (Flask-Login)
├── seed.py                   # One-time demo data seeder
├── audit.py                  # Audit log helper
├── phq9.py                   # PHQ-9 / GAD-7 question sets & scoring
├── requirements.txt
├── SETUP.txt
│
├── blueprints/
│   ├── auth.py                # Login, logout, registration
│   ├── dashboard.py           # Role-specific dashboards
│   ├── patients.py            # Patient CRUD
│   ├── assessments.py         # PHQ-9 + GAD-7 assessment CRUD
│   ├── alerts.py               # Clinical alert management
│   ├── referrals.py            # Referral management
│   ├── followups.py            # Follow-up scheduling
│   ├── facilities.py           # Facility directory CRUD
│   ├── reports.py              # Analytics & charts
│   ├── export.py               # CSV / Excel export
│   ├── users.py                 # User management (Admin only)
│   ├── profile.py               # User profile & settings
│   ├── admin_approvals.py       # Clinician credential approval
│   └── audit_logs.py            # Audit log viewer (Admin only)
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── admin/
│   ├── alerts/
│   ├── assessments/
│   ├── audit/
│   ├── export/
│   ├── facilities/
│   ├── followups/
│   ├── my_health/
│   ├── patients/
│   ├── profile/
│   ├── referrals/
│   ├── reports/
│   └── users/
│
├── static/
│
└── instance/
    └── idsms.db               # Auto-created on first run
```

---

# User Roles

## Administrator

Administrators have the highest level of access.

Capabilities include:

* Manage users
* Approve/reject clinician, LHW, and data entry registrations
* Activate/deactivate accounts
* Manage facilities
* View audit logs
* View reports
* Access system-wide data
* Export supported data

---

## Clinician

Clinicians can:

* View patients
* Create assessments
* Manage PHQ-9/GAD-7 assessments
* Manage clinical alerts (acknowledge / resolve)
* Create referrals
* Manage follow-ups
* View clinical reports

---

## Lady Health Worker (LHW)

LHW users can:

* Register patients in the field
* Conduct PHQ-9/GAD-7 screening
* View patients
* Manage follow-up activities
* Export supported patient data

---

## Data Entry

Data Entry users can:

* Enter patient records
* Edit patient information
* Enter assessment information on behalf of clinicians
* View patient history
* Export supported data

---

## Patient

Patients have access to self-service functionality.

They can:

* Register themselves at `/register`
* Log in immediately (no admin approval required)
* View their own health information
* Complete their own PHQ-9/GAD-7 assessments
* View assessment history
* View upcoming follow-up appointments
* Find nearby mental-health facilities

---

# Database

IDSMS uses SQLite.

No separate database server is required.

The default database is:

```text
instance/idsms.db
```

The database is automatically initialized when the application starts.

The project uses tables for:

```text
users
patients
assessments
alerts
referrals
followups
facilities
audit_logs
clinician_credentials
```

SQLite foreign-key enforcement and WAL journal mode are enabled by the database layer (`db.py`). Schema migrations (new columns, table restructuring) run automatically and non-destructively on every startup.

---

# Requirements

Before installing IDSMS, install:

* Python 3.10 or newer
* pip
* Git

Check Python:

```bash
python3 --version
```

Check pip:

```bash
pip3 --version
```

---

# Installation

## 1. Clone the repository

```bash
git clone https://github.com/<your-username>/IDSMS-Project.git
```

Move into the project:

```bash
cd IDSMS-Project
```

---

## 2. Create a virtual environment

### Linux / macOS

```bash
python3 -m venv venv
```

Activate it:

```bash
source venv/bin/activate
```

### Windows

```cmd
python -m venv venv
```

Activate it:

```cmd
venv\Scripts\activate
```

---

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

The main dependencies are:

```text
Flask
Flask-Login
bcrypt
openpyxl
```

---

# Running the Application

After activating the virtual environment:

```bash
python run.py
```

The application normally runs on:

```text
http://127.0.0.1:5000
```

Open that address in your browser.

---

# Environment Variables

The application supports configuration through environment variables.

## SESSION_SECRET

The Flask session secret can be supplied using:

```bash
export SESSION_SECRET="your-long-random-secret"
```

The application also has a fallback that generates a random secret when one is not supplied.

For production deployments, configure a persistent secret rather than relying on a generated value that may change between restarts.

---

## PORT

The application reads the port from:

```bash
PORT
```

Example:

```bash
export PORT=8080
python run.py
```

The application defaults to port:

```text
5000
```

---

# Demo Accounts

The project includes demo accounts through the seed process (`seed.py`), which only runs when the `users` table is empty.

| Role       | Email                     | Password     |
| ---------- | -------------------------- | ------------- |
| Admin      | `admin@iph.gov.pk`         | `Admin@123`   |
| Clinician  | `ali.hassan@iph.gov.pk`    | `Clinic@123`  |
| Clinician  | `sara.ahmed@iph.gov.pk`    | `Clinic@123`  |
| LHW        | `fatima.bibi@iph.gov.pk`   | `LHW@12345`   |
| LHW        | `zara.malik@iph.gov.pk`    | `LHW@12345`   |
| Data Entry | `usman.raza@iph.gov.pk`    | `Data@1234`   |

Seeding also creates 30 sample patients across Lahore districts, matching PHQ-9/GAD-7 assessments, alerts, referrals, follow-ups, and 10 real Lahore mental-health facilities with GPS coordinates.

**Do not use the demo credentials in a production deployment.**

Change or remove seeded credentials before exposing the application publicly.

Patients can register through:

```text
/register
```

---

# First Startup

On the first startup, the application initializes the SQLite database.

The startup process performs approximately the following sequence:

```text
python run.py
      │
      ▼
Create Flask application (app.py: create_app())
      │
      ▼
Initialize database (db.py: init_db())
      │
      ▼
Run migrations (db.py: migrate_db())
      │
      ▼
Check whether users exist
      │
      ├── Existing users → skip seed
      │
      └── No users → create demo data (seed.py: seed_db())
      │
      ▼
Start Flask server (Werkzeug, pre-bound socket)
```

The seed process is designed to avoid overwriting existing data when users already exist — on every subsequent restart, seeding is skipped entirely.

---

# PHQ-9 and GAD-7 Workflow

A typical assessment workflow is:

```text
Patient
   │
   ▼
Assessment
   │
   ├── PHQ-9 (9 items, 0–3 each)
   │
   └── GAD-7 (7 items, 0–3 each)
          │
          ▼
     Score Calculation
          │
          ▼
      Severity Level
          │
          ▼
    Clinical Alert Check (item 9 / total ≥ 15)
          │
          ▼
     Save Assessment
```

The scoring logic is implemented in:

```text
phq9.py
```

Severity bands (PHQ-9):

| Score | Severity           |
| ----- | -------------------- |
| 0–4   | Minimal               |
| 5–9   | Mild                   |
| 10–14 | Moderate                |
| 15–19 | Moderately Severe        |
| 20–27 | Severe                    |

---

# Clinical Alert Workflow

Assessment results are evaluated for conditions that may require alerts.

```text
Assessment Submitted
        │
        ▼
Score / Risk Evaluation (phq9.py: needs_alert())
        │
        ▼
Alert Generated
        │
        ▼
Pending
        │
        ├── Acknowledge
        │
        ▼
Acknowledged
        │
        ├── Resolve
        │
        ▼
Resolved
```

The alert functionality is implemented in:

```text
blueprints/alerts.py
```

---

# Referral Workflow

```text
Patient identified for referral
        │
        ▼
Referral Created (reason, facility, notes)
        │
        ▼
Pending
        │
        ├── Accepted → Completed
        │
        └── Rejected
```

Facility selection can be assisted by Haversine-based proximity ordering (`phq9.py: haversine_km()`).

---

# Clinician Approval Workflow

```text
User registers as Clinician / LHW / Data Entry
        │
        ▼
Account created — approval_status = "pending"
        │
        ▼
Admin reviews credentials
 (qualifications, CNIC, certificates)
        │
        ├── Approve → is_active = 1, can log in
        │
        └── Reject  → rejection_reason stored, login blocked
```

Patient self-registration bypasses this workflow entirely.

---

# Database Management

You can inspect the SQLite database using **DB Browser for SQLite**.

Database file:

```text
instance/idsms.db
```

Recommended database tool:

```text
https://sqlitebrowser.org
```

The database is portable because all application data is stored in a single SQLite file.

---

# Resetting Demo Data

To rebuild the demo database:

1. Stop the application.

2. Remove the existing database:

```bash
rm instance/idsms.db
```

3. Start the application again:

```bash
python run.py
```

The application will recreate the database and seed demo data.

> **Warning:** Removing the database permanently deletes the data stored in that database file. Back it up first if you need the data.

---

# Backup and Restore

To back up the database:

```bash
cp instance/idsms.db instance/idsms.db.backup
```

Or simply copy the database file to another location.

To restore a backup:

```bash
cp instance/idsms.db.backup instance/idsms.db
```

Then restart the application.

---

# Troubleshooting

## ModuleNotFoundError

If you see:

```text
ModuleNotFoundError
```

activate your virtual environment:

```bash
source venv/bin/activate
```

Then reinstall dependencies:

```bash
pip install -r requirements.txt
```

---

## Port Already in Use

If port 5000 is already occupied, use another port:

### Linux / macOS

```bash
PORT=8080 python run.py
```

### Windows CMD

```cmd
set PORT=8080
python run.py
```

Then open:

```text
http://127.0.0.1:8080
```

---

## Login Not Working With Demo Credentials

The database may have been reset — demo data is seeded only when the `users` table is empty.

```bash
rm instance/idsms.db
python run.py
```

---

## "Pending Admin Approval" on Login

Clinician, LHW, and Data Entry accounts require admin approval before first login. Log in as an admin and approve the account from the admin approvals dashboard, or seed/re-create the account as an already-approved role.

---

## White Screen / 500 Error on First Run

Delete the `instance/` folder and restart:

```bash
rm -rf instance/
python run.py
```

---

# Development

For development, the recommended workflow is:

```bash
git clone https://github.com/<your-username>/IDSMS-Project.git
cd IDSMS-Project

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt

python run.py
```

After making changes:

```bash
git status
git add .
git commit -m "Describe your changes"
git push
```

---

# Configuration

The main configuration is located in:

```text
config.py
```

Important configuration values include:

```text
SECRET_KEY
DATABASE
ITEMS_PER_PAGE
```

The application database defaults to:

```text
instance/idsms.db
```

Session cookies are configured as `HttpOnly` with `SameSite=Lax`.

---

# Security Notes

This repository is intended primarily for **academic, development, and demonstration purposes**.

Before deploying it to a real environment:

* Replace all demo credentials.
* Use a strong persistent `SESSION_SECRET`.
* Do not expose the SQLite database publicly.
* Do not commit `.env` files or secrets.
* Do not commit production credentials.
* Disable debug mode in production.
* Use HTTPS and enable `SESSION_COOKIE_SECURE`.
* Review authentication and authorization controls in each blueprint.
* Review CSRF protection before production deployment.
* Restrict access to patient information.
* Review file upload handling for clinician credential documents (CNIC/certificates) for path traversal and file-type validation.
* Use appropriate production database and backup controls.
* Review audit-log privacy requirements.
* Add rate limiting on `/login` and `/register`.
* Perform a complete security assessment before handling real patient data.

### Important

This project handles potentially sensitive health information in its data model. **Do not use real patient/clinical data in a public demonstration deployment without appropriate authorization, security controls, privacy protections, and legal/organizational approval.**

---

# Recommended `.gitignore`

Before pushing the project to GitHub, use a `.gitignore` similar to:

```gitignore
# Python
__pycache__/
*.py[cod]
*.pyo

# Virtual environment
venv/
.venv/
env/

# Environment files
.env
.env.*

# SQLite database
instance/*.db
instance/*.db-*
instance/*.sqlite
instance/*.sqlite3

# IDE
.vscode/
.idea/

# OS files
.DS_Store
Thumbs.db
```

If `instance/idsms.db` has already been committed to Git, adding it to `.gitignore` will **not remove it from Git history**. Remove it from tracking with:

```bash
git rm --cached instance/idsms.db
```

Then commit:

```bash
git add .gitignore
git commit -m "Remove local database from repository"
git push
```

If the database has ever contained real credentials or sensitive information, treat the repository history as potentially exposed and take appropriate remediation steps.

---

# Future Improvements

Potential future development areas include:

* Production-grade database support (PostgreSQL)
* Stronger authentication / MFA
* More granular permissions
* Automated testing
* REST API layer for mobile data collection
* Improved CSRF protections
* Security headers
* Rate limiting
* Production deployment configuration
* Containerization (Docker)
* Centralized logging
* Advanced analytics
* SMS/email notification system for alerts and follow-ups
* Improved accessibility
* Comprehensive security testing

---

# Project Documentation

Additional project documentation is available in:

```text
IDSMS_Project_Report.md
IDSMS_Feasibility_Report.md
SETUP.txt
```

These documents contain additional project, feasibility, architecture, setup, and implementation information.

---

# Disclaimer

IDSMS is an academic/software engineering project and should not be considered a replacement for professional clinical judgment, medical diagnosis, or a production healthcare information system.

Any clinical screening or severity information produced by the software should be interpreted by appropriately qualified professionals.

---

# License

No explicit license is currently defined for this project.

If you intend to make the repository open source, add an appropriate `LICENSE` file and specify the license here.
