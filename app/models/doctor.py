from dataclasses import dataclass
from app.models.user import User

@dataclass
class Doctor(User):
    specialty_id: int = None
    specialty_name: str = None
    license_number: str = None

    def can_treat(self, appointment):
        return self.specialty_id == appointment.specialty_id