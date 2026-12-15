from dataclasses import dataclass
from datetime import date
from app.models.user import User

@dataclass
class Patient(User):
    date_of_birth: date = None
    gender: str = None
    address: str = None