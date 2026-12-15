import os
from dotenv import load_dotenv
from flask import Flask

load_dotenv()

def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get("SECRET_KEY", "dev-only-secret")

    # Imported here, not at the top of the file, to avoid circular imports
    from app.routes import admin, auth, doctor, patient, reception, system

    for module in (auth, patient, reception, system, doctor, admin):
        app.register_blueprint(module.bp)

    return app