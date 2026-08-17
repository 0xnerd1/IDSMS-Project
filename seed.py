import bcrypt
from db import get_db


def seed_db():
    db = get_db()

    existing = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing > 0:
        # Even on re-run, update facilities with coordinates if missing
        _patch_facility_coords(db)
        return

    def pw(plain: str) -> str:
        return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()

    users = [
        ("admin", "Dr. Admin Khan", "admin@iph.gov.pk", pw("Admin@123"), "admin"),
        ("dr_ali", "Dr. Ali Hassan", "ali.hassan@iph.gov.pk", pw("Clinic@123"), "clinician"),
        ("dr_sara", "Dr. Sara Ahmed", "sara.ahmed@iph.gov.pk", pw("Clinic@123"), "clinician"),
        ("lhw_fatima", "Fatima Bibi", "fatima.bibi@iph.gov.pk", pw("LHW@12345"), "lhw"),
        ("lhw_zara", "Zara Malik", "zara.malik@iph.gov.pk", pw("LHW@12345"), "lhw"),
        ("de_usman", "Usman Raza", "usman.raza@iph.gov.pk", pw("Data@1234"), "data_entry"),
    ]
    db.executemany(
        "INSERT INTO users (username, full_name, email, password_hash, role) VALUES (?,?,?,?,?)",
        users,
    )

    # Lahore facilities with real GPS coordinates
    facilities = [
        ("Services Hospital Lahore", "Government Hospital", "Jail Road, Lahore",
         "042-99200100", "Garden Town", 31.5497, 74.3294,
         "General Medicine, Psychiatry, Emergency"),
        ("Mayo Hospital Lahore", "Government Hospital", "Nila Gumbad, Lahore",
         "042-99211100", "Anarkali", 31.5679, 74.3168,
         "General Medicine, Surgery, Psychiatry"),
        ("Fountain House Lahore", "Psychiatric Centre", "House 16, Shadman II, Lahore",
         "042-35761999", "Shadman", 31.5246, 74.3290,
         "Psychiatry, Mental Health, Rehabilitation"),
        ("Institute of Public Health", "Public Health Institute", "Jail Road, Lahore",
         "042-99200490", "Garden Town", 31.5497, 74.3270,
         "Mental Health Screening, Public Health"),
        ("Lahore General Hospital", "Government Hospital", "Shadman, Lahore",
         "042-99263100", "Shadman", 31.5389, 74.3158,
         "General Medicine, Psychiatry"),
        ("DHQ Hospital Sheikhupura", "District Hospital", "GT Road, Sheikhupura",
         "056-9200200", "Sheikhupura", 31.7167, 73.9833,
         "General Medicine, Surgery"),
        ("Basic Health Unit Shahdara", "BHU", "Shahdara Town, Lahore",
         None, "Shahdara", 31.6033, 74.3667,
         "Primary Care, Mental Health Screening"),
        ("Jinnah Hospital Lahore", "Government Hospital", "Allama Iqbal Road, Lahore",
         "042-99231102", "Johar Town", 31.5074, 74.3292,
         "General Medicine, Psychiatry, Emergency"),
        ("Punjab Institute of Mental Health", "Psychiatric Hospital", "Multan Road, Lahore",
         "042-35761015", "Gulberg", 31.5007, 74.3398,
         "Psychiatry, Mental Health, Drug Rehabilitation"),
        ("Ittefaq Hospital", "Private Hospital", "Model Town, Lahore",
         "042-35168000", "Model Town", 31.4830, 74.3205,
         "General Medicine, Psychiatry"),
    ]
    db.executemany(
        """INSERT INTO facilities (name, type, address, contact, district, latitude, longitude, speciality)
           VALUES (?,?,?,?,?,?,?,?)""",
        facilities,
    )

    import random
    from datetime import datetime, timedelta
    from phq9 import compute_severity, compute_gad7_severity, needs_alert

    random.seed(42)

    # Lahore districts with approximate GPS centroids
    districts = [
        ("Gulberg", 31.5216, 74.3438),
        ("Model Town", 31.4830, 74.3205),
        ("DHA", 31.4844, 74.3997),
        ("Iqbal Town", 31.5026, 74.3161),
        ("Samanabad", 31.5451, 74.2928),
        ("Johar Town", 31.4728, 74.2812),
        ("Garden Town", 31.5193, 74.3272),
        ("Shahdara", 31.6033, 74.3667),
        ("Cantt", 31.5437, 74.3844),
        ("Ravi Town", 31.5924, 74.3087),
    ]

    marital_opts = ["Single", "Married", "Divorced", "Widowed"]
    education_opts = ["No formal education", "Primary", "Secondary", "Higher Secondary", "Graduate", "Post-Graduate"]
    occupation_opts = ["Unemployed", "Homemaker", "Labourer", "Farmer", "Self-employed", "Government employee",
                       "Private employee", "Student"]

    names_m = ["Muhammad Ali", "Ahmed Hassan", "Usman Khan", "Ibrahim Shah", "Bilal Raza",
               "Imran Butt", "Tariq Mahmood", "Zubair Ahmed", "Waseem Akhtar", "Faisal Nadeem",
               "Naveed Iqbal", "Shahid Hussain", "Asif Mehmood", "Junaid Aslam", "Hamid Rehman"]
    names_f = ["Ayesha Bibi", "Fatima Malik", "Zara Khan", "Sana Ahmed", "Nadia Hassan",
               "Rubina Begum", "Shabana Parveen", "Samina Akhtar", "Raheela Naz", "Hira Butt",
               "Amna Siddiqui", "Saira Batool", "Kiran Shehzadi", "Mariam Rashid", "Aroha Ghulam"]

    patient_rows = []
    for i in range(30):
        gender = "Male" if i % 2 == 0 else "Female"
        name = names_m[i % 15] if gender == "Male" else names_f[i % 15]
        uid = f"IPH-2024-{(i+1):04d}"
        age = random.randint(18, 65)
        contact = f"03{random.randint(10, 49)}-{random.randint(1000000, 9999999)}"
        dist_name, lat, lng = districts[i % len(districts)]
        # Add small random offset for realistic spread
        lat += random.uniform(-0.015, 0.015)
        lng += random.uniform(-0.015, 0.015)
        marital = random.choice(marital_opts)
        education = random.choice(education_opts)
        occupation = random.choice(occupation_opts)
        patient_rows.append((
            uid, name, age, gender, contact,
            f"House {i+1}, {dist_name}, Lahore",
            dist_name, round(lat, 6), round(lng, 6),
            marital, education, occupation, 2
        ))

    db.executemany(
        """INSERT INTO patients
           (patient_uid, name, age, gender, contact, address, district,
            latitude, longitude, marital_status, education, occupation, created_by)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        patient_rows,
    )

    patients = db.execute("SELECT id FROM patients ORDER BY id").fetchall()
    severities_dist = ["minimal"]*8 + ["mild"]*8 + ["moderate"]*6 + ["moderately_severe"]*5 + ["severe"]*3
    random.shuffle(severities_dist)

    from phq9 import SLEEP_OPTIONS, ACTIVITY_OPTIONS, SUPPORT_OPTIONS, LIFE_EVENT_OPTIONS, SUBSTANCE_OPTIONS

    for idx, patient in enumerate(patients):
        pid = patient["id"]
        sev_target = severities_dist[idx % len(severities_dist)]
        score_map = {"minimal": (0, 4), "mild": (5, 9), "moderate": (10, 14),
                     "moderately_severe": (15, 19), "severe": (20, 27)}
        lo, hi = score_map[sev_target]
        target_total = random.randint(lo, hi)

        qs = [0] * 9
        remaining = target_total
        for qi in range(9):
            val = min(3, remaining) if qi == 8 else random.randint(0, min(3, remaining))
            qs[qi] = val
            remaining -= val
            if remaining <= 0:
                break

        total = sum(qs)
        severity = compute_severity(total)

        # GAD-7
        gad_qs = [random.randint(0, 3) for _ in range(7)]
        gad_score = sum(gad_qs)
        anxiety_severity = compute_gad7_severity(gad_score)

        functional = random.randint(0, 3)
        sleep = random.choice(SLEEP_OPTIONS)
        activity = random.choice(ACTIVITY_OPTIONS)
        support = random.choice(SUPPORT_OPTIONS)
        life_event = random.choice(LIFE_EVENT_OPTIONS)
        substance = random.choice(SUBSTANCE_OPTIONS)

        days_ago = random.randint(0, 90)
        assessed_at = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")

        db.execute("""
            INSERT INTO assessments
            (patient_id, assessed_by, q1,q2,q3,q4,q5,q6,q7,q8,q9,
             total_score, severity,
             gad7_q1,gad7_q2,gad7_q3,gad7_q4,gad7_q5,gad7_q6,gad7_q7,
             gad7_score, anxiety_severity,
             functional_impairment, sleep_hours, physical_activity,
             social_support, life_events, substance_use,
             assessed_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            pid, 2, qs[0], qs[1], qs[2], qs[3], qs[4], qs[5], qs[6], qs[7], qs[8],
            total, severity,
            gad_qs[0], gad_qs[1], gad_qs[2], gad_qs[3], gad_qs[4], gad_qs[5], gad_qs[6],
            gad_score, anxiety_severity,
            functional, sleep, activity, support, life_event, substance,
            assessed_at,
        ))
        a_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]

        for alert in needs_alert(total, qs[8]):
            db.execute(
                """INSERT INTO alerts (patient_id, assessment_id, alert_type, message, status, created_by)
                   VALUES (?,?,?,?,?,?)""",
                (pid, a_id, alert["type"], alert["message"],
                 random.choice(["pending", "acknowledged", "resolved"]) if random.random() > 0.5 else "pending",
                 2)
            )

        if severity in ("moderate", "moderately_severe", "severe") and random.random() > 0.4:
            facility_id = random.randint(1, 10)
            status = random.choice(["pending", "accepted", "completed"])
            db.execute(
                """INSERT INTO referrals (patient_id, referred_by, facility_id, reason, status)
                   VALUES (?,?,?,?,?)""",
                (pid, 2, facility_id,
                 f"Referral for {severity.replace('_', ' ')} depression management.", status)
            )

        fu_date = (datetime.now() + timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
        fu_status = random.choice(["scheduled", "completed", "scheduled"])
        db.execute(
            """INSERT INTO followups (patient_id, scheduled_by, scheduled_date, status)
               VALUES (?,?,?,?)""",
            (pid, 2, fu_date, fu_status)
        )

    db.commit()
    print("[IDSMS] Database seeded successfully.")


def _patch_facility_coords(db):
    """Update existing facilities with coordinates if not yet set."""
    coords = {
        "Services Hospital Lahore": ("Garden Town", 31.5497, 74.3294,
                                     "General Medicine, Psychiatry, Emergency"),
        "Mayo Hospital Lahore": ("Anarkali", 31.5679, 74.3168,
                                 "General Medicine, Surgery, Psychiatry"),
        "Fountain House Lahore": ("Shadman", 31.5246, 74.3290,
                                  "Psychiatry, Mental Health, Rehabilitation"),
        "Institute of Public Health": ("Garden Town", 31.5497, 74.3270,
                                       "Mental Health Screening, Public Health"),
        "DHQ Hospital Sheikhupura": ("Sheikhupura", 31.7167, 73.9833,
                                     "General Medicine, Surgery"),
        "Basic Health Unit Shahdara": ("Shahdara", 31.6033, 74.3667,
                                       "Primary Care, Mental Health Screening"),
    }
    for name, (district, lat, lng, spec) in coords.items():
        db.execute("""
            UPDATE facilities SET district=?, latitude=?, longitude=?, speciality=?
            WHERE name=? AND (latitude IS NULL OR latitude=0)
        """, (district, lat, lng, spec, name))
    db.commit()
