from psycopg.rows import dict_row

from app.db import get_connection
from app.models import Appointment, Doctor
from app.repositories.appointment_repository import SELECT

ORDER = " ORDER BY a.appt_date, t.start_time, a.id"


class ReceptionRepository:
    def __init__(self, connect=get_connection):
        self.connect = connect

    def _query(self, sql, params=()):
        with self.connect() as conn:
            return conn.cursor(row_factory=dict_row).execute(sql, params).fetchall()

    def _appointments(self, where, params=()):
        return [Appointment(**row)
                for row in self._query(SELECT + where + ORDER, params)]

    def list_pending(self):
        return self._appointments(" WHERE a.status = 'pending'")

    def list_by_date(self, day):
        return self._appointments(
            " WHERE a.appt_date = %s AND a.status NOT IN ('cancelled','rejected')",
            (day,))

    def list_assigned_until(self, day):
        return self._appointments(
            " WHERE a.status = 'assigned' AND a.appt_date <= %s", (day,))

    def list_pending_until(self, day):
        return self._appointments(
            " WHERE a.status = 'pending' AND a.appt_date <= %s", (day,))

    def list_needing_follow_up(self):
        return self._appointments("""
            WHERE a.status IN ('examined','completed')
              AND COALESCE(TRIM(a.follow_up_note), '') <> ''
              AND NOT EXISTS (SELECT 1 FROM appointments f
                  WHERE f.follow_up_of = a.id
                    AND f.status NOT IN ('cancelled','rejected','no_show'))""")

    def has_follow_up(self, appointment_id):
        return bool(self._query("""
            SELECT 1 FROM appointments WHERE follow_up_of = %s
              AND status NOT IN ('cancelled','rejected','no_show')""",
            (appointment_id,)))

    def find_free_doctors(self, appointment):
        rows = self._query("""
            SELECT u.id, u.username, u.password, u.full_name, u.phone, u.role,
                   d.specialty_id, d.license_number
            FROM users u
            JOIN doctors d ON d.user_id = u.id
            JOIN doctor_slots ds ON ds.doctor_id = u.id
            WHERE d.specialty_id = %s AND ds.slot_date = %s AND ds.time_slot_id = %s
              AND NOT EXISTS (SELECT 1 FROM appointments a
                  WHERE a.doctor_id = u.id AND a.appt_date = ds.slot_date
                    AND a.time_slot_id = ds.time_slot_id
                    AND a.status NOT IN ('cancelled','rejected'))
            ORDER BY u.full_name""",
            (appointment.specialty_id, appointment.appt_date,
             appointment.time_slot_id))
        return [Doctor(**row) for row in rows]