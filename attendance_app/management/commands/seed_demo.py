"""Creates demo employees, 30 days of attendance and sample leave.

Run with:  python manage.py seed_demo
Safe to run again: it only adds what is missing.
"""
import random
from datetime import date, datetime, time, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from attendance_app import services
from attendance_app.leave_services import decide
from attendance_app.models import (
    Attendance, Department, Employee, EmployeeShift, Holiday,
    LeaveRequest, LeaveType, Shift,
)
from attendance_app.report_services import WEEKEND_DAYS, holiday_dates

DEMO_PASSWORD = 'Demo@12345'
DAYS = 30

DEPARTMENTS = [
    ('Engineering', 'ENG'), ('Human Resources', 'HR'), ('Sales', 'SALES'),
    ('Finance', 'FIN'), ('Customer Support', 'SUP'),
]
SHIFTS = [
    ('Morning', time(9, 0), time(17, 0), 60),
    ('Evening', time(14, 0), time(22, 0), 60),
    ('Night', time(22, 0), time(6, 0), 45),
]
LEAVE_TYPES = [
    ('Casual Leave', 'CL', 12, True),
    ('Sick Leave', 'SL', 10, True),
    ('Unpaid Leave', 'UL', 0, False),
]
HOLIDAYS = [
    ('Republic Day', 1, 26), ('Independence Day', 8, 15),
    ('Gandhi Jayanti', 10, 2), ('Christmas', 12, 25),
]
# username, first name, last name, department code, shift
EMPLOYEES = [
    ('aarav.mehta', 'Aarav', 'Mehta', 'ENG', 'Morning'),
    ('diya.nair', 'Diya', 'Nair', 'ENG', 'Morning'),
    ('rohan.joshi', 'Rohan', 'Joshi', 'SALES', 'Evening'),
    ('sneha.kulkarni', 'Sneha', 'Kulkarni', 'HR', 'Morning'),
    ('vikram.shah', 'Vikram', 'Shah', 'FIN', 'Morning'),
    ('ananya.rao', 'Ananya', 'Rao', 'SUP', 'Evening'),
    ('kabir.singh', 'Kabir', 'Singh', 'SALES', 'Morning'),
    ('meera.iyer', 'Meera', 'Iyer', 'ENG', 'Morning'),
]
# employee index, leave type, start offset, end offset (days from today), final status, reason
LEAVE_PLAN = [
    (0, 'CL', -18, -17, 'approved', 'Family function'),
    (1, 'SL', -10, -9, 'approved', 'Fever and rest'),
    (2, 'CL', -5, -5, 'rejected', 'Personal work'),
    (3, 'CL', 7, 8, 'pending', 'Short trip'),
    (4, 'SL', 3, 3, 'pending', 'Medical check-up'),
    (5, 'UL', -25, -24, 'approved', 'Personal matter'),
]


def aware(day, clock):
    return timezone.make_aware(datetime.combine(day, clock))


class Command(BaseCommand):
    help = 'Create demo employees, attendance and leave for screenshots and the database dump.'

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()

        departments = {}
        for name, code in DEPARTMENTS:
            found = Department.objects.filter(Q(name=name) | Q(code=code)).first()
            departments[code] = found or Department.objects.create(
                name=name, code=code, description=f'{name} team')

        shifts = {}
        for name, start, end, minutes in SHIFTS:
            shifts[name], _ = Shift.objects.get_or_create(
                name=name,
                defaults={'start_time': start, 'end_time': end, 'break_duration': minutes})

        leave_types = {}
        for name, code, days, paid in LEAVE_TYPES:
            found = LeaveType.objects.filter(Q(code=code) | Q(name=name)).first()
            leave_types[code] = found or LeaveType.objects.create(
                name=name, code=code, days_per_year=days, is_paid=paid)

        for name, month, day in HOLIDAYS:
            Holiday.objects.get_or_create(
                name=name,
                defaults={'date': date(today.year, month, day), 'is_annual': True,
                          'description': 'Public holiday'})

        employees = []
        for number, (username, first, last, dept_code, shift_name) in enumerate(EMPLOYEES, start=101):
            employee = Employee.objects.filter(employee_id=f'EMP{number}').first()
            if employee is None:
                user = User.objects.filter(username=username).first() or User.objects.create_user(
                    username=username, email=f'{username}@example.com', password=DEMO_PASSWORD,
                    first_name=first, last_name=last)
                employee = Employee.objects.create(
                    user=user, employee_id=f'EMP{number}', department=departments[dept_code],
                    phone=f'98765{number:05d}', address='Pune, Maharashtra',
                    hire_date=today - timedelta(days=200))
            EmployeeShift.objects.get_or_create(
                employee=employee, shift=shifts[shift_name], start_date=employee.hire_date,
                defaults={'is_active': True})
            employees.append(employee)

        # Leave first, so approved days become "On Leave" before attendance is generated
        approver = User.objects.filter(is_superuser=True).first()
        for index, code, start_offset, end_offset, final, reason in LEAVE_PLAN:
            leave, created = LeaveRequest.objects.get_or_create(
                employee=employees[index], leave_type=leave_types[code],
                start_date=today + timedelta(days=start_offset),
                end_date=today + timedelta(days=end_offset),
                defaults={'reason': reason, 'status': 'pending'})
            if created and final != 'pending':
                decide(leave, approver, final == 'approved')

        rng = random.Random(2026)
        holidays = holiday_dates(today - timedelta(days=DAYS), today)
        for employee in Employee.objects.filter(is_active=True):
            for back in range(DAYS, 0, -1):
                day = today - timedelta(days=back)
                if day < employee.hire_date or day.weekday() in WEEKEND_DAYS or day in holidays:
                    continue
                if Attendance.objects.filter(employee=employee, date=day).exists():
                    continue
                shift = services.get_shift(employee, day)
                if shift is None or services.is_overnight(shift):
                    continue

                roll = rng.random()
                if roll < 0.04:
                    continue            # absent: no record, reports count it as absent
                start = aware(day, shift.start_time)
                end = aware(day, shift.end_time)
                status = 'present'
                check_in = start + timedelta(minutes=rng.randint(-15, 10))
                check_out = end + timedelta(minutes=rng.randint(-10, 70))
                if roll < 0.12:
                    status = 'late'
                    check_in = start + timedelta(minutes=rng.randint(20, 75))
                elif roll < 0.15:
                    status = 'half_day'
                    check_in = start + timedelta(minutes=5)
                    check_out = check_in + timedelta(hours=3)

                method = rng.choice(['qr', 'web', 'web'])
                record = Attendance(
                    employee=employee, date=day, shift=shift, check_in=check_in,
                    check_out=check_out, status=status,
                    check_in_method=method, check_out_method=method)
                services.apply_hours(record)
                record.save()

        self.stdout.write(self.style.SUCCESS(
            f'Done. {Employee.objects.count()} employees, {Attendance.objects.count()} attendance records, '
            f'{LeaveRequest.objects.count()} leave requests. '
            f'Demo logins use the password {DEMO_PASSWORD}.'))