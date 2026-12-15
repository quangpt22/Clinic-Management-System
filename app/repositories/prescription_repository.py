from app.db import get_connection

class PrescriptionRepository:
    """SQL for examinations, prescriptions and prescription items."""

    def __init__(self, connect=get_connection):
        self.connect = connect

    def find_by_appointment(self, appointment_id):
        return None # temporary, Person 3 replaces this
