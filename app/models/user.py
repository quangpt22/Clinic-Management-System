from dataclasses import dataclass
from werkzeug.security import check_password_hash

@dataclass
class User:
    """Abstract parent of Patient, Doctor, Receptionist and Admin."""

    id: int = None
    username: str = None
    password: str = None # hash, never real password
    full_name: str = None
    phone: str = None
    role: str = None

    def __post_init__(self):
        if type(self) is User:
            raise TypeError("User is abstract: create a Patient, Doctor, Receptionist or Admin")

    def check_password(self, raw):
        return check_password_hash(self.password, raw)