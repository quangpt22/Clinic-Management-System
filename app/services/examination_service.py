from app.models import PrescriptionItem
 
class ExaminationService:
    """Use cases UC14, UC15."""
 
    def __init__(self, appointments, prescriptions, medicines, clock):
        self.appointments = appointments
        self.prescriptions = prescriptions
        self.medicines = medicines
        self.clock = clock
 
    def list_today(self, doctor_id):
        return self.prescriptions.list_for_doctor(doctor_id, self.clock.now().date())
 
    def get_exam(self, appointment_id, doctor_id):
        """Return (appointment, history, medicines) for the exam page."""
        appointment = self._own(appointment_id, doctor_id)
        prescription = self.prescriptions.find_by_appointment(appointment.id)
        if prescription: # editing: show what was saved before
            appointment.advice = prescription.advice
            appointment.items = prescription.items
        history = self.prescriptions.list_history(appointment.patient_id, appointment.id)
        return appointment, history, self.medicines.list_all()
 
    def save_exam(self, appointment_id, doctor_id, form):
        appointment = self._own(appointment_id, doctor_id)
 
        old = self.prescriptions.find_by_appointment(appointment.id)
        if old and any(item.is_processed() for item in old.items):
            raise ValueError("Medicine has already been dispensed, the prescription cannot be changed")
 
        items = self._read_items(form)
        appointment.record_examination(form.get("diagnosis", ""), form.get("follow_up_note", ""))
        advice = form.get("advice", "").strip() or None
        self.prescriptions.save_examination(appointment, advice, items, self.clock.now().date())
 
    def _own(self, appointment_id, doctor_id):
        appointment = self.appointments.find_by_id(appointment_id)
        if appointment is None or appointment.doctor_id != doctor_id:
            raise ValueError("Appointment not found")
        return appointment
 
    def _read_items(self, form):
        """Three lists of the same length: position i of each list is one medicine line."""
        medicine_ids = form.getlist("medicine_id")
        quantities = form.getlist("quantity")
        dosages = form.getlist("dosage")
        known = {m.id for m in self.medicines.list_all()}
 
        items, seen = [], set()
        for medicine_id, quantity, dosage in zip(medicine_ids, quantities, dosages):
            if not medicine_id: # empty line, skip
                continue
            try:
                medicine_id, quantity = int(medicine_id), int(quantity)
            except ValueError:
                raise ValueError("Quantity must be a whole number")
            if medicine_id not in known:
                raise ValueError("Unknown medicine")
            if quantity <= 0:
                raise ValueError("Quantity must be greater than 0")
            if medicine_id in seen:
                raise ValueError("The same medicine is prescribed twice")
            if not dosage.strip():
                raise ValueError("Please write the dosage")
            seen.add(medicine_id)
            items.append(PrescriptionItem(medicine_id=medicine_id, quantity=quantity, dosage=dosage.strip()))
        return items
 