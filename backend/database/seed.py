"""Seed synthetic demo data for immediate demonstration and testing."""
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from backend.config import settings
from backend.models.tables import (
    User,
    PatientProfile,
    Doctor,
    Appointment,
    MedicalReport,
    Conversation,
    AgentActivityLog,
    HealthEducationArticle,
)
from backend.utils.security import hash_password
from backend.utils.pdf_utils import generate_sample_pdf_bytes, extract_text_from_pdf
from backend.agents.medical_report_agent import analyze_medical_report_text


SAMPLE_DOCTORS = [
    {
        "full_name": "Dr. Ananya Rao",
        "specialization": "General Medicine",
        "qualification": "MBBS, MD (Internal Medicine)",
        "experience_years": 12,
        "consultation_fee": 500,
        "hospital_branch": "CityCare Main Hospital, Indiranagar",
        "available_days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
        "available_slots": ["09:00 AM", "10:00 AM", "11:30 AM", "02:30 PM", "04:00 PM", "05:30 PM"],
        "bio": "Focuses on preventive primary care, fever evaluation, lifestyle disorders, and long-term wellness.",
        "rating": 4.9,
        "avatar_initials": "AR",
    },
    {
        "full_name": "Dr. Rajesh Kulkarni",
        "specialization": "Cardiology",
        "qualification": "MBBS, MD, DM (Cardiology)",
        "experience_years": 16,
        "consultation_fee": 900,
        "hospital_branch": "Heart & Vascular Wing, Koramangala",
        "available_days": ["Mon", "Tue", "Thu", "Fri"],
        "available_slots": ["09:30 AM", "10:30 AM", "12:00 PM", "03:00 PM", "04:30 PM"],
        "bio": "Senior cardiologist specializing in preventive heart screening, blood pressure, and lipid management.",
        "rating": 4.8,
        "avatar_initials": "RK",
    },
    {
        "full_name": "Dr. Meera Iyer",
        "specialization": "Dermatology",
        "qualification": "MBBS, MD (Dermatology)",
        "experience_years": 9,
        "consultation_fee": 700,
        "hospital_branch": "CityCare Skin Clinic, Jayanagar",
        "available_days": ["Mon", "Wed", "Fri", "Sat"],
        "available_slots": ["10:00 AM", "11:00 AM", "01:30 PM", "03:30 PM", "05:00 PM"],
        "bio": "Experienced in skin allergies, eczema, acne care, and preventive skin health counseling.",
        "rating": 4.8,
        "avatar_initials": "MI",
    },
    {
        "full_name": "Dr. Vikram Deshmukh",
        "specialization": "Orthopedics",
        "qualification": "MBBS, MS (Orthopedics)",
        "experience_years": 14,
        "consultation_fee": 800,
        "hospital_branch": "CityCare Main Hospital, Indiranagar",
        "available_days": ["Tue", "Wed", "Thu", "Sat"],
        "available_slots": ["09:30 AM", "11:00 AM", "02:00 PM", "04:00 PM"],
        "bio": "Specializes in joint health, sports injuries, ergonomics, and posture-related spine care.",
        "rating": 4.7,
        "avatar_initials": "VD",
    },
    {
        "full_name": "Dr. Priya Nair",
        "specialization": "Endocrinology",
        "qualification": "MBBS, MD, DM (Endocrinology)",
        "experience_years": 11,
        "consultation_fee": 850,
        "hospital_branch": "Metabolic Care Centre, Whitefield",
        "available_days": ["Mon", "Tue", "Thu", "Fri"],
        "available_slots": ["10:30 AM", "12:00 PM", "02:30 PM", "04:30 PM"],
        "bio": "Guides patients on thyroid balance, metabolic health, HbA1c monitoring, and nutrition habits.",
        "rating": 4.9,
        "avatar_initials": "PN",
    },
    {
        "full_name": "Dr. Siddharth Menon",
        "specialization": "Neurology",
        "qualification": "MBBS, MD, DM (Neurology)",
        "experience_years": 13,
        "consultation_fee": 950,
        "hospital_branch": "Neuro & Spine Wing, Koramangala",
        "available_days": ["Mon", "Wed", "Fri"],
        "available_slots": ["09:00 AM", "10:30 AM", "02:00 PM", "03:30 PM"],
        "bio": "Evaluates recurring headaches, migraines, vertigo, sleep disorders, and nerve health.",
        "rating": 4.8,
        "avatar_initials": "SM",
    },
    {
        "full_name": "Dr. Kavita Sharma",
        "specialization": "Pediatrics",
        "qualification": "MBBS, MD (Pediatrics)",
        "experience_years": 10,
        "consultation_fee": 600,
        "hospital_branch": "Family Health Wing, HSR Layout",
        "available_days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
        "available_slots": ["09:00 AM", "10:30 AM", "12:00 PM", "04:00 PM", "05:30 PM"],
        "bio": "Comprehensive child & adolescent care, immunizations, growth tracking, and parent counseling.",
        "rating": 4.9,
        "avatar_initials": "KS",
    },
    {
        "full_name": "Dr. Neha Verma",
        "specialization": "Gynecology",
        "qualification": "MBBS, MS (OBG)",
        "experience_years": 11,
        "consultation_fee": 750,
        "hospital_branch": "Women's Wellness Wing, Jayanagar",
        "available_days": ["Tue", "Wed", "Fri", "Sat"],
        "available_slots": ["10:00 AM", "11:30 AM", "02:30 PM", "04:30 PM"],
        "bio": "Dedicated to women's preventive healthcare, hormonal wellness, and antenatal counseling.",
        "rating": 4.8,
        "avatar_initials": "NV",
    },
]

SAMPLE_ARTICLES = [
    {
        "category": "Nutrition",
        "title": "Building a Balanced Indian Plate for Daily Energy",
        "summary": "A practical guide to balancing dal, whole grains, vegetables, and healthy fats for sustained energy.",
        "content": (
            "Balanced nutrition does not require complicated diets. Start by filling half your plate with seasonal "
            "vegetables and salads (palak, bhindi, carrots, cucumber, tomatoes), one quarter with protein sources "
            "(dal, rajma, chana, paneer, curd, eggs, or fish), and one quarter with complex whole grains such as "
            "roti, brown rice, ragi, or jowar.\n\n"
            "Keep added sugars low by choosing whole fruits over sweetened juices, and aim for less than 5 grams "
            "of total salt per day to support healthy blood pressure. Small swaps—like roasted chana or nuts instead "
            "of fried packaged snacks—add up meaningfully over weeks."
        ),
        "key_takeaways": [
            "Half the plate vegetables & fruits for fiber and micronutrients.",
            "Include protein at every major meal to preserve energy and satiety.",
            "Limit ultra-processed snacks, sugary drinks, and excess sodium.",
            "Hydrate steadily with water rather than waiting until very thirsty.",
        ],
        "reading_time_min": 4,
        "icon": "salad",
    },
    {
        "category": "Exercise",
        "title": "150 Minutes a Week: A Realistic Movement Plan",
        "summary": "Simple ways students and working professionals can hit WHO physical activity goals without burnout.",
        "content": (
            "Regular movement supports heart health, mood, sleep quality, and insulin sensitivity. The World Health "
            "Organization recommends at least 150 minutes of moderate aerobic activity per week—just 30 minutes a day, "
            "5 days a week—such as brisk walking, cycling, dancing, or swimming.\n\n"
            "Pair cardio with two short strength-training sessions each week (squats, push-ups, lunges, or resistance "
            "bands) and take a 2-minute stretch break every 45–60 minutes of sitting at a desk or laptop."
        ),
        "key_takeaways": [
            "Aim for 30 minutes of brisk walking 5 days a week.",
            "Add 2 days of simple bodyweight or resistance strength work.",
            "Break up long sitting stretches every hour to protect posture.",
            "Consistency beats intensity—start comfortably and progress gradually.",
        ],
        "reading_time_min": 3,
        "icon": "activity",
    },
    {
        "category": "Preventive Care",
        "title": "Annual Health Screenings You Should Know About",
        "summary": "Understanding routine preventive tests like CBC, Lipid Profile, HbA1c, and Vitamin D.",
        "content": (
            "Preventive screenings help identify subtle changes long before symptoms become noticeable. During a "
            "routine wellness visit, doctors often review blood pressure, BMI, lifestyle habits, and—depending on age "
            "and family history—basic blood panels such as Complete Blood Count (CBC), Fasting Glucose/HbA1c, Lipid "
            "Profile, Thyroid (TSH), Vitamin D, and Vitamin B12.\n\n"
            "Keep copies of your lab reports organized in one place so you and your physician can compare trends "
            "year over year instead of looking at isolated numbers."
        ),
        "key_takeaways": [
            "Track blood pressure and basic vitals at least once a year.",
            "Screening frequency depends on age, sex, and family history.",
            "Trend comparisons over time are more informative than a single test.",
            "Keep vaccinations up to date with your primary care clinic.",
        ],
        "reading_time_min": 5,
        "icon": "shield",
    },
    {
        "category": "Sleep",
        "title": "Sleep Hygiene: Improving Rest Without Gadgets",
        "summary": "Evidence-backed habits to fall asleep easier and wake up refreshed with 7–9 hours of quality rest.",
        "content": (
            "Quality sleep repairs tissues, consolidates memory, and regulates hormones that control appetite and stress. "
            "Consistency is key: try going to bed and waking up at roughly the same time every day.\n\n"
            "In the hour before sleep, dim room lighting and step away from bright phone screens. Avoid caffeine after "
            "mid-afternoon, keep your bedroom cool and quiet, and get 10–15 minutes of morning sunlight to anchor your "
            "circadian rhythm."
        ),
        "key_takeaways": [
            "Target 7–9 hours of consistent sleep each night.",
            "Pause screens 45–60 minutes before bedtime.",
            "Limit caffeine after 2–3 PM.",
            "Morning daylight strengthens your natural sleep-wake cycle.",
        ],
        "reading_time_min": 4,
        "icon": "moon",
    },
    {
        "category": "Mental Wellness",
        "title": "Managing Academic & Work Stress Safely",
        "summary": "Practical breathing tools, study boundaries, and free Indian mental health helplines.",
        "content": (
            "Short bursts of stress can sharpen focus, but chronic unrelieved stress affects sleep, digestion, "
            "immunity, and mood. Simple daily resets work surprisingly well: try 4-4-4-4 box breathing, a 20-minute "
            "outdoor walk without headphones, or writing down tomorrow's top three priorities before logging off.\n\n"
            "Talking openly with family, friends, or a counselor helps. In India, Tele-MANAS (14416) provides free, "
            "24/7 confidential mental health support in multiple languages."
        ),
        "key_takeaways": [
            "Use box breathing (4s inhale/hold/exhale/hold) to calm stress spikes.",
            "Take short screen-free breaks between deep work blocks.",
            "Prioritize sleep and social connection during busy exam seasons.",
            "Free 24/7 India helpline: Tele-MANAS at 14416.",
        ],
        "reading_time_min": 4,
        "icon": "brain",
    },
    {
        "category": "Heart Health",
        "title": "Understanding Cholesterol & Blood Pressure Numbers",
        "summary": "Plain-language guide to LDL, HDL, triglycerides, and everyday habits for heart wellness.",
        "content": (
            "Blood lipid panels typically list Total Cholesterol, LDL ('bad' cholesterol that can build up in vessels), "
            "HDL ('good' cholesterol that clears excess fat), and Triglycerides (energy fats linked to sugary/refined "
            "foods and sedentary routines).\n\n"
            "Heart-friendly habits include regular aerobic exercise, eating soluble fiber (oats, flaxseeds, fruits, "
            "legumes), avoiding tobacco completely, managing stress, and reviewing numbers periodically with a physician."
        ),
        "key_takeaways": [
            "Higher HDL and lower LDL generally support vascular health.",
            "Soluble fiber and regular walking help support healthy lipid levels.",
            "Tobacco cessation is the single strongest step for heart protection.",
            "Always interpret lab panels with your doctor considering overall risk.",
        ],
        "reading_time_min": 5,
        "icon": "heart",
    },
]


def seed_database(db: Session) -> None:
    """Idempotently populate initial synthetic data on first startup."""
    # 1. Seed Users
    patient = db.query(User).filter(User.email == "patient@healthai.demo").first()
    if not patient:
        patient = User(
            full_name="Aarav Sharma",
            email="patient@healthai.demo",
            hashed_password=hash_password("Patient@123"),
            role="patient",
            is_active=True,
        )
        db.add(patient)
        db.flush()
        db.add(
            PatientProfile(
                user_id=patient.id,
                date_of_birth="1998-05-14",
                gender="Male",
                blood_group="B+",
                phone="+91 98765 43210",
                address="42 MG Road, Indiranagar",
                city="Bengaluru",
                emergency_contact_name="Rohan Sharma (Brother)",
                emergency_contact_phone="+91 98765 43211",
                allergies="Mild dust pollen allergy",
                chronic_conditions="None reported",
                current_medications="Vitamin D3 supplement (weekly)",
                height_cm=175.0,
                weight_kg=71.0,
            )
        )

    admin = db.query(User).filter(User.email == "admin@healthai.demo").first()
    if not admin:
        admin = User(
            full_name="Dr. Admin Coordinator",
            email="admin@healthai.demo",
            hashed_password=hash_password("Admin@123"),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.flush()
        db.add(
            PatientProfile(
                user_id=admin.id,
                gender="Other",
                blood_group="O+",
                city="Bengaluru",
                phone="+91 80000 11223",
            )
        )

    db.commit()

    # 2. Seed Doctors
    if db.query(Doctor).count() == 0:
        for d in SAMPLE_DOCTORS:
            db.add(Doctor(**d))
        db.commit()

    # 3. Seed Health Education Articles
    if db.query(HealthEducationArticle).count() == 0:
        for a in SAMPLE_ARTICLES:
            db.add(HealthEducationArticle(**a))
        db.commit()

    # 4. Seed Sample Appointments
    if db.query(Appointment).count() == 0:
        doctors = db.query(Doctor).all()
        today = datetime.now().date()
        if len(doctors) >= 3:
            db.add_all(
                [
                    Appointment(
                        patient_id=patient.id,
                        doctor_id=doctors[0].id,
                        appointment_date=(today + timedelta(days=2)).isoformat(),
                        appointment_time="10:00 AM",
                        reason="Annual preventive wellness checkup and lab review",
                        status="scheduled",
                        notes="Please bring previous lab report PDF.",
                        created_by_agent=False,
                    ),
                    Appointment(
                        patient_id=patient.id,
                        doctor_id=doctors[1].id,
                        appointment_date=(today - timedelta(days=12)).isoformat(),
                        appointment_time="10:30 AM",
                        reason="Routine blood pressure & cholesterol screening",
                        status="completed",
                        notes="Patient advised regular brisk walking and balanced diet.",
                        created_by_agent=True,
                    ),
                    Appointment(
                        patient_id=patient.id,
                        doctor_id=doctors[2].id,
                        appointment_date=(today - timedelta(days=25)).isoformat(),
                        appointment_time="03:30 PM",
                        reason="Mild seasonal skin dryness consultation",
                        status="cancelled",
                        notes="Cancelled by patient due to exam schedule.",
                        created_by_agent=False,
                    ),
                ]
            )
            db.commit()

    # 5. Seed Sample Valid PDF Medical Report (parsed via PyPDF + Agent 3!)
    if db.query(MedicalReport).count() == 0:
        sample_filename = "sample_annual_health_panel_2026.pdf"
        stored_name = "seed_sample_annual_health_panel_2026.pdf"
        pdf_path = settings.upload_path / stored_name
        pdf_lines = [
            "Patient Name: Aarav Sharma (Synthetic Demo Record)",
            "Age / Sex: 28 Y / Male   |   Report Date: 2026-12-15",
            "Lab: CityCare Diagnostic Laboratory, Bengaluru",
            "-----------------------------------------------------------------",
            "COMPLETE BLOOD COUNT (CBC)",
            "Hemoglobin (Hb): 13.8 g/dL   (Ref: 12.0 - 17.5)",
            "WBC: 7200 /uL   (Ref: 4000 - 11000)",
            "RBC: 4.9 million/uL   (Ref: 4.2 - 5.9)",
            "Platelet Count: 265000 /uL   (Ref: 150000 - 450000)",
            "-----------------------------------------------------------------",
            "METABOLIC & LIPID PROFILE (Fasting)",
            "Fasting Blood Glucose: 94 mg/dL   (Ref: 70 - 99)",
            "HbA1c: 5.4 %   (Ref: 4.0 - 5.6)",
            "Total Cholesterol: 218 mg/dL   (Ref: 120 - 200)  [HIGH]",
            "LDL Cholesterol: 138 mg/dL   (Ref: 0 - 100)  [HIGH]",
            "HDL Cholesterol: 44 mg/dL   (Ref: 40 - 100)",
            "Triglycerides: 142 mg/dL   (Ref: 0 - 150)",
            "-----------------------------------------------------------------",
            "THYROID & VITAMINS",
            "TSH: 2.3 mIU/L   (Ref: 0.4 - 4.0)",
            "Vitamin D (25-OH): 19.5 ng/mL   (Ref: 30 - 100)  [LOW]",
            "Vitamin B12: 380 pg/mL   (Ref: 200 - 900)",
            "-----------------------------------------------------------------",
            "LIVER & KIDNEY",
            "Serum Creatinine: 0.9 mg/dL   (Ref: 0.6 - 1.3)",
            "ALT (SGPT): 28 U/L   (Ref: 7 - 56)",
            "Note: Synthetic demonstration report only. Discuss with a physician.",
        ]
        pdf_bytes = generate_sample_pdf_bytes("CityCare Diagnostics - Annual Health Panel", pdf_lines)
        pdf_path.write_bytes(pdf_bytes)
        extracted_text, page_count = extract_text_from_pdf(pdf_path)
        analysis = analyze_medical_report_text(
            extracted_text,
            sample_filename,
            db=db,
            user_id=patient.id,
            session_id="seed-report-01",
        )
        db.add(
            MedicalReport(
                user_id=patient.id,
                filename=sample_filename,
                stored_filename=stored_name,
                file_size_bytes=len(pdf_bytes),
                page_count=page_count,
                report_type=analysis["report_type"],
                extracted_text=extracted_text,
                summary=analysis["summary"],
                abnormal_findings=analysis["abnormal_findings"],
                lab_values=analysis["lab_values"],
                terminology_explanations=analysis["terminology_explanations"],
                recommendations=analysis["recommendations"],
                is_demo_mode=analysis["is_demo_mode"],
            )
        )
        db.commit()

    # 6. Seed Sample Conversation & Rich Agent Activity Logs
    if db.query(Conversation).count() == 0:
        session_id = "demo-welcome-session"
        now = datetime.now(timezone.utc)
        db.add_all(
            [
                Conversation(
                    user_id=patient.id,
                    session_id=session_id,
                    role="user",
                    content="I have been feeling mild fatigue and want tips on nutrition and checking my blood report.",
                    intent=None,
                    active_agents=[],
                    emergency_triggered=False,
                    safety_validated=True,
                    safety_notes=[],
                    is_demo_mode=True,
                    workflow_trace=[],
                    created_at=now - timedelta(minutes=12),
                ),
                Conversation(
                    user_id=patient.id,
                    session_id=session_id,
                    role="assistant",
                    content=(
                        "**[Demo Mode — Simulated AI Response]** *(Configure `GOOGLE_API_KEY` in `.env` for live Gemini responses.)*\n\n"
                        "### Welcome Back, Aarav!\n"
                        "I routed your request across our **Medical Report Analysis Agent**, **Symptom Information Agent**, "
                        "and **Health Education Agent**. Based on your sample annual health panel:\n"
                        "- **Vitamin D (19.5 ng/mL)** is below the standard range (30–100 ng/mL), which is commonly discussed alongside fatigue.\n"
                        "- **Total Cholesterol (218 mg/dL)** and **LDL (138 mg/dL)** are slightly above reference ranges.\n\n"
                        "Consider balanced meals rich in vegetables, fiber, and protein, plus discussing these results during your upcoming appointment with Dr. Ananya Rao."
                    ),
                    intent="multi_intent",
                    active_agents=[
                        "Patient Interaction Agent",
                        "Supervisor Agent",
                        "Symptom Information Agent",
                        "Medical Report Analysis Agent",
                        "Health Education Agent",
                    ],
                    emergency_triggered=False,
                    safety_validated=True,
                    safety_notes=["Passed safety check: No medical diagnosis or prescription claims detected."],
                    is_demo_mode=True,
                    processing_time_ms=42.8,
                    workflow_trace=[
                        {"step": 1, "agent": "Emergency Safety Gate", "action": "Immediate Red-Flag Check", "status": "success", "processing_time_ms": 0.4, "summary": "No emergency warning signs detected.", "timestamp": (now - timedelta(minutes=12)).isoformat()},
                        {"step": 2, "agent": "Patient Interaction Agent", "action": "Query Understanding", "status": "success", "processing_time_ms": 3.1, "summary": "Detected multi-intent: symptom, report, education.", "timestamp": (now - timedelta(minutes=12)).isoformat()},
                        {"step": 3, "agent": "Supervisor Agent", "action": "Intent Classification", "status": "success", "processing_time_ms": 2.4, "summary": "Assigned 3 specialized agents.", "timestamp": (now - timedelta(minutes=12)).isoformat()},
                        {"step": 4, "agent": "Medical Report Analysis Agent", "action": "Lab Report Explanation", "status": "success", "processing_time_ms": 14.2, "summary": "Referenced sample_annual_health_panel_2026.pdf.", "timestamp": (now - timedelta(minutes=12)).isoformat()},
                        {"step": 5, "agent": "Health Education Agent", "action": "Nutrition Guidance", "status": "success", "processing_time_ms": 11.5, "summary": "Provided balanced nutrition overview.", "timestamp": (now - timedelta(minutes=12)).isoformat()},
                        {"step": 6, "agent": "Supervisor Agent", "action": "Safety Validation", "status": "success", "processing_time_ms": 2.1, "summary": "Passed safety check.", "timestamp": (now - timedelta(minutes=12)).isoformat()},
                    ],
                    created_at=now - timedelta(minutes=11),
                ),
            ]
        )
        # Seed baseline logs across all 6 agents so Monitoring Dashboard is populated immediately
        baseline_logs = [
            ("Patient Interaction Agent", "Understand patient query & extract requirements", "success", 3.4, True),
            ("Symptom Information Agent", "Provide general symptom guidance (fever & fatigue)", "success", 18.6, True),
            ("Appointment Management Agent", "Check available Cardiology slots & book #2", "success", 24.1, False),
            ("Health Education Agent", "Generate balanced diet & exercise tips", "success", 12.9, True),
            ("Supervisor Agent", "Classify intent (multi_intent) & route agents", "success", 2.8, True),
            ("Supervisor Agent", "Safety validation passed (non-diagnostic)", "success", 1.9, True),
            ("Medical Report Analysis Agent", "Parse CBC reference ranges from uploaded PDF", "success", 31.2, True),
            ("Symptom Information Agent", "Check red-flag keywords (negative)", "success", 1.2, False),
        ]
        for idx, (aname, desc, st, ms, demo) in enumerate(baseline_logs):
            db.add(
                AgentActivityLog(
                    user_id=patient.id,
                    session_id=f"seed-session-{idx + 1}",
                    agent_name=aname,
                    task_description=desc,
                    status=st,
                    input_summary="Synthetic demonstration request",
                    output_summary="Completed cleanly within safety policy",
                    processing_time_ms=ms,
                    is_demo_mode=demo,
                    created_at=now - timedelta(minutes=(idx + 1) * 15),
                )
            )
        db.commit()
