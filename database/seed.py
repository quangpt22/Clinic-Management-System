import random
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from app.db import get_connection

PASSWORD = "123456" # demo accounts only

STAFF = [
    ("admin", "Admin", "admin"),
    ("reception", "Le Thi Hoa", "receptionist"),
]

DOCTORS = [
    ("dr1", "Nguyen Van An", "General practice"),
    ("dr2", "Tran Thi Binh", "General practice"),
    ("dr3", "Le Van Chau", "General practice"),
    ("dr4", "Pham Thi Dao", "Dentistry"),
    ("dr5", "Hoang Van Em", "Dentistry"),
    ("dr6", "Vu Thi Giang", "Dentistry"),
    ("dr7", "Do Van Hai", "Ophthalmology"),
    ("dr8", "Bui Thi Khanh", "Ophthalmology"),
    ("dr9", "Dang Van Long", "ENT"),
    ("dr10", "Ngo Thi Mai", "ENT"),
]

# (username, full name, date of birth, gender, number of past checkups)
PATIENTS = [
    ("patient1", "Bui Van Khoa", "2000-05-12", "Male", 2),
    ("patient2", "Dang Thi Lan", "1995-09-30", "Female", 1),
    ("patient3", "Nguyen Minh Duc", "1988-01-22", "Male", 3),
    ("patient4", "Tran Thu Ha", "2003-07-15", "Female", 0),
    ("patient5", "Le Quang Huy", "1979-11-03", "Male", 2),
    ("patient6", "Pham Ngoc Anh", "2015-03-28", "Female", 1),
    ("patient7", "Hoang Gia Bao", "2018-12-09", "Male", 0),
    ("patient8", "Vu Thanh Tam", "1965-06-18", "Female", 3),
    ("patient9", "Do Tuan Kiet", "1992-02-27", "Male", 1),
    ("patient10", "Ngo Bich Ngoc", "1999-10-05", "Female", 2),
]

DIAGNOSES = {
    "General practice": ["Common cold", "Seasonal flu", "Mild fever"],
    "Dentistry": ["Tooth decay", "Gingivitis"],
    "Ophthalmology": ["Dry eyes", "Eye strain"],
    "ENT": ["Sore throat", "Allergic rhinitis"],
}

MEDICINES = {
    "General practice": ("Ibuprofen 400mg", 10, "1 tablet twice a day after food"),
    "Dentistry": ("Metronidazole 400mg", 15, "1 tablet three times a day"),
    "Ophthalmology": ("Tobramycin 0.3% eye drops", 1, "1 drop four times a day"),
    "ENT": ("Isotonic saline nasal spray", 1, "1 spray in each nostril twice a day"),
}


def add_user(cur, username, full_name, role):
    cur.execute(
        "INSERT INTO users (username, password, full_name, role) "
        "VALUES (%s, %s, %s, %s) RETURNING id",
        (username, generate_password_hash(PASSWORD), full_name, role),
    )
    return cur.fetchone()[0]


def add_appointment(cur, patient_id, doctor, day, slot_id, status, diagnosis=None):
    doctor_id, specialty_id = (doctor[0], doctor[1]) if doctor else (None, None)
    cur.execute(
        "INSERT INTO appointments (patient_id, specialty_id, doctor_id, appt_date, "
        "time_slot_id, symptoms, status, diagnosis) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
        (patient_id, specialty_id, doctor_id, day, slot_id, "Sample booking", status, diagnosis),
    )
    return cur.fetchone()[0]


def add_past_checkup(cur, patient_id, doctor, day, slot_id):
    doctor_id, specialty_id, specialty, fee = doctor
    appointment_id = add_appointment(
        cur, patient_id, doctor, day, slot_id, "completed", random.choice(DIAGNOSES[specialty])
    )

    medicine_name, quantity, dosage = MEDICINES[specialty]
    cur.execute("SELECT id, price FROM medicines WHERE name = %s", (medicine_name,))
    medicine_id, price = cur.fetchone()

    cur.execute(
        "INSERT INTO prescriptions (appointment_id, issued_date, advice) "
        "VALUES (%s, %s, %s) RETURNING id",
        (appointment_id, day, "Rest and come back if it gets worse"),
    )
    prescription_id = cur.fetchone()[0]

    cur.execute(
        "INSERT INTO prescription_items (prescription_id, medicine_id, quantity, dosage, unit_price) "
        "VALUES (%s, %s, %s, %s, %s)",
        (prescription_id, medicine_id, quantity, dosage, price),
    )
    cur.execute(
        "INSERT INTO invoices (appointment_id, consultation_fee, total, payment_status, paid_at) "
        "VALUES (%s, %s, %s, 'paid', %s)",
        (appointment_id, fee, fee + price * quantity, day),
    )


def seed():
    random.seed(1) # same sample data on every run
    now = datetime.now()
    today = now.date()

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] > 0:
            print("Database already has users. Run schema.sql and data.sql first.")
            return

        for username, full_name, role in STAFF:
            add_user(cur, username, full_name, role)

        # Each doctor is stored as (id, specialty id, specialty name, fee)
        doctors = []
        for number, (username, full_name, specialty) in enumerate(DOCTORS, start=1):
            user_id = add_user(cur, username, full_name, "doctor")
            cur.execute("SELECT id, consultation_fee FROM specialties WHERE name = %s", (specialty,))
            specialty_id, fee = cur.fetchone()
            cur.execute(
                "INSERT INTO doctors (user_id, specialty_id, license_number) VALUES (%s, %s, %s)",
                (user_id, specialty_id, f"LIC{number:03d}"),
            )
            doctors.append((user_id, specialty_id, specialty, fee))

        patients = []
        for username, full_name, birth, gender, _ in PATIENTS:
            user_id = add_user(cur, username, full_name, "patient")
            cur.execute(
                "INSERT INTO patients (user_id, date_of_birth, gender, address) "
                "VALUES (%s, %s, %s, %s)",
                (user_id, birth, gender, "Hanoi"),
            )
            patients.append(user_id)

        cur.execute("SELECT id, start_time FROM time_slots WHERE active ORDER BY start_time")
        slots = cur.fetchall()

        # Doctors are free in every slot for the next 14 days
        for offset in range(14):
            cur.execute(
                "INSERT INTO doctor_slots (doctor_id, slot_date, time_slot_id) "
                "SELECT d.user_id, %s, t.id FROM doctors d CROSS JOIN time_slots t WHERE t.active",
                (today + timedelta(days=offset),),
            )

        # Past checkups, each on a different day
        total = sum(patient[4] for patient in PATIENTS)
        days_ago = iter(random.sample(range(7, 300), total))
        for patient_id, patient in zip(patients, PATIENTS):
            for _ in range(patient[4]):
                add_past_checkup(
                    cur,
                    patient_id,
                    random.choice(doctors),
                    today - timedelta(days=next(days_ago)),
                    random.choice(slots)[0],
                )

        # patient1 has an assigned appointment today, in the next slot (or the last one)
        slot_id = next((s[0] for s in slots if s[1] > now.time()), slots[-1][0])
        add_appointment(cur, patients[0], doctors[0], today, slot_id, "assigned")

        # Two pending bookings for the receptionist to assign
        for patient_id in patients[1:3]:
            cur.execute(
                "INSERT INTO appointments (patient_id, specialty_id, appt_date, time_slot_id, symptoms) "
                "VALUES (%s, %s, %s, %s, %s)",
                (patient_id, doctors[0][1], today + timedelta(days=1), slots[0][0], "Sample booking"),
            )

    print("Seed data added.")


if __name__ == "__main__":
    seed()