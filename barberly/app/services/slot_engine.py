"""Barberly — engine za generisanje slobodnih termina."""

from datetime import datetime, timedelta, date
from flask import current_app
from app.models.service import ServiceModel
from app.models.booking import BookingModel


def generate_available_slots(target_date, service_key, exclude_booking_id=None):
    """
    Generiše listu dostupnih početnih vremena za dati datum i uslugu.
    Za današnji datum, prošli termini se automatski filtriraju (real-time).
    """
    cfg = current_app.config
    if target_date.weekday() not in cfg['WORK_DAYS']:
        return []

    service = ServiceModel.find_by_key(service_key)
    if not service:
        return []

    duration = service['duration']
    bookings = BookingModel.get_booked_ranges(
        target_date.isoformat(), exclude_id=exclude_booking_id
    )

    booked_ranges = []
    for b in bookings:
        s = datetime.strptime(b['start_time'], '%H:%M').time()
        e = datetime.strptime(b['end_time'], '%H:%M').time()
        booked_ranges.append((s, e))

    # Za danas: samo budući termini
    now_time = None
    if target_date == date.today():
        now_time = datetime.now().time()

    slots = []
    current = datetime.combine(target_date, cfg['WORK_START'])
    end_limit = datetime.combine(target_date, cfg['WORK_END'])

    while current + timedelta(minutes=duration) <= end_limit:
        slot_start = current.time()
        slot_end = (current + timedelta(minutes=duration)).time()

        # Preskoči prošle termine za danas
        if now_time and slot_start <= now_time:
            current += timedelta(minutes=cfg['SLOT_STEP'])
            continue

        conflict = any(slot_start < be and slot_end > bs for bs, be in booked_ranges)
        if not conflict:
            slots.append(slot_start.strftime('%H:%M'))

        current += timedelta(minutes=cfg['SLOT_STEP'])

    return slots
