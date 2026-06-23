import sys
import os


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import TestConfig
from app import create_app
from db import get_db


def get_test_app():

    if os.path.exists('/tmp/barberly_test.db'):
        os.remove('/tmp/barberly_test.db')
    app = create_app(TestConfig)
    return app


def register(c, username='testuser', email='test@test.com', password='test1234', phone='061234567'):
    return c.post('/register', data={
        'username': username, 'email': email, 'phone': phone,
        'password': password, 'confirm': password, 'terms': '1',
    }, follow_redirects=True)


def login(c, username='testuser', password='test1234'):
    return c.post('/login', data={
        'username': username, 'password': password,
    }, follow_redirects=True)


def login_admin(c):
    return c.post('/login', data={
        'username': 'admin', 'password': 'admin123',
    }, follow_redirects=True)


def next_workday():

    from datetime import date, timedelta
    d = date.today() + timedelta(days=1)
    while d.weekday() > 5:
        d += timedelta(days=1)
    return d.isoformat()


def book(c, service='haircut', time='10:00'):
    return c.post('/client/book', data={
        'service': service, 'date': next_workday(),
        'time': time, 'note': 'Test',
    }, follow_redirects=True)



class TestAuth:


    def setup_method(self):
        self.app = get_test_app()
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def teardown_method(self):
        self.ctx.pop()

    def test_login_page(self):
        r = self.client.get('/login')
        assert r.status_code == 200

    def test_register_page(self):
        r = self.client.get('/register')
        assert r.status_code == 200

    def test_register_success(self):
        r = register(self.client)
        assert 'Registracija uspješna'.encode() in r.data

    def test_register_duplicate(self):
        register(self.client)
        r = register(self.client, email='other@t.com')
        assert 'već postoji'.encode() in r.data

    def test_register_bad_email(self):
        r = register(self.client, email='bademail')
        assert 'Nevažeći format'.encode() in r.data

    def test_register_password_mismatch(self):
        r = self.client.post('/register', data={
            'username': 'u', 'email': 'u@t.com', 'password': 'a', 'confirm': 'b',
        }, follow_redirects=True)
        assert 'ne podudaraju'.encode() in r.data

    def test_login_success(self):
        register(self.client)
        r = login(self.client)
        assert 'Dobrodošli'.encode() in r.data

    def test_login_wrong_password(self):
        register(self.client)
        r = login(self.client, password='wrong')
        assert 'Pogrešno'.encode() in r.data

    def test_admin_login(self):
        r = login_admin(self.client)
        assert r.status_code == 200

    def test_logout(self):
        register(self.client)
        login(self.client)
        r = self.client.get('/logout', follow_redirects=True)
        assert 'odjavili'.encode() in r.data

    def test_register_invalid_phone(self):
        r = register(self.client, phone='12345')
        assert 'validan BH broj'.encode() in r.data

    def test_register_valid_bh_phone_formats(self):
        r = register(self.client, phone='061234567')
        assert 'Registracija uspješna'.encode() in r.data

    def test_register_without_terms(self):
        r = self.client.post('/register', data={
            'username': 'u2', 'email': 'u2@t.com', 'phone': '061234567',
            'password': 'test1234', 'confirm': 'test1234', 'terms': '',
        }, follow_redirects=True)
        assert 'uslove korištenja'.encode() in r.data


class TestAdminSetup:


    def setup_method(self):
        self.app = get_test_app()
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def teardown_method(self):
        self.ctx.pop()

    def test_admin_redirected_to_setup(self):
        r = login_admin(self.client)
        assert 'promijeniti'.encode() in r.data

    def test_setup_rejects_admin_username(self):
        login_admin(self.client)
        r = self.client.post('/admin-setup', data={
            'username': 'admin', 'password': 'newpass123', 'confirm': 'newpass123',
        }, follow_redirects=True)
        assert 'drugo korisničko'.encode() in r.data

    def test_setup_success(self):
        login_admin(self.client)
        r = self.client.post('/admin-setup', data={
            'username': 'frizer', 'password': 'novasifra', 'confirm': 'novasifra',
        }, follow_redirects=True)
        assert 'uspješno promijenjeni'.encode() in r.data


class TestBooking:


    def setup_method(self):
        self.app = get_test_app()
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        register(self.client)
        login(self.client)

    def teardown_method(self):
        self.ctx.pop()

    def test_dashboard_loads(self):
        r = self.client.get('/client/')
        assert r.status_code == 200

    def test_create_booking(self):
        r = book(self.client)
        assert 'Termin rezervisan'.encode() in r.data

    def test_booking_saved(self):
        book(self.client)
        db = get_db()
        row = db.execute("SELECT * FROM bookings").fetchone()
        assert row is not None
        assert row['status'] == 'pending'

    def test_booking_invalid_service(self):
        r = book(self.client, service='nonexistent')
        assert 'Nevažeća'.encode() in r.data

    def test_edit_booking(self):
        book(self.client, time='10:00')
        db = get_db()
        bid = db.execute("SELECT id FROM bookings").fetchone()['id']

        r = self.client.post(f'/client/edit/{bid}', data={
            'service': 'haircut', 'date': next_workday(),
            'time': '14:00', 'note': 'Changed',
        }, follow_redirects=True)
        assert 'izmijenjen'.encode() in r.data

    def test_cancel_booking(self):
        book(self.client)
        db = get_db()
        bid = db.execute("SELECT id FROM bookings").fetchone()['id']

        r = self.client.post(f'/client/cancel/{bid}', follow_redirects=True)
        assert 'otkazan'.encode() in r.data

        row = db.execute("SELECT status FROM bookings WHERE id=?", (bid,)).fetchone()
        assert row['status'] == 'cancelled'

    def test_booking_limit_one_active(self):
        book(self.client, time='10:00')
        r = book(self.client, time='11:00')
        assert 'Već imate aktivan termin'.encode() in r.data

    def test_booking_allowed_after_cancel(self):
        book(self.client, time='10:00')
        db = get_db()
        bid = db.execute("SELECT id FROM bookings").fetchone()['id']
        self.client.post(f'/client/cancel/{bid}', follow_redirects=True)

        r = book(self.client, time='11:00')
        assert 'Termin rezervisan'.encode() in r.data

    def test_approved_booking_cannot_cancel(self):
        book(self.client)
        db = get_db()
        bid = db.execute("SELECT id FROM bookings").fetchone()['id']
        db.execute("UPDATE bookings SET status='approved' WHERE id=?", (bid,))
        db.commit()

        r = self.client.post(f'/client/cancel/{bid}', follow_redirects=True)
        assert 'ne mogu otkazati'.encode() in r.data

    def test_approved_booking_cannot_edit(self):
        book(self.client)
        db = get_db()
        bid = db.execute("SELECT id FROM bookings").fetchone()['id']
        db.execute("UPDATE bookings SET status='approved' WHERE id=?", (bid,))
        db.commit()

        r = self.client.get(f'/client/edit/{bid}', follow_redirects=True)
        assert 'ne mogu mijenjati'.encode() in r.data


class TestAdmin:


    def setup_method(self):
        self.app = get_test_app()
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()


        db = get_db()
        db.execute("UPDATE users SET must_change_credentials=0 WHERE username='admin'")
        db.commit()

        register(self.client, username='klijent', email='k@t.com')
        login(self.client, username='klijent')
        book(self.client)
        self.client.get('/logout')
        login_admin(self.client)

    def teardown_method(self):
        self.ctx.pop()

    def test_admin_dashboard(self):
        r = self.client.get('/admin/')
        assert r.status_code == 200

    def test_approve(self):
        db = get_db()
        bid = db.execute("SELECT id FROM bookings WHERE status='pending'").fetchone()['id']
        r = self.client.post(f'/admin/approve/{bid}', follow_redirects=True)
        assert 'odobren'.encode() in r.data

    def test_cancel(self):
        db = get_db()
        bid = db.execute("SELECT id FROM bookings").fetchone()['id']
        r = self.client.post(f'/admin/cancel/{bid}', follow_redirects=True)
        assert 'otkazan'.encode() in r.data

    def test_search(self):
        r = self.client.get(f'/admin/?q=klijent&date={next_workday()}')
        assert r.status_code == 200

    def test_filter_status(self):
        r = self.client.get('/admin/?status=pending')
        assert r.status_code == 200


class TestServices:


    def setup_method(self):
        self.app = get_test_app()
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db = get_db()
        db.execute("UPDATE users SET must_change_credentials=0 WHERE username='admin'")
        db.commit()
        login_admin(self.client)

    def teardown_method(self):
        self.ctx.pop()

    def test_services_page(self):
        r = self.client.get('/admin/services')
        assert r.status_code == 200

    def test_add_service(self):
        r = self.client.post('/admin/services/add', data={
            'key': 'fade', 'name': 'Fade', 'duration': '25', 'price': '18',
        }, follow_redirects=True)
        assert 'dodana'.encode() in r.data

    def test_edit_service(self):
        db = get_db()
        sid = db.execute("SELECT id FROM services WHERE key='haircut'").fetchone()['id']
        r = self.client.post(f'/admin/services/edit/{sid}', data={
            'name': 'Klasično', 'duration': '35', 'price': '18', 'active': 'on',
        }, follow_redirects=True)
        assert 'ažurirana'.encode() in r.data

    def test_delete_service(self):
        self.client.post('/admin/services/add', data={
            'key': 'del_me', 'name': 'Za brisanje', 'duration': '15', 'price': '5',
        })
        db = get_db()
        sid = db.execute("SELECT id FROM services WHERE key='del_me'").fetchone()['id']
        r = self.client.post(f'/admin/services/delete/{sid}', follow_redirects=True)
        assert 'obrisana'.encode() in r.data


class TestAuthorization:


    def setup_method(self):
        self.app = get_test_app()
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def teardown_method(self):
        self.ctx.pop()

    def test_unauthenticated_redirect(self):
        r = self.client.get('/client/', follow_redirects=True)
        assert 'prijaviti'.encode() in r.data

    def test_client_blocked_from_admin(self):
        register(self.client)
        login(self.client)
        r = self.client.get('/admin/', follow_redirects=True)
        assert 'Pristup odbijen'.encode() in r.data

    def test_admin_blocked_from_client(self):
        db = get_db()
        db.execute("UPDATE users SET must_change_credentials=0 WHERE username='admin'")
        db.commit()
        login_admin(self.client)
        r = self.client.get('/client/', follow_redirects=True)
        assert 'Pristup odbijen'.encode() in r.data

    def test_profile_requires_login(self):
        r = self.client.get('/profile', follow_redirects=True)
        assert 'prijaviti'.encode() in r.data



if __name__ == '__main__':

    import unittest


    test_classes = [TestAuth, TestAdmin, TestBooking, TestServices,
                    TestAdminSetup, TestAuthorization]
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    for cls in test_classes:

        if hasattr(cls, 'setup_method') and not hasattr(cls, 'setUp'):
            cls.setUp = cls.setup_method
        if hasattr(cls, 'teardown_method') and not hasattr(cls, 'tearDown'):
            cls.tearDown = cls.teardown_method
        suite.addTests(loader.loadTestsFromTestCase(
            type(cls.__name__, (cls, unittest.TestCase), {})
        ))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print()
    total = result.testsRun
    failed = len(result.failures) + len(result.errors)
    print(f"{'=' * 50}")
    print(f"  {total - failed}/{total} tests passed"
          f"{'  ✅  ALL CLEAR' if failed == 0 else f'  ❌  {failed} FAILED'}")
    print(f"{'=' * 50}")

    sys.exit(0 if failed == 0 else 1)
