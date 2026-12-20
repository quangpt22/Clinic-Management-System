from psycopg.rows import dict_row
from app.db import get_connection
from app.models import Appointment, Prescription, PrescriptionItem
from app.repositories.appointment_repository import SELECT as APPOINTMENT_SELECT
 
class PrescriptionRepository:
    """SQL for examinations, prescriptions and prescription items."""
 
    def __init__(self, connect=get_connection):
        self.connect = connect
 
    def find_by_appointment(self, appointment_id):
        """The prescription of one appointment with its items, or None if the doctor has not saved one."""
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            row = cur.execute(
                "SELECT * FROM prescriptions WHERE appointment_id = %s", (appointment_id,)
            ).fetchone()
            if row is None:
                return None
            item_rows = cur.execute(
                """
                SELECT pi.*, m.name AS medicine_name, m.stock
                FROM prescription_items pi
                JOIN medicines m ON m.id = pi.medicine_id
                WHERE pi.prescription_id = %s
                ORDER BY pi.id
                """,
                (row["id"],),
            ).fetchall()
        prescription = Prescription(**row)
        prescription.items = [PrescriptionItem(**r) for r in item_rows]
        return prescription
 
    def save_examination(self, appointment, advice, items, issued_date):
        """Write diagnosis, follow-up note, status and the prescription in ONE connection.
        If any step fails, nothing is saved. Stock is NOT reduced here."""
        a = appointment
        with self.connect() as conn:
            conn.execute(
                "UPDATE appointments SET diagnosis = %s, follow_up_note = %s, status = %s WHERE id = %s",
                (a.diagnosis, a.follow_up_note, a.status, a.id),
            )
            # One prescription per appointment: insert the first time, update when the doctor edits
            prescription_id = conn.execute(
                """
                INSERT INTO prescriptions (appointment_id, issued_date, advice)
                VALUES (%s, %s, %s)
                ON CONFLICT (appointment_id)
                DO UPDATE SET advice = EXCLUDED.advice, issued_date = EXCLUDED.issued_date
                RETURNING id
                """,
                (a.id, issued_date, advice),
            ).fetchone()[0]
            # Simplest way to edit: remove the old lines, write the new ones
            conn.execute("DELETE FROM prescription_items WHERE prescription_id = %s", (prescription_id,))
            for item in items:
                conn.execute(
                    "INSERT INTO prescription_items (prescription_id, medicine_id, quantity, dosage) "
                    "VALUES (%s, %s, %s, %s)",
                    (prescription_id, item.medicine_id, item.quantity, item.dosage),
                )
 
    def list_for_doctor(self, doctor_id, day):
        """Appointments of one doctor on one day, by time."""
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            rows = cur.execute(
                APPOINTMENT_SELECT
                + " WHERE a.doctor_id = %s AND a.appt_date = %s"
                + " AND a.status IN ('assigned', 'checked_in', 'examined', 'completed')"
                + " ORDER BY t.start_time",
                (doctor_id, day),
            ).fetchall()
        return [Appointment(**r) for r in rows]
 
    def list_history(self, patient_id, exclude_id=None):
        """Earlier examinations of a patient (any doctor), newest first."""
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            rows = cur.execute(
                APPOINTMENT_SELECT
                + " WHERE a.patient_id = %s AND a.status IN ('examined', 'completed')"
                + " AND a.id IS DISTINCT FROM %s"
                + " ORDER BY a.appt_date DESC, t.start_time DESC",
                (patient_id, exclude_id),
            ).fetchall()
        return [Appointment(**r) for r in rows]
 