from psycopg.rows import dict_row
from app.db import get_connection
from app.models import Appointment, Prescription, PrescriptionItem
from app.repositories.appointment_repository import SELECT as APPOINTMENT_SELECT

class PrescriptionRepository:
    def __init__(self, connect=get_connection):
        self.connect = connect

    def find_by_appointment(self, appointment_id):
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            row = cur.execute(
                "SELECT * FROM prescriptions WHERE appointment_id = %s", (appointment_id,)
            ).fetchone()
            if row is None:
                return None
            item_rows = cur.execute("""
                SELECT pi.*, m.name AS medicine_name, m.stock
                FROM prescription_items pi
                JOIN medicines m ON m.id = pi.medicine_id
                WHERE pi.prescription_id = %s
                ORDER BY pi.id""", (row["id"],)).fetchall()
        prescription = Prescription(**row)
        prescription.items = [PrescriptionItem(**r) for r in item_rows]
        return prescription