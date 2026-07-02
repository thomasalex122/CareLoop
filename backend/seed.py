"""
CareLoop — seed.py
Generates 50+ realistic demo patients with full visit histories,
follow-up messages, and patient replies.

Usage:
    cd backend
    python seed.py

Rate limiting: adds asyncio.sleep(5) between Gemini calls to stay 
within the 15 RPM free-tier limit. Uses round-robin keys automatically
via agent_service.

Total Gemini calls: ~1-2 per patient (message generation only).
Sentiment detection skipped in seed (uses preset values) to save quota.
"""

import asyncio
import random
import secrets
import sys
import os
from datetime import date, datetime, timezone, timedelta

# Add backend/ to path so imports work
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pwdlib import PasswordHash
from sqlalchemy import select

from app.database import AsyncSessionLocal, create_tables
from app.models import User, Patient, Appointment, Visit, Message
from app.models.clinic_settings import ClinicSettings
from app.services import cognee_service
import app.models  # noqa — registers all models

password_hash = PasswordHash.recommended()

# ── Demo Data ────────────────────────────────────────────────────────────────

STAFF_USERS = [
    {"email": "doctor@careloop.app", "password": "demo1234", "name": "Dr. Arjun Naik", "role": "doctor"},
    {"email": "staff@careloop.app",  "password": "demo1234", "name": "Priya Sharma",   "role": "staff"},
]

DIAGNOSES = [
    {
        "diagnosis": "Type 2 Diabetes",
        "medications": [{"name": "Metformin", "dose": "500mg", "frequency": "2x/day with meals"}],
        "tests_ordered": ["HbA1c", "Fasting Blood Sugar"],
        "instructions": "Take Metformin with food to reduce nausea. Monitor blood sugar daily. Reduce sugar intake.",
        "follow_up_days": 14,
    },
    {
        "diagnosis": "Hypertension",
        "medications": [{"name": "Amlodipine", "dose": "5mg", "frequency": "Once daily in the morning"}],
        "tests_ordered": ["ECG", "Kidney Function Test"],
        "instructions": "Take medication at the same time each day. Reduce salt intake. Avoid stress.",
        "follow_up_days": 21,
    },
    {
        "diagnosis": "Upper Respiratory Infection",
        "medications": [
            {"name": "Amoxicillin", "dose": "500mg", "frequency": "3x/day for 5 days"},
            {"name": "Paracetamol", "dose": "500mg", "frequency": "As needed for fever/pain"},
        ],
        "tests_ordered": [],
        "instructions": "Complete the full course of antibiotics. Rest and drink plenty of fluids.",
        "follow_up_days": 7,
    },
    {
        "diagnosis": "Hypothyroidism",
        "medications": [{"name": "Levothyroxine", "dose": "50mcg", "frequency": "Once daily, 30 min before breakfast"}],
        "tests_ordered": ["TSH", "T3", "T4"],
        "instructions": "Take on empty stomach. Avoid calcium/iron supplements within 4 hours of dose.",
        "follow_up_days": 42,
    },
    {
        "diagnosis": "Iron Deficiency Anemia",
        "medications": [{"name": "Ferrous Sulfate", "dose": "325mg", "frequency": "Once daily with Vitamin C"}],
        "tests_ordered": ["CBC", "Serum Ferritin"],
        "instructions": "Take with orange juice to improve absorption. May cause dark stools — normal.",
        "follow_up_days": 30,
    },
    {
        "diagnosis": "Urinary Tract Infection",
        "medications": [
            {"name": "Nitrofurantoin", "dose": "100mg", "frequency": "2x/day for 7 days"},
            {"name": "Phenazopyridine", "dose": "200mg", "frequency": "3x/day for 2 days for pain"},
        ],
        "tests_ordered": ["Urine Culture"],
        "instructions": "Drink plenty of water. Complete the full antibiotic course.",
        "follow_up_days": 7,
    },
    {
        "diagnosis": "Gastroesophageal Reflux Disease (GERD)",
        "medications": [{"name": "Omeprazole", "dose": "20mg", "frequency": "Once daily before breakfast"}],
        "tests_ordered": [],
        "instructions": "Avoid spicy food, coffee, and alcohol. Eat smaller meals. Don't lie down within 2 hours of eating.",
        "follow_up_days": 14,
    },
    {
        "diagnosis": "Migraine",
        "medications": [
            {"name": "Sumatriptan", "dose": "50mg", "frequency": "At onset, may repeat after 2 hours"},
            {"name": "Propranolol", "dose": "40mg", "frequency": "2x/day for prevention"},
        ],
        "tests_ordered": [],
        "instructions": "Take Sumatriptan at first sign of migraine. Keep a headache diary. Avoid known triggers.",
        "follow_up_days": 30,
    },
    {
        "diagnosis": "Vitamin D Deficiency",
        "medications": [{"name": "Cholecalciferol", "dose": "60,000 IU", "frequency": "Once weekly for 8 weeks"}],
        "tests_ordered": ["Serum Vitamin D", "Calcium"],
        "instructions": "Take with a fatty meal for better absorption. Get 15-20 minutes of sunlight daily.",
        "follow_up_days": 60,
    },
    {
        "diagnosis": "Lower Back Pain",
        "medications": [
            {"name": "Diclofenac", "dose": "50mg", "frequency": "2x/day after meals"},
            {"name": "Cyclobenzaprine", "dose": "5mg", "frequency": "At night for muscle relaxation"},
        ],
        "tests_ordered": ["X-Ray Lumbar Spine"],
        "instructions": "Apply heat or ice. Gentle stretching. Avoid lifting heavy objects. Sleep on a firm mattress.",
        "follow_up_days": 14,
    },
]

PATIENT_PROFILES = [
    ("Ramesh Naik", "M", 58), ("Priya Iyer", "F", 35), ("Suresh Kumar", "M", 45),
    ("Anita Sharma", "F", 52), ("Vijay Patel", "M", 63), ("Meena Reddy", "F", 41),
    ("Arjun Singh", "M", 29), ("Kavitha Nair", "F", 38), ("Ravi Krishnan", "M", 55),
    ("Sunita Rao", "F", 47), ("Mohan Das", "M", 70), ("Lakshmi Menon", "F", 33),
    ("Deepak Joshi", "M", 44), ("Rekha Gupta", "F", 60), ("Anil Verma", "M", 37),
    ("Pooja Mehta", "F", 28), ("Sanjay Bose", "M", 51), ("Geeta Pillai", "F", 43),
    ("Rahul Khanna", "M", 32), ("Nirmala Devi", "F", 65), ("Ajay Malhotra", "M", 48),
    ("Sushma Patil", "F", 39), ("Vinod Tiwari", "M", 56), ("Radha Krishnamurti", "F", 50),
    ("Kiran Bhat", "M", 27), ("Asha Pandey", "F", 44), ("Manoj Sinha", "M", 61),
    ("Usha Kulkarni", "F", 36), ("Ganesh Rao", "M", 53), ("Meera Jain", "F", 42),
    ("Prakash Nair", "M", 67), ("Savita Mishra", "F", 31), ("Santosh Ghosh", "M", 49),
    ("Kamla Sharma", "F", 58), ("Dilip Chatterjee", "M", 40), ("Nalini Pillai", "F", 34),
    ("Balaji Venkat", "M", 46), ("Sarla Gupta", "F", 72), ("Naresh Patel", "M", 38),
    ("Pushpa Devi", "F", 55), ("Subhash Yadav", "M", 62), ("Manju Singh", "F", 29),
    ("Hemant Joshi", "M", 44), ("Sonal Shah", "F", 37), ("Rajan Pillai", "M", 59),
    ("Veena Nambiar", "F", 48), ("Girish Kamath", "M", 33), ("Padma Rao", "F", 66),
    ("Ashok Desai", "M", 54), ("Chitra Iyer", "F", 41),
]

REPLY_TEMPLATES = {
    "positive": [
        "Feeling much better, thank you!",
        "The medication is working well. No issues.",
        "I took the test. Results should be ready tomorrow.",
        "Yes, I'll be there for the follow-up!",
        "Great, thank you for the reminder. I'll come in.",
    ],
    "negative": [
        "feeling nauseous after taking it",
        "I have a bad headache and can't sleep",
        "The stomach pain is getting worse",
        "I skipped a few doses because of the side effects",
        "My blood sugar is still high",
    ],
    "neutral": [
        "Okay, I'll try that.",
        "Got it, thank you.",
        "I'll get the test done this week.",
        "Can I reschedule the follow-up?",
        "When should I take the second dose?",
    ],
}

SENTIMENT_MAP = {
    "positive": ("positive", None),
    "negative": ("negative", "low"),
    "neutral": ("neutral", None),
}


# ── Helper functions ──────────────────────────────────────────────────────────

def random_dob(age: int) -> date:
    year = date.today().year - age
    return date(year, random.randint(1, 12), random.randint(1, 28))


def random_phone() -> str:
    return f"9{random.randint(100000000, 999999999)}"


def random_past_date(days_back_min: int, days_back_max: int) -> date:
    delta = random.randint(days_back_min, days_back_max)
    return date.today() - timedelta(days=delta)


# ── Seed functions ────────────────────────────────────────────────────────────

async def seed_staff(db):
    print("👤 Seeding staff users...")
    for u in STAFF_USERS:
        result = await db.execute(select(User).where(User.email == u["email"]))
        if result.scalar_one_or_none():
            print(f"   ⏭  {u['email']} already exists")
            continue
        user = User(
            email=u["email"],
            password_hash=password_hash.hash(u["password"]),
            name=u["name"],
            role=u["role"],
            clinic_name="Dr. Naik's Clinic",
        )
        db.add(user)
    await db.commit()
    print("   ✅ Staff seeded")


async def seed_availability(db):
    print("📅 Seeding clinic availability...")
    result = await db.execute(select(ClinicSettings).limit(1))
    if result.scalar_one_or_none():
        print("   ⏭  Availability already set")
        return
    settings_list = [
        ClinicSettings(day_of_week=i, start_time="09:00", end_time="17:00",
                       slot_duration=30, is_available=(i < 6))
        for i in range(7)
    ]
    db.add_all(settings_list)
    await db.commit()
    print("   ✅ Availability seeded (Mon-Sat 9-5, 30-min slots)")


async def seed_patient(db, name: str, gender: str, age: int, cognee_enabled: bool = True):
    """Create one patient with a full history."""
    phone = random_phone()
    dob = random_dob(age)
    access_token = secrets.token_urlsafe(8)
    diagnosis_data = random.choice(DIAGNOSES)

    # Visit date: 3-60 days ago
    visit_date = random_past_date(3, 60)
    appt_date = visit_date
    time_slots = ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
                  "14:00", "14:30", "15:00", "15:30", "16:00"]

    patient = Patient(
        name=name,
        phone=phone,
        date_of_birth=dob,
        age=age,
        gender=gender.lower(),
        access_token=access_token,
    )
    db.add(patient)
    await db.flush()  # get patient.id

    patient.cognee_dataset = f"patient_{patient.id}"

    # Appointment
    appt = Appointment(
        patient_id=patient.id,
        date=appt_date,
        time_slot=random.choice(time_slots),
        reason=f"Complaints related to {diagnosis_data['diagnosis']}",
        status="completed",
    )
    db.add(appt)
    await db.flush()

    # Visit
    follow_up_date = visit_date + timedelta(days=diagnosis_data["follow_up_days"])
    visit = Visit(
        patient_id=patient.id,
        appointment_id=appt.id,
        diagnosis=diagnosis_data["diagnosis"],
        medications=diagnosis_data["medications"],
        tests_ordered=diagnosis_data["tests_ordered"],
        instructions=diagnosis_data["instructions"],
        follow_up_date=follow_up_date,
    )
    db.add(visit)
    await db.flush()

    # Generate follow-up messages
    messages_to_add = []
    days_since_visit = (date.today() - visit_date).days

    followup_schedule = [
        (0, "instruction", f"Hi {name.split()[0]}! Here are your instructions from today's visit:\n\n"
            f"💊 {', '.join(m['name'] + ' ' + m['dose'] + ' — ' + m['frequency'] for m in diagnosis_data['medications'])}\n"
            f"{'🔬 Tests: ' + ', '.join(diagnosis_data['tests_ordered']) + chr(10) if diagnosis_data['tests_ordered'] else ''}"
            f"📅 Follow-up: {follow_up_date.strftime('%B %d')}\n\n{diagnosis_data['instructions']}"),
        (3, "check_in", f"Hi {name.split()[0]}, just checking in! How are you feeling after starting your {diagnosis_data['medications'][0]['name']}? Any concerns?"),
        (7, "reminder", f"Hi {name.split()[0]}! Reminder: {'Please get your ' + ', '.join(diagnosis_data['tests_ordered']) + ' test done this week.' if diagnosis_data['tests_ordered'] else 'Keep taking your medication as prescribed.'}"),
        (12, "reminder", f"Hi {name.split()[0]}! Your follow-up appointment is in 2 days ({follow_up_date.strftime('%B %d')}). Can you make it? Reply YES or RESCHEDULE."),
    ]

    for day_offset, msg_type, content in followup_schedule:
        scheduled_at = datetime.combine(visit_date, datetime.min.time()).replace(tzinfo=timezone.utc) + timedelta(days=day_offset)
        sent_at = scheduled_at if days_since_visit >= day_offset else None
        msg = Message(
            patient_id=patient.id,
            visit_id=visit.id,
            direction="outbound",
            content=content,
            message_type=msg_type,
            scheduled_for=scheduled_at,
            sent_at=sent_at,
        )
        messages_to_add.append(msg)

    # Add patient replies for days that have passed
    if days_since_visit >= 3:
        reply_type = random.choice(["positive", "negative", "neutral"])
        reply_content = random.choice(REPLY_TEMPLATES[reply_type])
        sentiment, severity = SENTIMENT_MAP[reply_type]
        reply_at = datetime.combine(visit_date, datetime.min.time()).replace(tzinfo=timezone.utc) + timedelta(days=3, hours=2)

        reply_msg = Message(
            patient_id=patient.id,
            visit_id=visit.id,
            direction="inbound",
            content=reply_content,
            message_type="reply",
            sentiment=sentiment,
            severity=severity,
            is_read=random.random() > 0.3,  # 70% read
            sent_at=reply_at,
        )
        messages_to_add.append(reply_msg)

    if days_since_visit >= 12:
        # Reply to the follow-up reminder
        reply_type = random.choice(["positive", "neutral"])
        fu_reply_content = random.choice(["YES", "I'll be there!", "YES, confirmed.", "Can we reschedule?"])
        fu_reply_at = datetime.combine(visit_date, datetime.min.time()).replace(tzinfo=timezone.utc) + timedelta(days=12, hours=1)
        fu_reply = Message(
            patient_id=patient.id,
            visit_id=visit.id,
            direction="inbound",
            content=fu_reply_content,
            message_type="reply",
            sentiment="positive",
            is_read=True,
            sent_at=fu_reply_at,
        )
        messages_to_add.append(fu_reply)

    db.add_all(messages_to_add)
    await db.commit()

    # Cognee: remember the visit (rate-limited)
    if cognee_enabled:
        await cognee_service.remember(
            {
                "event": "visit_logged",
                "patient_name": name,
                "age": age,
                "gender": gender,
                "diagnosis": diagnosis_data["diagnosis"],
                "medications": diagnosis_data["medications"],
                "tests_ordered": diagnosis_data["tests_ordered"],
                "instructions": diagnosis_data["instructions"],
                "visit_date": str(visit_date),
            },
            patient_id=str(patient.id),
        )
        await asyncio.sleep(5)  # Stay within 15 RPM free-tier limit

    return patient


async def main():
    print("\n🌱 CareLoop Seed Script")
    print("=" * 50)

    await create_tables()
    print("✅ Tables ready\n")

    async with AsyncSessionLocal() as db:
        await seed_staff(db)
        await seed_availability(db)

        print(f"\n👥 Seeding {len(PATIENT_PROFILES)} patients...")
        print("   (Using asyncio.sleep(5) between Cognee calls — ~4 min total)")
        print("   To skip Cognee and seed faster, run: python seed.py --no-cognee\n")

        cognee_enabled = "--no-cognee" not in sys.argv

        for i, (name, gender, age) in enumerate(PATIENT_PROFILES):
            try:
                patient = await seed_patient(db, name, gender, age, cognee_enabled=cognee_enabled)
                print(f"   [{i+1:02d}/{len(PATIENT_PROFILES)}] ✅ {name} — {patient.diagnosis if hasattr(patient, 'diagnosis') else 'seeded'}")
            except Exception as e:
                print(f"   [{i+1:02d}/{len(PATIENT_PROFILES)}] ❌ {name} — ERROR: {e}")

    print("\n" + "=" * 50)
    print("✅ Seeding complete!")
    print("\n📋 Login credentials:")
    for u in STAFF_USERS:
        print(f"   {u['role'].upper():8} → {u['email']} / {u['password']}")
    print("\n🌐 Start backend: cd backend && uvicorn app.main:app --reload --port 8000")
    print("📖 API docs:      http://localhost:8000/docs")


if __name__ == "__main__":
    asyncio.run(main())
