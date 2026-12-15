from datetime import date, timedelta
from flask import Blueprint, flash, redirect, render_template, request, session
from app import clock, config
from app.auth import login_required
from app.repositories.appointment_repository import AppointmentRepository
from app.repositories.prescription_repository import PrescriptionRepository
from app.services.appointment_service import AppointmentService

bp = Blueprint("patient", __name__, url_prefix="/patient")
appointment_service = AppointmentService(AppointmentRepository(), PrescriptionRepository(), clock)

def date_limits():
    """First and last day a patient can pick, as text for <input type="date" min=... max=...>."""
    today = clock.now().date()
    return today.isoformat(), (today + timedelta(days=config.BOOKING_DAYS)).isoformat()

def load_slots(specialty_id, appt_date):
    """Slots for the chosen specialty and date, or an empty list if nothing is chosen yet."""
    if not specialty_id or not appt_date:
        return []
    try:
        return appointment_service.get_available_slots(int(specialty_id), date.fromisoformat(appt_date))
    except ValueError as error:
        flash(str(error))
        return []

@bp.get("/appointments")
@login_required("patient")
def appointments():
    return render_template(
        "patient/appointments.html",
        appointments=appointment_service.list_for_patient(session["user_id"]),
    )

@bp.get("/book")
@login_required("patient")
def book_page():
    specialty_id = request.args.get("specialty_id", "")
    appt_date = request.args.get("appt_date", "")
    min_date, max_date = date_limits()
    return render_template(
        "patient/book.html",
        specialties=appointment_service.list_specialties(),
        slots=load_slots(specialty_id, appt_date),
        selected_specialty_id=specialty_id,
        selected_date=appt_date,
        min_date=min_date,
        max_date=max_date,
    )

@bp.post("/book")
@login_required("patient")
def book():
    try:
        appointment_service.book(session["user_id"], request.form)
    except ValueError as error:
        flash(str(error))
        return redirect(
            f"/patient/book?specialty_id={request.form.get('specialty_id', '')}"
            f"&appt_date={request.form.get('appt_date', '')}"
        )
    flash("Appointment booked, please wait for the clinic to assign a doctor")
    return redirect("/patient/appointments")

@bp.post("/appointments/<int:appointment_id>/cancel")
@login_required("patient")
def cancel(appointment_id):
    try:
        appointment_service.cancel(session["user_id"], appointment_id)
        flash("Appointment cancelled")
    except ValueError as error:
        flash(str(error))
    return redirect("/patient/appointments")

@bp.get("/appointments/<int:appointment_id>/reschedule")
@login_required("patient")
def reschedule_page(appointment_id):
    appt_date = request.args.get("appt_date", "")
    try:
        appointment = appointment_service.get_appointment(session["user_id"], appointment_id)
    except ValueError as error:
        flash(str(error))
        return redirect("/patient/appointments")
    min_date, max_date = date_limits()
    return render_template(
        "patient/reschedule.html",
        appointment=appointment,
        slots=load_slots(appointment.specialty_id, appt_date),
        selected_date=appt_date,
        min_date=min_date,
        max_date=max_date,
    )

@bp.post("/appointments/<int:appointment_id>/reschedule")
@login_required("patient")
def reschedule(appointment_id):
    try:
        appointment_service.reschedule(session["user_id"], appointment_id, request.form)
    except ValueError as error:
        flash(str(error))
        return redirect(
            f"/patient/appointments/{appointment_id}/reschedule?appt_date={request.form.get('appt_date', '')}"
        )
    flash("Appointment rescheduled, please wait for the clinic to assign a doctor")
    return redirect("/patient/appointments")

@bp.get("/appointments/<int:appointment_id>/results")
@login_required("patient")
def results(appointment_id):
    try:
        appointment = appointment_service.get_results(session["user_id"], appointment_id)
    except ValueError as error:
        flash(str(error))
        return redirect("/patient/appointments")
    return render_template("patient/results.html", appointment=appointment)