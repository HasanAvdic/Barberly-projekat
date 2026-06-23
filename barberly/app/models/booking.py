from datetime import date, timedelta
from db import get_db


class BookingModel:

    @staticmethod
    def _yesterday():
        return (date.today() - timedelta(days=1)).isoformat()

    @staticmethod
    def create(client_id, service_id, booking_date, start_time, end_time, note=''):
        db = get_db()
        db.execute(
            """INSERT INTO bookings
               (client_id, service_id, booking_date, start_time, end_time, note, status)
               VALUES (?, ?, ?, ?, ?, ?, 'pending')""",
            (client_id, service_id, booking_date, start_time, end_time, note)
        )
        db.commit()
        return db.execute("SELECT last_insert_rowid()").fetchone()[0]

    @staticmethod
    def find_by_id(booking_id):
        db = get_db()
        return db.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()

    @staticmethod
    def has_active_booking(client_id):
        #Provjerava da li klijent ima aktivan termin od danas nadalje.
        db = get_db()
        row = db.execute(
            """SELECT COUNT(*) as c FROM bookings
               WHERE client_id=? AND status IN ('pending','approved')
               AND booking_date >= ?""",
            (client_id, date.today().isoformat())
        ).fetchone()
        return row['c'] > 0

    @staticmethod
    def get_client_bookings(client_id):

        db = get_db()
        return db.execute(
            """SELECT b.*, s.name as service_name, s.key as service_key,
                      s.duration, s.price
               FROM bookings b
               JOIN services s ON b.service_id = s.id
               WHERE b.client_id=? AND b.booking_date >= ?
               ORDER BY b.booking_date, b.start_time""",
            (client_id, BookingModel._yesterday())
        ).fetchall()

    @staticmethod
    def get_by_date(target_date, status_filter='all', search_query=''):
    #Admin: termini za datum sa opcijskim filterom i pretragom.
        db = get_db()
        query = """SELECT b.*, u.username, u.phone, u.email,
                          s.name as service_name, s.key as service_key,
                          s.duration, s.price
                   FROM bookings b
                   JOIN users u ON b.client_id = u.id
                   JOIN services s ON b.service_id = s.id
                   WHERE b.booking_date = ?"""
        params = [target_date]

        if status_filter != 'all':
            query += " AND b.status = ?"
            params.append(status_filter)

        if search_query:
            query += " AND (u.username LIKE ? OR u.phone LIKE ? OR u.email LIKE ?)"
            like = f'%{search_query}%'
            params.extend([like, like, like])

        query += " ORDER BY b.start_time"
        return db.execute(query, params).fetchall()

    @staticmethod
    def get_day_bookings_for_timeline(target_date):

        db = get_db()
        return db.execute(
            """SELECT b.*, u.username, u.phone,
                      s.name as service_name, s.key as service_key
               FROM bookings b
               JOIN users u ON b.client_id = u.id
               JOIN services s ON b.service_id = s.id
               WHERE b.booking_date = ? AND b.status != 'cancelled'
               ORDER BY b.start_time""",
            (target_date,)
        ).fetchall()

    @staticmethod
    def get_booked_ranges(target_date, exclude_id=None):

        db = get_db()
        query = """SELECT start_time, end_time FROM bookings
                   WHERE booking_date=? AND status != 'cancelled'"""
        params = [target_date]
        if exclude_id:
            query += " AND id != ?"
            params.append(exclude_id)
        return db.execute(query, params).fetchall()

    @staticmethod
    def update_status(booking_id, status):
        db = get_db()
        db.execute("UPDATE bookings SET status=? WHERE id=?", (status, booking_id))
        db.commit()

    @staticmethod
    def reschedule(booking_id, service_id, booking_date, start_time, end_time, note):
        db = get_db()
        db.execute(
            """UPDATE bookings
               SET service_id=?, booking_date=?, start_time=?, end_time=?,
                   note=?, status='pending'
               WHERE id=?""",
            (service_id, booking_date, start_time, end_time, note, booking_id)
        )
        db.commit()

    @staticmethod
    def get_stats():

        db = get_db()
        today = date.today().isoformat()
        week_end = (date.today() + timedelta(days=6)).isoformat()

        today_count = db.execute(
            "SELECT COUNT(*) as c FROM bookings WHERE booking_date=? AND status != 'cancelled'",
            (today,)
        ).fetchone()['c']

        pending_count = db.execute(
            "SELECT COUNT(*) as c FROM bookings WHERE status='pending' AND booking_date >= ?",
            (today,)
        ).fetchone()['c']

        week_count = db.execute(
            """SELECT COUNT(*) as c FROM bookings
               WHERE booking_date BETWEEN ? AND ? AND status != 'cancelled'""",
            (today, week_end)
        ).fetchone()['c']

        return {
            'today': today_count,
            'pending': pending_count,
            'week': week_count,
        }

    @staticmethod
    def get_booking_with_details(booking_id, client_id=None):

        db = get_db()
        query = """SELECT b.*, s.key as service_key, s.name as service_name, s.duration
                   FROM bookings b
                   JOIN services s ON b.service_id = s.id
                   WHERE b.id=? AND b.status != 'cancelled'"""
        params = [booking_id]
        if client_id:
            query += " AND b.client_id=?"
            params.append(client_id)
        return db.execute(query, params).fetchone()
