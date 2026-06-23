from db import get_db
from werkzeug.security import generate_password_hash


class UserModel:

    @staticmethod
    def find_by_username(username):
        db = get_db()
        return db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()

    @staticmethod
    def find_by_id(user_id):
        db = get_db()
        return db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()

    @staticmethod
    def create(username, email, phone, password_hash, role='client'):
        db = get_db()
        db.execute(
            "INSERT INTO users (username, email, phone, password_hash, role) "
            "VALUES (?, ?, ?, ?, ?)",
            (username, email, phone, password_hash, role)
        )
        db.commit()

    @staticmethod
    def update_profile(user_id, email, phone, password_hash=None):
        db = get_db()
        if password_hash:
            db.execute(
                "UPDATE users SET email=?, phone=?, password_hash=? WHERE id=?",
                (email, phone, password_hash, user_id)
            )
        else:
            db.execute(
                "UPDATE users SET email=?, phone=? WHERE id=?",
                (email, phone, user_id)
            )
        db.commit()

    @staticmethod
    def update_credentials(user_id, username, password_hash):
        db = get_db()
        db.execute(
            "UPDATE users SET username=?, password_hash=?, must_change_credentials=0 WHERE id=?",
            (username, password_hash, user_id)
        )
        db.commit()
