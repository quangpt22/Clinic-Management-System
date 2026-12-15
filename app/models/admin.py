from app.models.user import User

class Admin(User):
    """Administrator. Same data as User, told apart by role."""