from db import get_db


class ServiceModel:

    @staticmethod
    def get_all(active_only=True):
        db = get_db()
        query = "SELECT * FROM services"
        if active_only:
            query += " WHERE active=1"
        query += " ORDER BY duration"
        rows = db.execute(query).fetchall()
        return {r['key']: dict(r) for r in rows}

    @staticmethod
    def find_by_key(key):
        db = get_db()
        row = db.execute(
            "SELECT * FROM services WHERE key=? AND active=1", (key,)
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def find_by_id(service_id):
        db = get_db()
        row = db.execute("SELECT * FROM services WHERE id=?", (service_id,)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def create(key, name, duration, price):
        db = get_db()
        db.execute(
            "INSERT INTO services (key, name, duration, price) VALUES (?, ?, ?, ?)",
            (key, name, duration, price)
        )
        db.commit()

    @staticmethod
    def update(service_id, name, duration, price, active):
        db = get_db()
        db.execute(
            "UPDATE services SET name=?, duration=?, price=?, active=? WHERE id=?",
            (name, duration, price, active, service_id)
        )
        db.commit()

    @staticmethod
    def delete(service_id):
        db = get_db()
        count = db.execute(
            "SELECT COUNT(*) as c FROM bookings WHERE service_id=?", (service_id,)
        ).fetchone()['c']

        if count > 0:
            db.execute("UPDATE services SET active=0 WHERE id=?", (service_id,))
            db.commit()
            return 'deactivated'
        else:
            db.execute("DELETE FROM services WHERE id=?", (service_id,))
            db.commit()
            return 'deleted'
