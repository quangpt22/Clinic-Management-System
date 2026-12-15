from app.models.admin import Admin
from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.doctor_slot import DoctorSlot
from app.models.invoice import Invoice
from app.models.medicine import Medicine
from app.models.patient import Patient
from app.models.prescription import Prescription
from app.models.prescription_item import PrescriptionItem
from app.models.receptionist import Receptionist
from app.models.specialty import Specialty
from app.models.time_slot import TimeSlot
from app.models.user import User

# role in the users table -> class to create
USER_CLASSES = {
    "patient": Patient,
    "doctor": Doctor,
    "receptionist": Receptionist,
    "admin": Admin,
}