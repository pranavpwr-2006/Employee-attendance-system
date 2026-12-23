"""Business rules for attendance: shifts, late marks, work hours and overtime."""
import re
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import Attendance, EmployeeShift, Notification

LATE_GRACE_MINUTES = 15          # minutes allowed after the shift start
MIN_HOURS_FOR_BREAK = 4          # the shift break is deducted only after this many hours
DEFAULT_SCHEDULED_HOURS = Decimal('8.00')   # used when no shift is assigned
MAX_OVERNIGHT_HOURS = 16         # an overnight check-in stays open this long
LOCATION_RE = re.compile(r'^-?\d{1,3}(\.\d+)?,-?\d{1,3}(\.\d+)?$')


class AttendanceError(Exception):
    """A problem that can be shown to the user (e.g. already checked in)."""


def get_employee(user):
    """The Employee profile of a login user, or None."""
    try:
        return user.employee
    except ObjectDoesNotExist:
        return None


def clean_location(value):
    """Accept only 'latitude,longitude' text; anything else becomes empty."""
    value = (value or '').strip()
    return value if LOCATION_RE.match(value) else ''


def to_hours(minutes):
    return (Decimal(str(minutes)) / Decimal(60)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def fmt_time(moment):
    return timezone.localtime(moment).strftime('%I:%M %p')


def get_shift(employee, day):
    """The shift the employee was assigned on the given date."""
    assignment = (
        EmployeeShift.objects.filter(employee=employee, start_date__lte=day)
        .filter(Q(end_date__isnull=True) | Q(end_date__gte=day))
        .select_related('shift')
        .order_by('-is_active', '-start_date')
        .first()
    )
    return assignment.shift if assignment else None


def is_overnight(shift):
    return shift is not None and shift.end_time <= shift.start_time


def scheduled_hours(shift):
    """Paid hours in a shift (break excluded)."""
    if shift is None:
        return DEFAULT_SCHEDULED_HOURS
    start = datetime.combine(date.today(), shift.start_time)
    end = datetime.combine(date.today(), shift.end_time)
    if end <= start:
        end += timedelta(days=1)
    minutes = (end - start).total_seconds() / 60 - shift.break_duration
    return to_hours(max(minutes, 0))


def status_for_check_in(shift, check_in):
    if shift is None:
        return 'present'
    day = timezone.localtime(check_in).date()
    start = timezone.make_aware(datetime.combine(day, shift.start_time))
    return 'late' if check_in > start + timedelta(minutes=LATE_GRACE_MINUTES) else 'present'


def apply_hours(att):
    """Fill work_hours and overtime_hours from check-in/out and the shift."""
    if not (att.check_in and att.check_out):
        att.work_hours = Decimal('0.00')
        att.overtime_hours = Decimal('0.00')
        return
    minutes = (att.check_out - att.check_in).total_seconds() / 60
    if att.shift and minutes >= MIN_HOURS_FOR_BREAK * 60:
        minutes -= att.shift.break_duration
    att.work_hours = to_hours(max(minutes, 0))
    att.overtime_hours = max(att.work_hours - scheduled_hours(att.shift), Decimal('0.00'))


def open_record(employee, now=None):
    """The attendance record the employee is currently checked in on, if any."""
    now = now or timezone.now()
    today = timezone.localdate(now)
    records = (
        Attendance.objects.filter(
            employee=employee, check_in__isnull=False, check_out__isnull=True,
            date__gte=today - timedelta(days=1),
        )
        .select_related('shift')
        .order_by('-date')
    )
    for rec in records:
        if rec.date == today:
            return rec
        # yesterday's record counts only for an overnight shift that is still running
        if is_overnight(rec.shift) and now - rec.check_in < timedelta(hours=MAX_OVERNIGHT_HOURS):
            return rec
    return None


def _notify(employee, kind, message):
    Notification.objects.create(employee=employee, type=kind, message=message)


@transaction.atomic
def check_in(employee, method='web', location=''):
    if not employee.is_active:
        raise AttendanceError('This employee is inactive.')
    now = timezone.now()
    today = timezone.localdate(now)

    current = open_record(employee, now)
    if current:
        raise AttendanceError(
            f'{employee} is already checked in since {fmt_time(current.check_in)}. Check out first.')

    att, _ = Attendance.objects.get_or_create(employee=employee, date=today)
    if att.check_in:
        raise AttendanceError(f'Attendance for today is already complete for {employee}.')

    shift = get_shift(employee, today)
    att.shift = shift
    att.check_in = now
    att.status = status_for_check_in(shift, now)
    att.check_in_method = method
    att.check_in_location = location
    att.save()
    _notify(employee, 'check_in', f'Checked in at {fmt_time(now)}.')
    return att


@transaction.atomic
def check_out(employee, method='web', location=''):
    now = timezone.now()
    att = open_record(employee, now)
    if att is None:
        raise AttendanceError(f'{employee} has not checked in yet.')

    att.check_out = now
    att.check_out_method = method
    att.check_out_location = location
    apply_hours(att)
    if att.work_hours < scheduled_hours(att.shift) / 2:
        att.status = 'half_day'
    att.save()
    _notify(employee, 'check_out', f'Checked out at {fmt_time(now)}. Worked {att.work_hours} hours.')
    return att