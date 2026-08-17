from flask_login import UserMixin
from db import get_db


class User(UserMixin):
    def __init__(self, id, username, full_name, email, role, is_active, patient_id=None, avatar=None):
        self.id = id
        self.username = username
        self.full_name = full_name
        self.email = email
        self.role = role
        self._is_active = bool(is_active)
        self.patient_id = patient_id
        self.avatar = avatar

    @property
    def is_active(self):
        return self._is_active

    @staticmethod
    def get(user_id):
        db = get_db()
        row = db.execute(
            "SELECT id, username, full_name, email, role, is_active, patient_id, avatar FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()
        if row is None:
            return None
        return User(row["id"], row["username"], row["full_name"], row["email"],
                    row["role"], row["is_active"], row["patient_id"], row["avatar"])

    @staticmethod
    def get_by_email(email):
        db = get_db()
        row = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return row

    def has_role(self, *roles):
        return self.role in roles
