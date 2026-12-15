from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row
from app.db import get_connection
from app.models import Appointment, Specialty

# Every appointment query starts from this, so objects always arrive with
# the display fields filled in. The doctor is a LEFT JOIN because a pending
# appointment has no doctor yet.

SELECT = """
    SELECT a.*, s.name AS specialty_name, t.start_time,
           pu.full_name AS patient_name, du.full_name AS doctor_name
    FROM appointments a
    JOIN specialties s ON s.id = a.specialty_id
    JOIN time_slots t ON t.id = a.time_slot_id
    JOIN users pu ON pu.id = a.patient_id
    LEFT JOIN users du ON du.id = a.doctor_id
"""

SLOT_TAKEN = "The time is already booked, please choose another"

class AppointmentRepository:
    """SQL for the appointments table and slot availability."""

    def __init__(self, connect=get_connection):
        self.connect = connect

    def find_by_id(self, appointment_id):
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            row = cur.execute(SELECT + " WHERE a.id = %s", (appointment_id,)).fetchone()
        return Appointment(**row) if row else None

    def save(self, appointment):
        """Write the changes of an existing appointment back to the database."""
        sql = """
            UPDATE appointments
            SET doctor_id = %s, appt_date = %s, time_slot_id = %s, status = %s,
                reject_reason = %s, diagnosis = %s, follow_up_note = %s
            WHERE id = %s
        """
        a = appointment
        values = (
            a.doctor_id, a.appt_date, a.time_slot_id, a.status,
            a.reject_reason, a.diagnosis, a.follow_up_note, a.id,
        )
        try:
            with self.connect() as conn:
                updated = conn.execute(sql, values).rowcount
        except UniqueViolation:
            raise ValueError(SLOT_TAKEN)
        if updated == 0:
            raise ValueError("Appointment not found")

    def create(self, appointment):
        """Insert a new appointment, put its new id on the object and return it."""
        sql = """
            INSERT INTO appointments (patient_id, specialty_id, doctor_id, appt_date,
                time_slot_id, symptoms, status, follow_up_note, follow_up_of)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """
        a = appointment
        values = (
            a.patient_id, a.specialty_id, a.doctor_id, a.appt_date,
            a.time_slot_id, a.symptoms, a.status, a.follow_up_note, a.follow_up_of,
        )
        try:
            with self.connect() as conn:
                a.id = conn.execute(sql, values).fetchone()[0]
        except UniqueViolation:
            raise ValueError(SLOT_TAKEN)
        return a

    def list_by_patient(self, patient_id):
        """All appointments of one patient, newest first."""
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            rows = cur.execute(
                SELECT + " WHERE a.patient_id = %s ORDER BY a.appt_date DESC, t.start_time DESC",
                (patient_id,),
            ).fetchall()
        return [Appointment(**row) for row in rows]

    def list_specialties(self):
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            rows = cur.execute("SELECT * FROM specialties ORDER BY name").fetchall()
        return [Specialty(**row) for row in rows]

    def find_slot_availability(self, specialty_id, appt_date):
        """For one specialty and day: every slot where some doctor works, with how many places are still free.

        Places = doctors of the specialty working in that slot.
        Taken = live appointments of that specialty in that slot (pending ones count too,
        even though they have no doctor yet).
        """
        sql = """
            SELECT t.id, t.start_time,
                   COUNT(DISTINCT ds.doctor_id) - (
                       SELECT COUNT(*) FROM appointments a
                       WHERE a.specialty_id = %(specialty)s AND a.appt_date = %(day)s
                         AND a.time_slot_id = t.id AND a.status NOT IN ('rejected', 'cancelled')
                   ) AS free
            FROM time_slots t
            JOIN doctor_slots ds ON ds.time_slot_id = t.id AND ds.slot_date = %(day)s
            JOIN doctors d ON d.user_id = ds.doctor_id AND d.specialty_id = %(specialty)s
            WHERE t.active
            GROUP BY t.id, t.start_time
            ORDER BY t.start_time
        """
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            return cur.execute(sql, {"specialty": specialty_id, "day": appt_date}).fetchall()

    def patient_has_booking(self, patient_id, appt_date, time_slot_id, ignore_id=None):
        """True if the patient already has a live appointment in that slot."""
        sql = """
            SELECT 1 FROM appointments
            WHERE patient_id = %s AND appt_date = %s AND time_slot_id = %s
              AND status NOT IN ('rejected', 'cancelled') AND id IS DISTINCT FROM %s
        """
        with self.connect() as conn:
            return conn.execute(sql, (patient_id, appt_date, time_slot_id, ignore_id)).fetchone() is not None