from psycopg.rows import dict_row
from app.db import get_connection
from app.models import DoctorSlot, TimeSlot
 
class ScheduleRepository:
    """SQL for the doctor_slots table."""
 
    def __init__(self, connect=get_connection):
        self.connect = connect
 
    def list_time_slots(self):
        """The 11 working hours of the clinic."""
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            rows = cur.execute("SELECT * FROM time_slots WHERE active ORDER BY start_time").fetchall()
        return [TimeSlot(**r) for r in rows]
 
    def list_by_doctor(self, doctor_id, from_date):
        """Free hours a doctor declared, from a date onwards."""
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            rows = cur.execute(
                """
                SELECT ds.*, t.start_time
                FROM doctor_slots ds JOIN time_slots t ON t.id = ds.time_slot_id
                WHERE ds.doctor_id = %s AND ds.slot_date >= %s
                ORDER BY ds.slot_date, t.start_time
                """,
                (doctor_id, from_date),
            ).fetchall()
        return [DoctorSlot(**r) for r in rows]
 
    def find_slot(self, slot_id):
        with self.connect() as conn:
            cur = conn.cursor(row_factory=dict_row)
            row = cur.execute(
                "SELECT ds.*, t.start_time FROM doctor_slots ds "
                "JOIN time_slots t ON t.id = ds.time_slot_id WHERE ds.id = %s",
                (slot_id,),
            ).fetchone()
        return DoctorSlot(**row) if row else None
 
    def add_slot(self, doctor_id, slot_date, time_slot_id):
        """Insert one free hour. Returns False if it was already declared (skipped)."""
        with self.connect() as conn:
            inserted = conn.execute(
                "INSERT INTO doctor_slots (doctor_id, slot_date, time_slot_id) VALUES (%s, %s, %s) "
                "ON CONFLICT (doctor_id, slot_date, time_slot_id) DO NOTHING",
                (doctor_id, slot_date, time_slot_id),
            ).rowcount
        return inserted == 1
 
    def has_patient(self, slot_id):
        """True if the doctor already has a live appointment in this free hour."""
        sql = """
            SELECT 1 FROM doctor_slots ds
            JOIN appointments a ON a.doctor_id = ds.doctor_id
                 AND a.appt_date = ds.slot_date AND a.time_slot_id = ds.time_slot_id
            WHERE ds.id = %s AND a.status NOT IN ('rejected', 'cancelled')
        """
        with self.connect() as conn:
            return conn.execute(sql, (slot_id,)).fetchone() is not None
 
    def has_enough_doctors_without(self, slot_id):
        """If this free hour is removed, are there still enough doctors of the same
        specialty for all live appointments (pending included) in that hour?"""
        sql = """
            SELECT
              (SELECT COUNT(*) FROM doctor_slots o
               JOIN doctors od ON od.user_id = o.doctor_id
               WHERE o.slot_date = ds.slot_date AND o.time_slot_id = ds.time_slot_id
                 AND od.specialty_id = d.specialty_id AND o.id <> ds.id) AS doctors_left,
              (SELECT COUNT(*) FROM appointments a
               WHERE a.appt_date = ds.slot_date AND a.time_slot_id = ds.time_slot_id
                 AND a.specialty_id = d.specialty_id
                 AND a.status NOT IN ('rejected', 'cancelled')) AS bookings
            FROM doctor_slots ds JOIN doctors d ON d.user_id = ds.doctor_id
            WHERE ds.id = %s
        """
        with self.connect() as conn:
            doctors_left, bookings = conn.execute(sql, (slot_id,)).fetchone()
        return doctors_left >= bookings
 
    def delete_slot(self, slot_id):
        with self.connect() as conn:
            conn.execute("DELETE FROM doctor_slots WHERE id = %s", (slot_id,))
 