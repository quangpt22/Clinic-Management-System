from app.db import get_connection

class ScheduleRepository:
    """SQL for the doctor_slots table."""

    def __init__(self, connect=get_connection):
        self.connect = connect
