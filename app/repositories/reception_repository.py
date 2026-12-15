from app.db import get_connection

class ReceptionRepository:
    """SQL for the receptionist's queue, free doctors and end-of-day lists."""

    def __init__(self, connect=get_connection):
        self.connect = connect
