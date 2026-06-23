"""Client rute — dashboard, rezervacija, izmjena, otkazivanje."""

from datetime import date, timedelta, datetime

from flask import (
    Blueprint, render_template, redirect, url_for,
    request, session, flash, current_app
)

from app.routes.auth import client_required
from app.models.service import ServiceModel
from app.models.booking import BookingModel
from app.models.user import UserModel
from app.services.slot_engine import generate_available_slots
from app.services.email_service import send_booking_confirmation

client_bp = Blueprint('client', __name__)


def _date_options():
    """Generiše opcije datuma (14 radnih dana unaprijed)."""
    cfg = current_app.config
    options = []
    for i in range(14):
        d = date.today() + timedelta(days=i)
        if d.weekday() in cfg['WORK_DAYS']:
            options.append({
                'value': d.isoformat(),
                'label': f"{cfg['DAY_NAMES'][d.weekday()]} {d.strftime('%d.%m.')}",
                'is_today': d == date.today()
            })
    return options


@client_bp.route('/')
@client_required
def dashboard():
    selected_date = request.args.get('date', date.today().isoformat())
    selected_service = request.args.get('service', 'haircut')

    try:
        target = date.fromisoformat(selected_date)
    except ValueError:
        target = date.today()

    services = ServiceModel.get_all()
    if selected_service not in services:
        selected_service = list(services.keys())[0] if services else 'haircut'

    slots = generate_available_slots(target, selected_service)
    my_bookings = BookingModel.get_client_bookings(session['user_id'])
    has_active = BookingModel.has_active_booking(session['user_id'])

    return render_template('client_dashboard.html',
                           services=services,
                           selected_service=selected_service,
                           selected_date=selected_date,
                           slots=slots,
                           date_options=_date_options(),
                           my_bookings=my_bookings,
                           has_active=has_active,
                           today=date.today().isoformat())


@client_bp.route('/book', methods=['POST'])
@client_required
def book():
    # Limit: samo jedan aktivan termin po klijentu
    if BookingModel.has_active_booking(session['user_id']):
        flash('Već imate aktivan termin. Otkažite ili sačekajte postojeći prije nove rezervacije.', 'danger')
        return redirect(url_for('client.dashboard'))

    service_key  = request.form.get('service', '')
    booking_date = request.form.get('date', '')
    start_time   = request.form.get('time', '')
    note         = request.form.get('note', '').strip()

    service = ServiceModel.find_by_key(service_key)
    if not service:
        flash('Nevažeća usluga.', 'danger')
        return redirect(url_for('client.dashboard'))

    try:
        target = date.fromisoformat(booking_date)
    except ValueError:
        flash('Nevažeći datum.', 'danger')
        return redirect(url_for('client.dashboard'))

    if target < date.today():
        flash('Ne možete rezervisati prošle datume.', 'danger')
        return redirect(url_for('client.dashboard'))

    if start_time not in generate_available_slots(target, service_key):
        flash('Taj termin više nije dostupan.', 'danger')
        return redirect(url_for('client.dashboard'))

    end_time = (datetime.strptime(start_time, '%H:%M') +
                timedelta(minutes=service['duration'])).strftime('%H:%M')

    BookingModel.create(
        session['user_id'], service['id'],
        booking_date, start_time, end_time, note
    )

    # Pošalji email potvrdu
    user = UserModel.find_by_id(session['user_id'])
    if user:
        send_booking_confirmation(
            user['email'], user['username'],
            service['name'], booking_date, start_time
        )

    flash(f'Termin rezervisan: {service["name"]} — {booking_date} u {start_time}.',
          'success')
    return redirect(url_for('client.dashboard'))


@client_bp.route('/edit/<int:booking_id>', methods=['GET', 'POST'])
@client_required
def edit(booking_id):
    booking = BookingModel.get_booking_with_details(booking_id, session['user_id'])
    if not booking:
        flash('Termin nije pronađen.', 'danger')
        return redirect(url_for('client.dashboard'))

    # Odobreni termini se ne mogu mijenjati
    if booking['status'] == 'approved':
        flash('Odobreni termini se ne mogu mijenjati.', 'warning')
        return redirect(url_for('client.dashboard'))

    services = ServiceModel.get_all()

    if request.method == 'POST':
        new_date    = request.form.get('date', '')
        new_time    = request.form.get('time', '')
        new_service = request.form.get('service', booking['service_key'])
        new_note    = request.form.get('note', '').strip()

        svc = ServiceModel.find_by_key(new_service)
        if not svc:
            flash('Nevažeća usluga.', 'danger')
            return redirect(url_for('client.edit', booking_id=booking_id))

        try:
            target = date.fromisoformat(new_date)
        except ValueError:
            flash('Nevažeći datum.', 'danger')
            return redirect(url_for('client.edit', booking_id=booking_id))

        if target < date.today():
            flash('Ne možete rezervisati prošle datume.', 'danger')
            return redirect(url_for('client.edit', booking_id=booking_id))

        available = generate_available_slots(target, new_service,
                                             exclude_booking_id=booking_id)
        if new_time not in available:
            flash('Taj termin nije dostupan.', 'danger')
            return redirect(url_for('client.edit', booking_id=booking_id))

        new_end = (datetime.strptime(new_time, '%H:%M') +
                   timedelta(minutes=svc['duration'])).strftime('%H:%M')

        BookingModel.reschedule(booking_id, svc['id'],
                                new_date, new_time, new_end, new_note)
        flash('Termin uspješno izmijenjen.', 'success')
        return redirect(url_for('client.dashboard'))

    # GET
    selected_date = request.args.get('date', booking['booking_date'])
    selected_service = request.args.get('service', booking['service_key'])
    try:
        target = date.fromisoformat(selected_date)
    except ValueError:
        target = date.fromisoformat(booking['booking_date'])

    slots = generate_available_slots(target, selected_service,
                                     exclude_booking_id=booking_id)

    return render_template('client_edit.html',
                           booking=booking,
                           services=services,
                           selected_service=selected_service,
                           selected_date=selected_date,
                           slots=slots,
                           date_options=_date_options())


@client_bp.route('/cancel/<int:booking_id>', methods=['POST'])
@client_required
def cancel(booking_id):
    booking = BookingModel.find_by_id(booking_id)
    if not booking or booking['client_id'] != session['user_id']:
        return redirect(url_for('client.dashboard'))

    if booking['status'] == 'approved':
        flash('Odobreni termini se ne mogu otkazati.', 'warning')
        return redirect(url_for('client.dashboard'))

    if booking['status'] != 'cancelled':
        BookingModel.update_status(booking_id, 'cancelled')
        flash('Termin otkazan.', 'info')
    return redirect(url_for('client.dashboard'))
