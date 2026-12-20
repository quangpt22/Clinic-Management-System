from werkzeug.security import generate_password_hash
from app.models import Admin, Doctor, Medicine, Receptionist
 
STAFF_CLASSES = {"doctor": Doctor, "receptionist": Receptionist, "admin": Admin}
 
class AdminService:
    """Use cases UC04, UC20, UC23."""
 
    def __init__(self, users, medicines, appointments):
        self.users = users
        self.medicines = medicines
        self.appointments = appointments # only for list_specialties
 
    def list_users(self):
        return self.users.list_all()
 
    def list_specialties(self):
        return self.appointments.list_specialties()
 
    def create_account(self, form):
        username = form.get("username", "").strip().lower()
        password = form.get("password", "")
        full_name = form.get("full_name", "").strip()
        role = form.get("role", "")
        if role not in STAFF_CLASSES:
            raise ValueError("Role must be doctor, receptionist or admin")
        if not username or not username.replace("_", "").isalnum():
            raise ValueError("Username can only contain letters, digits and underscores")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters")
        if not full_name:
            raise ValueError("Full name is required")
        if self.users.find_by_username(username):
            raise ValueError("That username is already taken")
 
        user = STAFF_CLASSES[role](
            username=username,
            password=generate_password_hash(password),
            full_name=full_name,
            phone=form.get("phone", "").strip() or None,
            role=role,
        )
        if role == "doctor":
            try:
                user.specialty_id = int(form.get("specialty_id", ""))
            except ValueError:
                raise ValueError("Please choose a specialty for the doctor")
            user.license_number = form.get("license_number", "").strip()
            if not user.license_number:
                raise ValueError("License number is required for a doctor")
        return self.users.create_staff(user)
 
    def list_medicines(self):
        return self.medicines.list_all()
 
    def save_medicine(self, form):
        name = form.get("name", "").strip()
        unit = form.get("unit", "").strip()
        if not name or not unit:
            raise ValueError("Name and unit are required")
        try:
            price, stock = int(form.get("price", "")), int(form.get("stock", ""))
        except ValueError:
            raise ValueError("Price and stock must be whole numbers")
        if price < 0 or stock < 0:
            raise ValueError("Price and stock cannot be negative")
        medicine_id = form.get("medicine_id") or None
        medicine = Medicine(id=int(medicine_id) if medicine_id else None,
                            name=name, unit=unit, price=price, stock=stock)
        return self.medicines.save_medicine(medicine)
 
    def get_statistics(self):
        return self.medicines.get_statistics()
 