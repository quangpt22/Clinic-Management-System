from datetime import date
from werkzeug.security import generate_password_hash
from app.models import Patient

REQUIRED = ("username", "full_name", "phone", "date_of_birth", "gender")
MAX_LENGTH = {"username": 50, "full_name": 100, "phone": 20, "address": 255}
MIN_PASSWORD = 6

def label(name):
    return name.replace("_", " ").capitalize()

class AuthService:
    """Use cases UC01, UC02."""

    def __init__(self, users):
        self.users = users

    def register_patient(self, form):
        values = {
            name: form.get(name, "").strip()
            for name in ("username", "full_name", "phone", "date_of_birth", "gender", "address")
        }
        password = form.get("password", "")

        for name in REQUIRED:
            if not values[name]:
                raise ValueError(f"{label(name)} is required")
        if len(password) < MIN_PASSWORD:
            raise ValueError(f"Password must be at least {MIN_PASSWORD} characters")
        for name, limit in MAX_LENGTH.items():
            if len(values[name]) > limit:
                raise ValueError(f"{label(name)} is too long (max {limit} characters)")
        if not values["username"].replace("_", "").isalnum():
            raise ValueError("Username can only contain letters, digits and underscores")
        if values["gender"] not in ("Male", "Female"):
            raise ValueError("Gender must be Male or Female")
        try:
            birth = date.fromisoformat(values["date_of_birth"])
        except ValueError:
            raise ValueError("Date of birth is not a valid date")

        username = values["username"].lower()
        if self.users.find_by_username(username):
            raise ValueError("That username is already taken")

        patient = Patient(
            username=username,
            password=generate_password_hash(password),
            full_name=values["full_name"],
            phone=values["phone"],
            role="patient",
            date_of_birth=birth,
            gender=values["gender"],
            address=values["address"] or None,
        )
        return self.users.create_patient(patient)

    def authenticate(self, username, password):
        """Return the user if the username and password are right, otherwise raise ValueError."""
        user = self.users.find_by_username(username.strip().lower())
        if user is None or not user.check_password(password):
            raise ValueError("Wrong username or password")
        return user