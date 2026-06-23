from datetime import date, timedelta, datetime
import sqlite3

from flask import (
    Blueprint, render_template, redirect, url_for,
    request, flash, current_app
)

from app.routes.auth import admin_required
from app.models.service import ServiceModel
from app.models.booking import BookingModel

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/')
@admin_required
def dashboard():
    cfg = current_app.config
    view_date = request.args.get('date', date.today().isoformat())
    status_filter = request.args.get('status', 'all')
    search_query = request.args.get('q', '').strip()

    try:
        target = date.fromisoformat(view_date)
    except ValueError:
        target = date.today()


    yesterday = date.today() - timedelta(days=1)
    if target < yesterday:
        target = yesterday
        view_date = yesterday.isoformat()

    bookings = BookingModel.get_by_date(target.isoformat(), status_filter, search_query)
    stats = BookingModel.get_stats()


    date_options = []
    for i in range(-1, 11):
        d = date.today() + timedelta(days=i)
        date_options.append({
            'value': d.isoformat(),
            'label': f"{cfg['DAY_NAMES'][d.weekday()]} {d.strftime('%d.%m.')}",
            'is_today': d == date.today(),
            'is_workday': d.weekday() in cfg['WORK_DAYS']
        })


    timeline = []
    if target.weekday() in cfg['WORK_DAYS']:
        all_day = BookingModel.get_day_bookings_for_timeline(target.isoformat())
        current = datetime.combine(target, cfg['WORK_START'])
        end_limit = datetime.combine(target, cfg['WORK_END'])
        while current < end_limit:
            t = current.time().strftime('%H:%M')
            slot_booking = None
            for b in all_day:
                if b['start_time'] <= t < b['end_time']:
                    slot_booking = dict(b)
                    break
            timeline.append({'time': t, 'booking': slot_booking})
            current += timedelta(minutes=cfg['SLOT_STEP'])

    services = ServiceModel.get_all(active_only=False)

    return render_template('admin_dashboard.html',
                           bookings=bookings,
                           view_date=view_date,
                           target=target,
                           date_options=date_options,
                           timeline=timeline,
                           stats=stats,
                           services=services,
                           status_filter=status_filter,
                           search_query=search_query,
                           today=date.today().isoformat())


@admin_bp.route('/approve/<int:booking_id>', methods=['POST'])
@admin_required
def approve(booking_id):
    BookingModel.update_status(booking_id, 'approved')
    flash('Termin odobren.', 'success')
    return redirect(request.referrer or url_for('admin.dashboard'))


@admin_bp.route('/cancel/<int:booking_id>', methods=['POST'])
@admin_required
def cancel(booking_id):
    BookingModel.update_status(booking_id, 'cancelled')
    flash('Termin otkazan.', 'info')
    return redirect(request.referrer or url_for('admin.dashboard'))


@admin_bp.route('/services')
@admin_required
def services():
    all_services = ServiceModel.get_all(active_only=False)
    return render_template('admin_services.html', services=all_services)


@admin_bp.route('/services/add', methods=['POST'])
@admin_required
def add_service():
    key      = request.form.get('key', '').strip().lower().replace(' ', '_')
    name     = request.form.get('name', '').strip()
    duration = request.form.get('duration', '0')
    price    = request.form.get('price', '0')

    if not key or not name:
        flash('Ključ i naziv su obavezni.', 'danger')
        return redirect(url_for('admin.services'))

    try:
        duration, price = int(duration), float(price)
    except ValueError:
        flash('Trajanje i cijena moraju biti brojevi.', 'danger')
        return redirect(url_for('admin.services'))

    try:
        ServiceModel.create(key, name, duration, price)
        flash(f'Usluga "{name}" dodana.', 'success')
    except sqlite3.IntegrityError:
        flash('Usluga sa tim ključem već postoji.', 'danger')

    return redirect(url_for('admin.services'))


@admin_bp.route('/services/edit/<int:service_id>', methods=['POST'])
@admin_required
def edit_service(service_id):
    name     = request.form.get('name', '').strip()
    duration = request.form.get('duration', '0')
    price    = request.form.get('price', '0')
    active   = 1 if request.form.get('active') else 0

    try:
        duration, price = int(duration), float(price)
    except ValueError:
        flash('Nevažeći podaci.', 'danger')
        return redirect(url_for('admin.services'))

    ServiceModel.update(service_id, name, duration, price, active)
    flash('Usluga ažurirana.', 'success')
    return redirect(url_for('admin.services'))


@admin_bp.route('/services/delete/<int:service_id>', methods=['POST'])
@admin_required
def delete_service(service_id):
    result = ServiceModel.delete(service_id)
    if result == 'deactivated':
        flash('Usluga deaktivirana (ima postojeće rezervacije).', 'info')
    else:
        flash('Usluga obrisana.', 'success')
    return redirect(url_for('admin.services'))
