from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request

from app import clock
from app.auth import login_required
from app.routes.reception import reception_service

bp = Blueprint("system", __name__)
PAGE = "/system/end-of-day"


@bp.get(PAGE)
@login_required("admin")
def end_of_day():
    return render_template("system/end_of_day.html", current_time=clock.now())


@bp.post("/system/demo-time")
@login_required("admin")
def demo_time():
    try:
        value = request.form.get("demo_time")
        clock.set_demo_time(datetime.fromisoformat(value) if value else None)
        flash("Demo time updated")
    except ValueError as error:
        flash(str(error))
    return redirect(PAGE)


@bp.post("/system/no-shows")
@login_required("admin")
def no_shows():
    try:
        count = reception_service.mark_no_shows(
            date.fromisoformat(request.form["date"]))
        flash(f"Processed {count} appointment(s)")
    except ValueError as error:
        flash(str(error))
    return redirect(PAGE)