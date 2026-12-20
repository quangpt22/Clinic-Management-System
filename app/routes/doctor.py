from flask import Blueprint, flash, redirect, render_template, request, session
from app import clock
from app.auth import login_required
from app.repositories.appointment_repository import AppointmentRepository
from app.repositories.medicine_repository import MedicineRepository
from app.repositories.prescription_repository import PrescriptionRepository
from app.repositories.schedule_repository import ScheduleRepository
from app.services.examination_service import ExaminationService
from app.services.schedule_service import ScheduleService
 
bp = Blueprint("doctor", __name__, url_prefix="/doctor")
schedule_service = ScheduleService(ScheduleRepository(), clock)
examination_service = ExaminationService(
    AppointmentRepository(), PrescriptionRepository(), MedicineRepository(), clock
)
 
@bp.route("/schedule", methods=["GET", "POST"])
@login_required("doctor")
def schedule():
    if request.method == "POST":
        try:
            added = schedule_service.declare(
                session["user_id"],
                request.form.get("date"),
                request.form.getlist("time_slot_id"),
                request.form.get("period"),
            )
            flash(f"Added {added} free hour(s)")
        except ValueError as error:
            flash(str(error))
        return redirect("/doctor/schedule")
    time_slots, my_slots = schedule_service.get_schedule(session["user_id"])
    return render_template("doctor/schedule.html", time_slots=time_slots, my_slots=my_slots,
                           today=clock.now().date().isoformat())
 
@bp.post("/slots/delete")
@login_required("doctor")
def delete_slot():
    try:
        schedule_service.remove(session["user_id"], int(request.form.get("slot_id", 0)))
        flash("Free hour removed")
    except ValueError as error:
        flash(str(error))
    return redirect("/doctor/schedule")
 
@bp.get("/patients")
@login_required("doctor")
def patients():
    return render_template(
        "doctor/patients.html", appointments=examination_service.list_today(session["user_id"])
    )
 
@bp.route("/exam/<int:appointment_id>", methods=["GET", "POST"])
@login_required("doctor")
def exam(appointment_id):
    if request.method == "POST":
        try:
            examination_service.save_exam(appointment_id, session["user_id"], request.form)
            flash("Examination saved")
            return redirect("/doctor/patients")
        except ValueError as error:
            flash(str(error))
            return redirect(f"/doctor/exam/{appointment_id}")
    try:
        appointment, history, medicines = examination_service.get_exam(appointment_id, session["user_id"])
    except ValueError as error:
        flash(str(error))
        return redirect("/doctor/patients")
    return render_template("doctor/exam.html", appointment=appointment, history=history, medicines=medicines)
 