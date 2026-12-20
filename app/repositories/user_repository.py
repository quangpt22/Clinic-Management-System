from dataclasses import fields
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row
from app.db import get_connection
from app.models import USER_CLASSES

# One query for every kind of user. The extra columns of patients and doctors
# are LEFT JOINs, so they are simply empty for the other roles.

SELECT = """
    SELECT u.*, p.date_of_birth, p.gender, p.address,
           d.specialty_id, d.license_number, s.name AS specialty_name
    FROM users u
    LEFT JOIN patients p ON p.user_id = u.id
    LEFT JOIN doctors d ON d.user_id = u.id
    LEFT JOIN specialties s ON s.id = d.specialty_id
"""

class UserRepository:
    """SQL for the users, patients and doctors tables."""

    def __init__(self, connect=get_connection):
        self.connect = connect

    def find_by_username(self, username):
        """Return a Patient, Doctor, Receptionist or Admin, or None if the username does not exist."""
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            row = cur.execute(SELECT + " WHERE u.username = %s", (username,)).fetchone()
        return self._build(row) if row else None

    def _build(self, row):
        # Pick the class from the role, and give it only the columns it has
        user_class = USER_CLASSES[row["role"]]
        wanted = {f.name for f in fields(user_class)}
        return user_class(**{key: value for key, value in row.items() if key in wanted})

    def create_patient(self, patient):
        """Insert the user and patient rows together, put the new id on the object and return it."""
        try:
            with self.connect() as conn:
                patient.id = conn.execute(
                    "INSERT INTO users (username, password, full_name, phone, role) "
                    "VALUES (%s, %s, %s, %s, 'patient') RETURNING id",
                    (patient.username, patient.password, patient.full_name, patient.phone),
                ).fetchone()[0]
                conn.execute(
                    "INSERT INTO patients (user_id, date_of_birth, gender, address) "
                    "VALUES (%s, %s, %s, %s)",
                    (patient.id, patient.date_of_birth, patient.gender, patient.address),
                )
        except UniqueViolation:
            raise ValueError("That username is already taken")
        return patient
    def create_patient(self, patient):
        """Insert the user and patient rows together, put the new id on the object and return it."""
        try:
            with self.connect() as conn:
                patient.id = conn.execute(
                    "INSERT INTO users (username, password, full_name, phone, role) "
                    "VALUES (%s, %s, %s, %s, 'patient') RETURNING id",
                    (patient.username, patient.password, patient.full_name, patient.phone),
                ).fetchone()[0]
                conn.execute(
                    "INSERT INTO patients (user_id, date_of_birth, gender, address) "
                    "VALUES (%s, %s, %s, %s)",
                    (patient.id, patient.date_of_birth, patient.gender, patient.address),
                )
        except UniqueViolation:
            raise ValueError("That username is already taken")
        return patient

    # ---- Added by Person 3 (told Person 1 first) ----

    def list_all(self):
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            rows = cur.execute(SELECT + " ORDER BY u.role, u.username").fetchall()
        return [self._build(row) for row in rows]

    def create_staff(self, user):
        """Insert a doctor, receptionist or admin. A doctor also gets a row in doctors."""
        try:
            with self.connect() as conn:
                user.id = conn.execute(
                    "INSERT INTO users (username, password, full_name, phone, role) "
                    "VALUES (%s, %s, %s, %s, %s) RETURNING id",
                    (user.username, user.password, user.full_name, user.phone, user.role),
                ).fetchone()[0]
                if user.role == "doctor":
                    conn.execute(
                        "INSERT INTO doctors (user_id, specialty_id, license_number) VALUES (%s, %s, %s)",
                        (user.id, user.specialty_id, user.license_number),
                    )
        except UniqueViolation:
            raise ValueError("Username or license number is already taken")
        return user
