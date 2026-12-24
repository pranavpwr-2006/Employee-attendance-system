from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth.models import AnonymousUser, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from . import report_services as rs
from . import services
from .attendance_forms import AttendanceForm
from .leave_forms import LeaveRequestForm
from .leave_services import LeaveError, cancel, decide, leave_balances, year_days
from .master_forms import EmployeeShiftForm, ShiftForm
from .models import (
    Attendance, AttendanceReport, Department, Employee, EmployeeShift, Holiday,
    LeaveRequest, LeaveType, Notification, Shift,
)
from .templatetags.attendance_tags import unread_notifications

PASSWORD = 'Test@12345'
FUTURE = date(2035, 3, 4)   # fixed far-future date, so leave tests never depend on today's date

STAFF_ONLY = [
    '/employees/', '/departments/', '/shifts/', '/shifts/assignments/', '/attendance/records/',
    '/attendance/kiosk/', '/attendance/qr/', '/leave/requests/', '/leave/types/',
    '/leave/holidays/', '/reports/', '/reports/saved/',
]
SHARED = ['/', '/attendance/', '/leave/', '/leave/calendar/', '/notifications/']


def aware(day, hour, minute=0):
    return timezone.make_aware(datetime(day.year, day.month, day.day, hour, minute))


def monday_two_weeks_ago():
    today = timezone.localdate()
    return today - timedelta(days=today.weekday() + 14)


class BaseTestCase(TestCase):
    @classmethod
    def make_employee(cls, username, employee_id):
        user = User.objects.create_user(
            username, password=PASSWORD, first_name=username.title(), last_name='Tester')
        employee = Employee.objects.create(
            user=user, employee_id=employee_id, department=cls.dept,
            phone='9876543210', hire_date=date(2025, 1, 1))
        EmployeeShift.objects.create(employee=employee, shift=cls.morning, start_date=date(2025, 1, 1))
        return employee

    @classmethod
    def setUpTestData(cls):
        cls.dept = Department.objects.create(name='Engineering', code='ENG')
        cls.morning = Shift.objects.create(
            name='Morning', start_time=time(9, 0), end_time=time(17, 0), break_duration=60)
        cls.night = Shift.objects.create(
            name='Night', start_time=time(22, 0), end_time=time(6, 0), break_duration=45)
        cls.casual = LeaveType.objects.create(name='Casual Leave', code='CL', days_per_year=12)
        cls.unpaid = LeaveType.objects.create(
            name='Unpaid Leave', code='UL', days_per_year=0, is_paid=False)
        cls.admin = User.objects.create_user('boss', password=PASSWORD, is_staff=True)
        cls.emp = cls.make_employee('rahul', 'EMP001')
        cls.emp2 = cls.make_employee('priya', 'EMP002')

    def login(self, user):
        self.client.force_login(user)


# ---------------------------------------------------------------- models and services

class ModelTests(BaseTestCase):
    def test_string_forms(self):
        self.assertEqual(str(self.emp), 'Rahul Tester (EMP001)')
        self.assertEqual(str(self.dept), 'Engineering')

    def test_leave_days_count_both_ends(self):
        leave = LeaveRequest(employee=self.emp, leave_type=self.casual,
                             start_date=FUTURE, end_date=FUTURE + timedelta(days=2))
        self.assertEqual(leave.get_days(), 3)


class AttendanceServiceTests(BaseTestCase):
    def test_scheduled_hours(self):
        self.assertEqual(services.scheduled_hours(self.morning), Decimal('7.00'))
        self.assertEqual(services.scheduled_hours(self.night), Decimal('7.25'))
        self.assertEqual(services.scheduled_hours(None), Decimal('8.00'))

    def test_overnight_detection(self):
        self.assertTrue(services.is_overnight(self.night))
        self.assertFalse(services.is_overnight(self.morning))
        self.assertFalse(services.is_overnight(None))

    def test_work_hours_and_overtime(self):
        day = timezone.localdate() - timedelta(days=3)
        att = Attendance(employee=self.emp, date=day, shift=self.morning,
                         check_in=aware(day, 9, 5), check_out=aware(day, 18, 10))
        services.apply_hours(att)
        self.assertEqual(att.work_hours, Decimal('8.08'))
        self.assertEqual(att.overtime_hours, Decimal('1.08'))

    def test_break_is_not_deducted_on_a_short_day(self):
        day = timezone.localdate() - timedelta(days=3)
        att = Attendance(employee=self.emp, date=day, shift=self.morning,
                         check_in=aware(day, 9), check_out=aware(day, 12))
        services.apply_hours(att)
        self.assertEqual(att.work_hours, Decimal('3.00'))
        self.assertEqual(att.overtime_hours, Decimal('0.00'))

    def test_overnight_shift_hours(self):
        day = timezone.localdate() - timedelta(days=3)
        att = Attendance(employee=self.emp, date=day, shift=self.night,
                         check_in=aware(day, 22), check_out=aware(day + timedelta(days=1), 6))
        services.apply_hours(att)
        self.assertEqual(att.work_hours, Decimal('7.25'))
        self.assertEqual(att.overtime_hours, Decimal('0.00'))

    def test_no_check_out_means_no_hours(self):
        day = timezone.localdate() - timedelta(days=3)
        att = Attendance(employee=self.emp, date=day, shift=self.morning, check_in=aware(day, 9))
        services.apply_hours(att)
        self.assertEqual(att.work_hours, Decimal('0.00'))

    def test_late_mark_after_the_grace_period(self):
        day = date(2026, 1, 5)
        self.assertEqual(services.status_for_check_in(self.morning, aware(day, 9, 15)), 'present')
        self.assertEqual(services.status_for_check_in(self.morning, aware(day, 9, 16)), 'late')
        self.assertEqual(services.status_for_check_in(None, aware(day, 23)), 'present')

    def test_shift_follows_assignment_dates(self):
        self.assertEqual(services.get_shift(self.emp, date(2026, 1, 5)), self.morning)
        self.assertIsNone(services.get_shift(self.emp, date(2024, 12, 31)))
        EmployeeShift.objects.filter(employee=self.emp).update(end_date=date(2025, 6, 30))
        self.assertIsNone(services.get_shift(self.emp, date(2025, 7, 1)))

    def test_location_is_cleaned(self):
        self.assertEqual(services.clean_location('18.52,73.85'), '18.52,73.85')
        self.assertEqual(services.clean_location('-33.9,151.2'), '-33.9,151.2')
        self.assertEqual(services.clean_location('abc'), '')
        self.assertEqual(services.clean_location('<script>alert(1)</script>'), '')
        self.assertEqual(services.clean_location(None), '')

    def test_check_in_then_check_out(self):
        att = services.check_in(self.emp, 'web', '18.52,73.85')
        self.assertIsNotNone(att.check_in)
        self.assertEqual(services.open_record(self.emp).pk, att.pk)

        with self.assertRaises(services.AttendanceError):
            services.check_in(self.emp)           # already checked in

        done = services.check_out(self.emp)
        self.assertIsNotNone(done.check_out)
        self.assertIsNone(services.open_record(self.emp))

        with self.assertRaises(services.AttendanceError):
            services.check_out(self.emp)          # not checked in any more
        with self.assertRaises(services.AttendanceError):
            services.check_in(self.emp)           # today's attendance is complete
        self.assertEqual(Notification.objects.filter(employee=self.emp).count(), 2)

    def test_check_out_without_check_in_fails(self):
        with self.assertRaises(services.AttendanceError):
            services.check_out(self.emp)

    def test_inactive_employee_cannot_check_in(self):
        self.emp.is_active = False
        self.emp.save()
        with self.assertRaises(services.AttendanceError):
            services.check_in(self.emp)


# ---------------------------------------------------------------- forms

class FormTests(BaseTestCase):
    def attendance_data(self, day, check_in, check_out):
        return {'employee': self.emp.pk, 'date': day.isoformat(), 'status': 'present', 'notes': '',
                'check_in': f'{day.isoformat()}T{check_in}', 'check_out': check_out}

    def test_manual_attendance_is_calculated(self):
        day = timezone.localdate() - timedelta(days=10)
        form = AttendanceForm(self.attendance_data(day, '09:05', f'{day.isoformat()}T18:10'))
        self.assertTrue(form.is_valid(), form.errors)
        att = form.save()
        self.assertEqual(att.work_hours, Decimal('8.08'))
        self.assertEqual(att.overtime_hours, Decimal('1.08'))
        self.assertEqual(att.shift, self.morning)
        self.assertEqual(att.check_in_method, 'manual')

    def test_attendance_rejects_bad_times(self):
        day = timezone.localdate() - timedelta(days=10)
        before = AttendanceForm(self.attendance_data(day, '10:00', f'{day.isoformat()}T09:00'))
        self.assertIn('check_out', before.errors)

        too_long = AttendanceForm(self.attendance_data(day, '02:00', f'{day.isoformat()}T19:30'))
        self.assertIn('check_out', too_long.errors)

        tomorrow = timezone.localdate() + timedelta(days=1)
        future = AttendanceForm(self.attendance_data(tomorrow, '10:00', ''))
        self.assertIn('check_in', future.errors)

    def test_shift_needs_different_start_and_end(self):
        form = ShiftForm({'name': 'X', 'start_time': '09:00', 'end_time': '09:00',
                          'break_duration': 0, 'is_active': 'on'})
        self.assertIn('end_time', form.errors)
        ok = ShiftForm({'name': 'X', 'start_time': '09:00', 'end_time': '17:00',
                        'break_duration': 30, 'is_active': 'on'})
        self.assertTrue(ok.is_valid(), ok.errors)

    def assignment_data(self, start):
        return {'employee': self.emp.pk, 'shift': self.night.pk,
                'start_date': start, 'end_date': '', 'is_active': 'on'}

    def test_new_ongoing_shift_closes_the_previous_one(self):
        form = EmployeeShiftForm(self.assignment_data('2026-03-01'))
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        old = EmployeeShift.objects.get(employee=self.emp, shift=self.morning)
        self.assertEqual(old.end_date, date(2026, 2, 28))
        self.assertFalse(old.is_active)

    def test_shift_assignment_cannot_start_before_an_existing_one(self):
        form = EmployeeShiftForm(self.assignment_data('2024-06-01'))
        self.assertIn('start_date', form.errors)

    def test_shift_assignment_dates_must_be_in_order(self):
        data = self.assignment_data('2026-03-10')
        data['end_date'] = '2026-03-01'
        self.assertIn('end_date', EmployeeShiftForm(data).errors)


class LeaveFormTests(BaseTestCase):
    def data(self, start, end, leave_type=None):
        return {'leave_type': (leave_type or self.casual).pk, 'reason': 'Family function',
                'start_date': start.isoformat(), 'end_date': end.isoformat()}

    def test_valid_request_is_saved_as_pending(self):
        form = LeaveRequestForm(self.data(FUTURE, FUTURE + timedelta(days=1)), employee=self.emp)
        self.assertTrue(form.is_valid(), form.errors)
        leave = form.save()
        self.assertEqual(leave.status, 'pending')
        self.assertEqual(leave.employee, self.emp)

    def test_cannot_exceed_the_yearly_limit(self):
        form = LeaveRequestForm(self.data(FUTURE, FUTURE + timedelta(days=12)), employee=self.emp)
        self.assertFalse(form.is_valid())
        self.assertIn('only 12 remain', str(form.non_field_errors()))

    def test_pending_days_count_against_the_limit(self):
        LeaveRequest.objects.create(
            employee=self.emp, leave_type=self.casual, reason='x', status='pending',
            start_date=FUTURE + timedelta(days=30), end_date=FUTURE + timedelta(days=32))
        form = LeaveRequestForm(self.data(FUTURE, FUTURE + timedelta(days=9)), employee=self.emp)
        self.assertFalse(form.is_valid())      # 10 days asked, 9 remain

    def test_overlapping_leave_is_rejected(self):
        LeaveRequest.objects.create(
            employee=self.emp, leave_type=self.casual, reason='x', status='approved',
            start_date=FUTURE + timedelta(days=6), end_date=FUTURE + timedelta(days=8))
        form = LeaveRequestForm(
            self.data(FUTURE + timedelta(days=7), FUTURE + timedelta(days=9)), employee=self.emp)
        self.assertFalse(form.is_valid())
        self.assertIn('overlaps', str(form.non_field_errors()))

    def test_unlimited_type_has_a_length_cap(self):
        form = LeaveRequestForm(
            self.data(FUTURE, FUTURE + timedelta(days=90), self.unpaid), employee=self.emp)
        self.assertIn('end_date', form.errors)

    def test_dates_must_make_sense(self):
        backwards = LeaveRequestForm(self.data(FUTURE + timedelta(days=3), FUTURE), employee=self.emp)
        self.assertIn('end_date', backwards.errors)
        old = timezone.localdate() - timedelta(days=100)
        past = LeaveRequestForm(self.data(old, old), employee=self.emp)
        self.assertIn('start_date', past.errors)


# ---------------------------------------------------------------- leave services

class LeaveServiceTests(BaseTestCase):
    def make_leave(self, status='pending', start=FUTURE, days=3):
        return LeaveRequest.objects.create(
            employee=self.emp, leave_type=self.casual, reason='Trip', status=status,
            start_date=start, end_date=start + timedelta(days=days - 1))

    def test_days_inside_a_year(self):
        self.assertEqual(year_days(date(2026, 12, 30), date(2027, 1, 2), 2026), 2)
        self.assertEqual(year_days(date(2026, 12, 30), date(2027, 1, 2), 2027), 2)
        self.assertEqual(year_days(date(2026, 5, 1), date(2026, 5, 3), 2030), 0)

    def test_balances(self):
        self.make_leave('approved', FUTURE, 2)
        self.make_leave('pending', FUTURE + timedelta(days=10), 1)
        rows = {row['type'].code: row for row in leave_balances(self.emp, 2035)}
        casual = rows['CL']
        self.assertEqual((casual['allowed'], casual['used'], casual['pending'], casual['remaining']),
                         (12, 2, 1, 9))
        self.assertTrue(rows['UL']['unlimited'])
        self.assertIsNone(rows['UL']['remaining'])

    def test_approval_marks_attendance_and_notifies(self):
        leave = self.make_leave()
        decide(leave, self.admin, True)
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'approved')
        self.assertEqual(leave.approver, self.admin)
        self.assertIsNotNone(leave.approved_at)
        self.assertEqual(Attendance.objects.filter(employee=self.emp, status='leave').count(), 3)
        self.assertTrue(Notification.objects.filter(employee=self.emp, type='leave_approved').exists())
        with self.assertRaises(LeaveError):
            decide(leave, self.admin, True)

    def test_approval_keeps_days_with_a_real_check_in(self):
        Attendance.objects.create(employee=self.emp, date=FUTURE, status='present',
                                  check_in=aware(FUTURE, 9))
        decide(self.make_leave(), self.admin, True)
        self.assertEqual(Attendance.objects.get(employee=self.emp, date=FUTURE).status, 'present')

    def test_rejection(self):
        leave = self.make_leave()
        decide(leave, self.admin, False)
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'rejected')
        self.assertIsNotNone(leave.rejected_at)
        self.assertFalse(Attendance.objects.filter(employee=self.emp, status='leave').exists())
        self.assertTrue(Notification.objects.filter(employee=self.emp, type='leave_rejected').exists())

    def test_cancelling_a_future_approved_leave_clears_attendance(self):
        leave = self.make_leave()
        decide(leave, self.admin, True)
        cancel(leave)
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'cancelled')
        self.assertFalse(Attendance.objects.filter(employee=self.emp, status='leave').exists())

    def test_pending_leave_can_be_cancelled(self):
        leave = self.make_leave()
        cancel(leave)
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'cancelled')

    def test_leave_that_has_started_cannot_be_cancelled(self):
        today = timezone.localdate()
        leave = self.make_leave('approved', today - timedelta(days=2), 4)
        with self.assertRaises(LeaveError):
            cancel(leave)
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'approved')


# ---------------------------------------------------------------- reports

class ReportServiceTests(BaseTestCase):
    def make_week(self):
        monday = monday_two_weeks_ago()
        Attendance.objects.create(
            employee=self.emp, date=monday, shift=self.morning, status='present',
            check_in=aware(monday, 9), check_out=aware(monday, 17), work_hours=Decimal('8.00'))
        tuesday = monday + timedelta(days=1)
        Attendance.objects.create(
            employee=self.emp, date=tuesday, shift=self.morning, status='late',
            check_in=aware(tuesday, 9, 40), check_out=aware(tuesday, 17), work_hours=Decimal('7.50'))
        Attendance.objects.create(
            employee=self.emp, date=monday + timedelta(days=3), status='leave')
        return monday, monday + timedelta(days=4)

    def test_period_parsing(self):
        self.assertEqual(rs.parse_period({'type': 'weekly', 'date': '2026-01-07'}),
                         ('weekly', date(2026, 1, 5), date(2026, 1, 11)))
        self.assertEqual(rs.parse_period({'type': 'monthly', 'month': '2026-02'}),
                         ('monthly', date(2026, 2, 1), date(2026, 2, 28)))
        self.assertEqual(rs.parse_period({'type': 'daily', 'date': '2026-03-05'}),
                         ('daily', date(2026, 3, 5), date(2026, 3, 5)))
        self.assertEqual(
            rs.parse_period({'type': 'custom', 'date_from': '2026-03-10', 'date_to': '2026-03-01'}),
            ('custom', date(2026, 3, 1), date(2026, 3, 10)))

    def test_bad_input_falls_back_safely(self):
        today = timezone.localdate()
        self.assertEqual(rs.parse_period({'type': 'nonsense'})[0], 'monthly')
        self.assertEqual(rs.parse_period({'type': 'monthly', 'month': 'abc'})[1], today.replace(day=1))
        self.assertEqual(rs.parse_period({'type': 'monthly', 'month': '2026-13'})[1], today.replace(day=1))
        rtype, start, end = rs.parse_period(
            {'type': 'custom', 'date_from': '2020-01-01', 'date_to': '2026-01-01'})
        self.assertEqual(end, start + timedelta(days=365))

    def test_summary_counts(self):
        monday, friday = self.make_week()
        row = rs.summary_rows(monday, friday, [self.emp])[0]
        self.assertEqual(row['working_days'], 5)
        self.assertEqual((row['present'], row['late'], row['half_day']), (1, 1, 0))
        self.assertEqual((row['absent'], row['leave']), (2, 1))
        self.assertEqual(row['hours'], Decimal('15.50'))
        self.assertEqual(row['rate'], 50.0)

    def test_holiday_is_not_a_working_day(self):
        monday, friday = self.make_week()
        Holiday.objects.create(name='Company day', date=friday)
        row = rs.summary_rows(monday, friday, [self.emp])[0]
        self.assertEqual(row['working_days'], 4)
        self.assertEqual(row['absent'], 1)
        self.assertEqual(row['rate'], 66.7)

    def test_employee_is_not_counted_before_the_hire_date(self):
        monday, friday = self.make_week()
        self.emp2.hire_date = friday
        row = rs.summary_rows(monday, friday, [self.emp2])[0]
        self.assertEqual(row['working_days'], 1)

    def test_totals(self):
        monday, friday = self.make_week()
        totals = rs.summary_totals(rs.summary_rows(monday, friday, [self.emp, self.emp2]))
        self.assertEqual(totals['employees'], 2)
        self.assertEqual(totals['present'], 1)
        self.assertEqual(totals['hours'], Decimal('15.50'))

    def test_daily_statuses(self):
        monday, _ = self.make_week()
        by_name = {row['name']: row for row in rs.daily_rows(monday, [self.emp, self.emp2])}
        self.assertEqual(by_name['Rahul Tester']['status'], 'present')
        self.assertEqual(by_name['Priya Tester']['status'], 'absent')

        saturday = monday + timedelta(days=5)
        self.assertEqual(rs.daily_rows(saturday, [self.emp])[0]['status'], 'weekend')

        Holiday.objects.create(name='Company day', date=monday + timedelta(days=2))
        wednesday = monday + timedelta(days=2)
        self.assertEqual(rs.daily_rows(wednesday, [self.emp])[0]['status'], 'holiday')

    def test_daily_report_skips_people_not_yet_hired(self):
        monday, _ = self.make_week()
        self.emp2.hire_date = monday + timedelta(days=1)
        self.assertEqual(rs.daily_rows(monday, [self.emp2]), [])

    def test_employee_filters(self):
        self.assertEqual(rs.filter_employees(q='rahul').count(), 1)
        self.assertEqual(rs.filter_employees(department_id=str(self.dept.pk)).count(), 2)
        self.assertEqual(rs.filter_employees(department_id='abc').count(), 2)
        self.emp2.is_active = False
        self.emp2.save()
        self.assertEqual(rs.filter_employees().count(), 1)

    def test_export_table(self):
        monday, friday = self.make_week()
        headers, body, total = rs.export_table(rs.build_report('weekly', monday, friday))
        self.assertEqual(len(body), 2)
        self.assertEqual(total[1], 'Total')
        self.assertEqual(len(headers), len(body[0]))

    def test_next_holiday(self):
        Holiday.objects.create(name='Christmas', date=date(2020, 12, 25), is_annual=True)
        self.assertEqual(rs.next_holiday(date(2026, 12, 24))['date'], date(2026, 12, 25))
        Holiday.objects.all().delete()
        Holiday.objects.create(name='Old one-off', date=date(2020, 1, 1))
        self.assertIsNone(rs.next_holiday(date(2026, 12, 24)))


# ---------------------------------------------------------------- pages

class AccessTests(BaseTestCase):
    def test_anonymous_users_are_sent_to_login(self):
        for url in STAFF_ONLY + SHARED:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn('/login/', response.url)

    def test_login_and_logout(self):
        wrong = self.client.post(reverse('login'), {'username': 'rahul', 'password': 'nope'})
        self.assertEqual(wrong.status_code, 200)
        self.assertContains(wrong, 'Wrong username or password')

        response = self.client.post(
            reverse('login'), {'username': 'rahul', 'password': PASSWORD})
        self.assertRedirects(response, reverse('dashboard'))

        self.client.post(reverse('logout'))
        self.assertEqual(self.client.get('/').status_code, 302)

    def test_employees_cannot_open_staff_pages(self):
        self.login(self.emp.user)
        for url in STAFF_ONLY:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_staff_can_open_every_page(self):
        self.login(self.admin)
        for url in STAFF_ONLY + SHARED:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_employees_can_open_shared_pages(self):
        self.login(self.emp.user)
        for url in SHARED:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_dashboards(self):
        self.login(self.admin)
        self.assertContains(self.client.get('/'), 'trendChart')
        self.login(self.emp.user)
        self.assertContains(self.client.get('/'), 'Leave balance')


class EmployeePageTests(BaseTestCase):
    def form_data(self, **extra):
        data = {
            'username': 'newhire', 'password': 'Strong@Pass123', 'first_name': 'New', 'last_name': 'Hire',
            'email': '', 'employee_id': 'EMP900', 'department': self.dept.pk, 'phone': '9000000000',
            'address': '', 'hire_date': '2026-01-05', 'is_active': 'on',
        }
        data.update(extra)
        return data

    def test_create_edit_and_delete(self):
        self.login(self.admin)
        response = self.client.post(reverse('employee_add'), self.form_data())
        employee = Employee.objects.get(employee_id='EMP900')
        self.assertRedirects(response, reverse('employee_detail', args=[employee.pk]))
        self.assertTrue(employee.user.check_password('Strong@Pass123'))

        self.client.post(reverse('employee_edit', args=[employee.pk]),
                         self.form_data(phone='9111111111', password=''))
        employee.refresh_from_db()
        employee.user.refresh_from_db()
        self.assertEqual(employee.phone, '9111111111')
        self.assertTrue(employee.user.check_password('Strong@Pass123'))   # blank keeps the password

        self.client.post(reverse('employee_delete', args=[employee.pk]))
        self.assertFalse(User.objects.filter(username='newhire').exists())
        self.assertFalse(Employee.objects.filter(employee_id='EMP900').exists())

    def test_duplicate_username_is_refused(self):
        self.login(self.admin)
        response = self.client.post(
            reverse('employee_add'), self.form_data(username='rahul', employee_id='EMP901'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Employee.objects.filter(employee_id='EMP901').exists())

    def test_weak_password_is_refused(self):
        self.login(self.admin)
        response = self.client.post(reverse('employee_add'), self.form_data(password='12345678'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Employee.objects.filter(employee_id='EMP900').exists())

    def test_employees_cannot_change_employees(self):
        self.login(self.emp.user)
        self.assertEqual(self.client.get(reverse('employee_add')).status_code, 403)
        self.assertEqual(self.client.post(reverse('employee_delete', args=[self.emp2.pk])).status_code, 403)
        self.assertTrue(Employee.objects.filter(pk=self.emp2.pk).exists())

    def test_search(self):
        self.login(self.admin)
        response = self.client.get('/employees/?q=rahul')
        self.assertContains(response, 'EMP001')
        self.assertNotContains(response, 'EMP002')

    def test_deleting_a_department_keeps_its_employees(self):
        self.login(self.admin)
        self.client.post(reverse('department_delete', args=[self.dept.pk]))
        self.emp.refresh_from_db()
        self.assertIsNone(self.emp.department)


class AttendancePageTests(BaseTestCase):
    def test_check_in_and_check_out_buttons(self):
        self.login(self.emp.user)
        response = self.client.post(reverse('check_in'), {'location': '18.52,73.85'})
        self.assertRedirects(response, reverse('my_attendance'))
        record = Attendance.objects.get(employee=self.emp, date=timezone.localdate())
        self.assertEqual(record.check_in_location, '18.52,73.85')
        self.assertEqual(record.check_in_method, 'web')

        self.client.post(reverse('check_out'), {'location': ''})
        record.refresh_from_db()
        self.assertIsNotNone(record.check_out)

    def test_account_without_profile_cannot_check_in(self):
        self.login(self.admin)
        self.client.post(reverse('check_in'))
        self.assertEqual(Attendance.objects.count(), 0)

    def test_kiosk_toggles_check_in_and_out(self):
        self.emp.qr_code = 'ATT-TEST-1'
        self.emp.save()
        self.login(self.admin)
        first = self.client.post(reverse('kiosk_scan'), {'code': 'ATT-TEST-1'})
        self.assertTrue(first.json()['ok'])
        self.assertIn('checked in', first.json()['message'])
        second = self.client.post(reverse('kiosk_scan'), {'code': 'ATT-TEST-1'})
        self.assertIn('checked out', second.json()['message'])
        unknown = self.client.post(reverse('kiosk_scan'), {'code': 'nothing'})
        self.assertEqual(unknown.status_code, 404)
        self.assertFalse(unknown.json()['ok'])

    def test_kiosk_is_staff_only(self):
        self.login(self.emp.user)
        self.assertEqual(self.client.post(reverse('kiosk_scan'), {'code': 'x'}).status_code, 403)

    def test_qr_images(self):
        self.login(self.emp.user)
        own = self.client.get(reverse('qr_image', args=[self.emp.pk]))
        self.assertEqual(own['Content-Type'], 'image/png')
        self.assertTrue(own.content.startswith(b'\x89PNG'))
        self.assertEqual(self.client.get(reverse('qr_image', args=[self.emp2.pk])).status_code, 403)
        self.login(self.admin)
        self.assertEqual(self.client.get(reverse('qr_image', args=[self.emp2.pk])).status_code, 200)

    def test_record_can_be_deleted_by_staff(self):
        record = Attendance.objects.create(
            employee=self.emp, date=timezone.localdate() - timedelta(days=5), status='present')
        self.login(self.admin)
        self.client.post(reverse('attendance_delete', args=[record.pk]))
        self.assertFalse(Attendance.objects.filter(pk=record.pk).exists())


class LeavePageTests(BaseTestCase):
    def apply(self):
        return self.client.post(reverse('leave_apply'), {
            'leave_type': self.casual.pk, 'reason': 'Family function',
            'start_date': '2035-03-05', 'end_date': '2035-03-06'})

    def test_apply_approve_and_cancel(self):
        self.login(self.emp.user)
        self.assertRedirects(self.apply(), reverse('my_leave'))
        leave = LeaveRequest.objects.get(employee=self.emp)
        self.assertEqual(leave.status, 'pending')

        self.assertEqual(self.client.post(reverse('leave_approve', args=[leave.pk])).status_code, 403)

        self.login(self.admin)
        self.client.post(reverse('leave_approve', args=[leave.pk]))
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'approved')

        self.login(self.emp.user)
        self.client.post(reverse('leave_cancel', args=[leave.pk]))
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'cancelled')

    def test_cannot_cancel_someone_elses_leave(self):
        leave = LeaveRequest.objects.create(
            employee=self.emp2, leave_type=self.casual, reason='x', status='pending',
            start_date=FUTURE, end_date=FUTURE)
        self.login(self.emp.user)
        self.assertEqual(self.client.post(reverse('leave_cancel', args=[leave.pk])).status_code, 404)

    def test_rejecting(self):
        leave = LeaveRequest.objects.create(
            employee=self.emp, leave_type=self.casual, reason='x', status='pending',
            start_date=FUTURE, end_date=FUTURE)
        self.login(self.admin)
        self.client.post(reverse('leave_reject', args=[leave.pk]))
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'rejected')

    def test_leave_types_and_holidays_can_be_managed(self):
        self.login(self.admin)
        self.client.post(reverse('leave_type_add'), {
            'name': 'Study Leave', 'code': 'st', 'days_per_year': 5, 'is_paid': 'on'})
        self.assertTrue(LeaveType.objects.filter(code='ST').exists())      # code is upper-cased
        self.client.post(reverse('holiday_add'), {
            'name': 'Founders Day', 'date': '2026-06-01', 'description': '', 'is_annual': 'on'})
        self.assertTrue(Holiday.objects.filter(name='Founders Day').exists())


class ReportPageTests(BaseTestCase):
    def test_report_pages_open(self):
        self.login(self.admin)
        for query in ['type=daily', 'type=weekly', 'type=monthly&month=2026-01',
                      'type=custom&date_from=2026-01-01&date_to=2026-01-31',
                      'type=zzz&date=abc&department=abc']:
            with self.subTest(query=query):
                self.assertEqual(self.client.get(f'/reports/?{query}').status_code, 200)

    def test_exports(self):
        self.login(self.admin)
        excel = self.client.get('/reports/export/excel/?type=monthly&month=2026-01')
        self.assertEqual(excel.status_code, 200)
        self.assertTrue(excel['Content-Type'].startswith('application/vnd.openxmlformats'))
        self.assertTrue(excel.content.startswith(b'PK'))
        pdf = self.client.get('/reports/export/pdf/?type=daily')
        self.assertEqual(pdf['Content-Type'], 'application/pdf')
        self.assertTrue(pdf.content.startswith(b'%PDF'))

    def test_save_and_delete_snapshot(self):
        self.login(self.admin)
        self.client.post(reverse('report_save'), {'type': 'monthly', 'month': '2026-01'})
        self.assertEqual(AttendanceReport.objects.count(), 2)
        self.assertEqual(self.client.get(reverse('report_saved')).status_code, 200)
        self.client.post(reverse('report_saved_delete'), {
            'report_type': 'monthly', 'start_date': '2026-01-01', 'end_date': '2026-01-31'})
        self.assertEqual(AttendanceReport.objects.count(), 0)


class NotificationTests(BaseTestCase):
    def test_badge_and_mark_as_read(self):
        Notification.objects.create(employee=self.emp, type='check_in', message='Checked in.')
        Notification.objects.create(employee=self.emp, type='check_out', message='Checked out.')
        self.assertEqual(unread_notifications(self.emp.user), 2)
        self.assertEqual(unread_notifications(AnonymousUser()), 0)

        self.login(self.emp.user)
        self.client.post(reverse('notification_read'))
        self.assertEqual(unread_notifications(self.emp.user), 0)
        self.assertEqual(self.client.get(reverse('notification_list')).status_code, 200)

    def test_people_only_see_their_own(self):
        Notification.objects.create(employee=self.emp2, type='check_in', message='Secret message')
        self.login(self.emp.user)
        self.assertNotContains(self.client.get(reverse('notification_list')), 'Secret message')