"""Business rules for leave: balances, approval, cancellation and attendance sync."""
from datetime import date, timedelta

from django.db import transaction
from django.utils import timezone

from .models import Attendance, LeaveRequest, LeaveType, Notification
from .services import get_shift


class LeaveError(Exception):
    """A problem that can be shown to the user."""


def year_days(start, end, year):
    """How many days of the range fall inside the given calendar year."""
    first = max(start, date(year, 1, 1))
    last = min(end, date(year, 12, 31))
    return max((last - first).days + 1, 0)


def used_days(employee, leave_type, year, statuses=('approved',), exclude_pk=None):
    leaves = LeaveRequest.objects.filter(
        employee=employee, leave_type=leave_type, status__in=statuses,
        start_date__lte=date(year, 12, 31), end_date__gte=date(year, 1, 1),
    )
    if exclude_pk:
        leaves = leaves.exclude(pk=exclude_pk)
    return sum(year_days(leave.start_date, leave.end_date, year) for leave in leaves)


def leave_balances(employee, year):
    """One row per leave type: allowed, used, pending and remaining days."""
    rows = []
    for leave_type in LeaveType.objects.order_by('name'):
        used = used_days(employee, leave_type, year, ('approved',))
        pending = used_days(employee, leave_type, year, ('pending',))
        unlimited = leave_type.days_per_year == 0
        rows.append({
            'type': leave_type,
            'allowed': leave_type.days_per_year,
            'unlimited': unlimited,
            'used': used,
            'pending': pending,
            'remaining': None if unlimited else max(leave_type.days_per_year - used - pending, 0),
        })
    return rows


def sync_attendance(leave):
    """Mark every day of an approved leave as 'On Leave' in attendance."""
    day = leave.start_date
    while day <= leave.end_date:
        record, created = Attendance.objects.get_or_create(
            employee=leave.employee, date=day,
            defaults={'status': 'leave', 'shift': get_shift(leave.employee, day)},
        )
        if not created and not record.check_in and record.status != 'leave':
            record.status = 'leave'
            record.save(update_fields=['status', 'updated_at'])
        day += timedelta(days=1)


def clear_attendance(leave):
    """Remove the 'On Leave' marks again (days with a real check-in are kept)."""
    Attendance.objects.filter(
        employee=leave.employee, date__range=(leave.start_date, leave.end_date),
        status='leave', check_in__isnull=True,
    ).delete()


def _notify(leave, kind, text):
    Notification.objects.create(employee=leave.employee, type=kind, message=text)


@transaction.atomic
def decide(leave, user, approve):
    if leave.status != 'pending':
        raise LeaveError(f'This request is already {leave.get_status_display().lower()}.')
    now = timezone.now()
    period = f'{leave.start_date:%d-%m-%Y} to {leave.end_date:%d-%m-%Y}'
    leave.approver = user
    if approve:
        leave.status = 'approved'
        leave.approved_at = now
        leave.save()
        sync_attendance(leave)
        _notify(leave, 'leave_approved', f'Your {leave.leave_type.name} ({period}) was approved.')
    else:
        leave.status = 'rejected'
        leave.rejected_at = now
        leave.save()
        _notify(leave, 'leave_rejected', f'Your {leave.leave_type.name} ({period}) was rejected.')


@transaction.atomic
def cancel(leave):
    today = timezone.localdate()
    if leave.status == 'pending':
        was_approved = False
    elif leave.status == 'approved' and leave.start_date > today:
        was_approved = True
    else:
        raise LeaveError('This request can no longer be cancelled.')
    leave.status = 'cancelled'
    leave.save()
    if was_approved:
        clear_attendance(leave)