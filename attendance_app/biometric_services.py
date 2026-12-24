"""Shared logic for biometric punches: used by the device API and the staff simulator."""
import re
from datetime import timedelta

from django.utils import timezone

from . import services
from .models import Employee

# Which Employee field holds the identifier for each method
METHODS = {'fingerprint': 'fingerprint_id', 'face': 'face_id', 'qr': 'qr_code'}
METHOD_LABELS = {'fingerprint': 'Fingerprint', 'face': 'Face recognition', 'qr': 'QR code'}

MIN_SECONDS_BETWEEN_PUNCHES = 60   # a second scan this soon after check-in is ignored
IDENTIFIER_RE = re.compile(r'[A-Za-z0-9_.:-]{1,100}')
DEVICE_RE = re.compile(r'[A-Za-z0-9_-]{1,50}')


def _fail(code, message, status):
    return {'ok': False, 'code': code, 'message': message}, status


def process_punch(method, identifier, device_id=''):
    """Check an employee in or out from a biometric scan. Returns (payload, http status)."""
    if method not in METHODS:
        return _fail('bad_method', 'method must be fingerprint, face or qr.', 400)
    identifier = (identifier or '').strip()
    if not IDENTIFIER_RE.fullmatch(identifier):
        return _fail('bad_identifier',
                     'identifier is missing or contains characters that are not allowed.', 400)

    employee = (Employee.objects.select_related('user')
                .filter(**{METHODS[method]: identifier}).first())
    if employee is None:
        return _fail('unknown', 'No employee is enrolled with this identifier.', 404)

    location = f'device:{device_id}' if DEVICE_RE.fullmatch(device_id or '') else ''
    name = employee.user.get_full_name() or employee.user.username
    now = timezone.now()

    try:
        current = services.open_record(employee, now)
        if current:
            if now - current.check_in < timedelta(seconds=MIN_SECONDS_BETWEEN_PUNCHES):
                return _fail('duplicate', f'Duplicate scan ignored for {name}.', 409)
            record = services.check_out(employee, method, location)
            action, moment = 'check_out', record.check_out
            message = f'{name} checked out at {services.fmt_time(moment)} ({record.work_hours} h).'
        else:
            record = services.check_in(employee, method, location)
            action, moment = 'check_in', record.check_in
            late = ' (late)' if record.status == 'late' else ''
            message = f'{name} checked in at {services.fmt_time(moment)}{late}.'
    except services.AttendanceError as error:
        return _fail('rejected', str(error), 409)

    return {
        'ok': True,
        'action': action,
        'method': method,
        'employee': {'employee_id': employee.employee_id, 'name': name},
        'status': record.status,
        'time': timezone.localtime(moment).isoformat(),
        'work_hours': str(record.work_hours),
        'message': message,
    }, 200