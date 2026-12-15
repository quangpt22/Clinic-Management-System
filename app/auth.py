from functools import wraps
from flask import abort, redirect, session

# Where each role lands after logging in
HOME_URLS = {
    "patient": "/patient/appointments",
    "receptionist": "/reception/queue",
    "doctor": "/doctor/patients",
    "admin": "/admin/users",
}

def login_required(*roles):
    """Put on top of a route. No roles: any logged-in user. With roles: only those roles."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect("/login")
            if roles and session.get("role") not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorator