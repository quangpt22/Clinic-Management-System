from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from app import config

@dataclass
class Appointment:
    id: int = None
    patient_id: int = None
    specialty_id: int = None
    doctor_id: int = None
    appt_date: date = None
    time_slot_id: int = None
    symptoms: str = None
    status: str = "pending"
    reject_reason: str = None
    diagnosis: str = None
    follow_up_note: str = None
    follow_up_of: int = None

    # Only for display. The repository fills them with a JOIN.
    patient_name: str = None
    doctor_name: str = None
    specialty_name: str = None
    start_time: time = None
    advice: str = None
    items: list = field(default_factory=list)
    doctors: list = field(default_factory=list)

    def _require_status(self, allowed, message):
        if self.status not in allowed:
            raise ValueError(message)

    def _start(self):
        if self.start_time is None:
            raise RuntimeError("start_time is missing: JOIN time_slots when loading the appointment")
        return datetime.combine(self.appt_date, self.start_time)

    def can_cancel(self, now):
        if self.status not in ("pending", "assigned"):
            return False
        return self._start() - now >= timedelta(hours=config.CANCEL_HOURS)

    def cancel(self, now):
        if not self.can_cancel(now):
            raise ValueError(f"Cannot cancel: the appointment is already processed or is less than {config.CANCEL_HOURS} hours away")
        self.status = "cancelled"

    def reschedule(self, new_date, new_slot_id, new_start_time, now):
        if not self.can_cancel(now):
            raise ValueError(f"Cannot reschedule: the appointment is already processed or is less than {config.CANCEL_HOURS} hours away")
        self.appt_date = new_date
        self.time_slot_id = new_slot_id
        self.start_time = new_start_time
        self.doctor_id = None
        self.doctor_name = None
        self.status = "pending"

    def assign(self, doctor_id):
        self._require_status(("pending",), "Only pending appointments can be assigned")
        self.doctor_id = doctor_id
        self.status = "assigned"

    def reject(self, reason):
        self._require_status(("pending",), "Only pending appointments can be rejected")
        if not reason or not reason.strip():
            raise ValueError("Phải ghi lý do từ chối")
        self.reject_reason = reason.strip()
        self.status = "rejected"

    def check_in(self, today):
        self._require_status(("assigned",), "Only assigned appointments can be checked in")
        if self.appt_date != today:
            raise ValueError("Only appointments for today can be checked in")
        self.status = "checked_in"

    def record_examination(self, diagnosis, follow_up_note=None):
        self._require_status(("checked_in", "examined"), "Only checked-in appointments can be examined")
        if not diagnosis or not diagnosis.strip():
            raise ValueError("Diagnosis cannot be empty")
        self.diagnosis = diagnosis.strip()
        self.follow_up_note = (follow_up_note or "").strip() or None
        self.status = "examined"

    def complete(self):
        self._require_status(("examined",), "Only examined appointments can be completed")
        self.status = "completed"

    def mark_no_show(self):
        self._require_status(("assigned",), "Only assigned appointments can be marked as no-show")
        self.status = "no_show"

    def create_follow_up(self, new_date, slot_id, doctor_id):
        """Return a NEW appointment. The caller saves it with the repository."""
        self._require_status(("examined", "completed"), "Follow-ups can only be created after the appointment is examined")
        return Appointment(
            patient_id=self.patient_id,
            specialty_id=self.specialty_id,
            doctor_id=doctor_id,
            appt_date=new_date,
            time_slot_id=slot_id,
            symptoms="Follow-up",
            status="assigned",
            follow_up_of=self.id,
        )