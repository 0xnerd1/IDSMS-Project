from flask import request
from flask_login import current_user
from db import get_db


def log_action(action: str, entity_type: str = None, entity_id: int = None, details: str = None):
    try:
        db = get_db()
        user_id = current_user.id if current_user and current_user.is_authenticated else None
        ip = request.remote_addr
        db.execute(
            """INSERT INTO audit_logs (user_id, action, entity_type, entity_id, details, ip_address)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, action, entity_type, entity_id, details, ip),
        )
        db.commit()
    except Exception:
        pass
