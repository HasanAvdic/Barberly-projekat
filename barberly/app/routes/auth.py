"""Auth rute — prijava, registracija, profil, admin setup."""

import re
from functools import wraps

from flask import (
    Blueprint, render_template, redirect, url_for,
    request, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

from app.models.user import UserModel

auth_bp = Blueprint('auth', __name__)


# ── Dekoratori ────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Morate se prijaviti.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Morate se prijaviti.', 'warning')
            return redirect(url_for('auth.login'))
        if session.get('role') != 'admin':
            flash('Pristup odbijen.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def client_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Morate se prijaviti.', 'warning')
            return redirect(url_for('auth.login'))
        if session.get('role') != 'client':
            flash('Pristup odbijen.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_bh_phone(phone):
    """Validira BH telefonski broj. Prihvata formate: 06X XXX XXX, +387 6X..., 00387 6X..."""
    cleaned = re.sub(r'[\s\-\(\)]', '', phone)
    # +387 6X XXXXXXX ili 00387 6X...
    if re.match(r'^(\+387|00387)6[0-9]{7,8}$', cleaned):
        return True
    # 06X XXX XXXX (lokalni format)
    if re.match(r'^06[0-9]{7,8}$', cleaned):
        return True
    return False


# ── Rute ──────────────────────────────────────────────────────────
@auth_bp.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('admin.dashboard') if session['role'] == 'admin'
                        else url_for('client.dashboard'))
    return redirect(url_for('auth.login'))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = UserModel.find_by_username(username)

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']

            # Admin mora promijeniti defaultne kredencijale
            if user['must_change_credentials']:
                flash('Morate promijeniti korisničko ime i lozinku.', 'warning')
                return redirect(url_for('auth.admin_setup'))

            flash(f'Dobrodošli, {user["username"]}!', 'success')
            return redirect(url_for('admin.dashboard') if user['role'] == 'admin'
                            else url_for('client.dashboard'))
        else:
            flash('Pogrešno korisničko ime ili lozinka.', 'danger')

    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email    = request.form.get('email', '').strip()
        phone    = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm', '')

        errors = []
        if not username or not email or not password:
            errors.append('Sva polja su obavezna.')
        if not validate_email(email):
            errors.append('Nevažeći format email adrese.')
        if not phone or not validate_bh_phone(phone):
            errors.append('Unesite validan BH broj telefona (npr. 061 234 567).')
        if password != confirm:
            errors.append('Lozinke se ne podudaraju.')
        if len(password) < 4:
            errors.append('Lozinka mora imati najmanje 4 karaktera.')
        if not request.form.get('terms'):
            errors.append('Morate prihvatiti uslove korištenja.')

        if errors:
            for e in errors:
                flash(e, 'danger')
        else:
            try:
                UserModel.create(username, email, phone,
                                 generate_password_hash(password))
                flash('Registracija uspješna! Prijavite se.', 'success')
                return redirect(url_for('auth.login'))
            except sqlite3.IntegrityError:
                flash('Korisničko ime ili email već postoji.', 'danger')

    return render_template('register.html')


@auth_bp.route('/admin-setup', methods=['GET', 'POST'])
@login_required
def admin_setup():
    """Prisilna promjena kredencijala za defaultnog admina."""
    if session.get('role') != 'admin':
        return redirect(url_for('auth.index'))

    user = UserModel.find_by_id(session['user_id'])
    if not user or not user['must_change_credentials']:
        return redirect(url_for('admin.dashboard'))

    if request.method == 'POST':
        new_username = request.form.get('username', '').strip()
        new_password = request.form.get('password', '')
        confirm      = request.form.get('confirm', '')

        errors = []
        if not new_username or len(new_username) < 3:
            errors.append('Korisničko ime mora imati najmanje 3 karaktera.')
        if new_username.lower() == 'admin':
            errors.append('Odaberite drugo korisničko ime.')
        if not new_password or len(new_password) < 6:
            errors.append('Lozinka mora imati najmanje 6 karaktera.')
        if new_password == 'admin123':
            errors.append('Odaberite drugačiju lozinku.')
        if new_password != confirm:
            errors.append('Lozinke se ne podudaraju.')

        if errors:
            for e in errors:
                flash(e, 'danger')
        else:
            try:
                UserModel.update_credentials(
                    session['user_id'], new_username,
                    generate_password_hash(new_password)
                )
                session['username'] = new_username
                flash('Kredencijali uspješno promijenjeni!', 'success')
                return redirect(url_for('admin.dashboard'))
            except sqlite3.IntegrityError:
                flash('To korisničko ime je već zauzeto.', 'danger')

    return render_template('admin_setup.html')


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('Uspješno ste se odjavili.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = UserModel.find_by_id(session['user_id'])

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        new_password = request.form.get('new_password', '')
        confirm = request.form.get('confirm_password', '')

        if not email or not validate_email(email):
            flash('Unesite validnu email adresu.', 'danger')
        else:
            pw_hash = None
            if new_password:
                if new_password != confirm:
                    flash('Lozinke se ne podudaraju.', 'danger')
                    return redirect(url_for('auth.profile'))
                if len(new_password) < 4:
                    flash('Lozinka mora imati najmanje 4 karaktera.', 'danger')
                    return redirect(url_for('auth.profile'))
                pw_hash = generate_password_hash(new_password)

            try:
                UserModel.update_profile(session['user_id'], email, phone, pw_hash)
                flash('Profil ažuriran.', 'success')
                return redirect(url_for('auth.profile'))
            except sqlite3.IntegrityError:
                flash('Taj email je već u upotrebi.', 'danger')

    return render_template('profile.html', user=user)
