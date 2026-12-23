import io
from datetime import date

import qrcode
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView
import secrets

from . import services
from .attendance_forms import AttendanceForm
from .crud import CrudDeleteMixin, CrudFormMixin
from .mixins import StaffRequiredMixin
from .models import Attendance, Department, Employee


def ensure_qr_code(employee):
    """Give the employee a unique QR code value the first time it is needed."""
    if not employee.qr_code:
        employee.qr_code = f'ATT-{employee.employee_id}-{secrets.token_hex(4)}'
        employee.save(update_fields=['qr_code'])
    return employee.qr_code


def parse_month(value):
    today = timezone.localdate()
    try:
        year, month = map(int, value.split('-'))
        date(year, month, 1)
    except (ValueError, AttributeError):
        return today.year, today.month
    return year, month


def safe_date(value):
    try:
        return parse_date(value or '')
    except ValueError:
        return None


# ---------- Employee: my attendance, check in / out ----------

class MyAttendanceView(LoginRequiredMixin, TemplateView):
    template_name = 'attendance/my_attendance.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        employee = services.get_employee(self.request.user)
        today = timezone.localdate()
        context.update({'employee': employee, 'today': today})
        if employee is None:
            return context

        year, month = parse_month(self.request.GET.get('month'))
        records = employee.attendances.select_related('shift').filter(
            date__year=year, date__month=month).order_by('-date')
        context.update({
            'records': records,
            'month_value': f'{year}-{month:02d}',
            'summary': records.aggregate(
                present=Count('id', filter=Q(status='present')),
                late=Count('id', filter=Q(status='late')),
                half_day=Count('id', filter=Q(status='half_day')),
                absent=Count('id', filter=Q(status='absent')),
                leave=Count('id', filter=Q(status='leave')),
                hours=Sum('work_hours'),
                overtime=Sum('overtime_hours'),
            ),
            'open_record': services.open_record(employee),
            'today_record': employee.attendances.filter(date=today).first(),
            'shift': services.get_shift(employee, today),
        })
        return context


class _PunchView(LoginRequiredMixin, View):
    """Shared code for the check-in and check-out buttons."""
    action = None
    done_message = ''

    def post(self, request):
        employee = services.get_employee(request.user)
        if employee is None:
            messages.error(request, 'Your account has no employee profile.')
            return redirect('my_attendance')
        location = services.clean_location(request.POST.get('location'))
        try:
            att = self.action(employee, 'web', location)
        except services.AttendanceError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, self.done_message.format(att=att, time=services.fmt_time(
                att.check_out or att.check_in)))
        return redirect('my_attendance')


class CheckInView(_PunchView):
    action = staticmethod(services.check_in)
    done_message = 'Checked in at {time}.'


class CheckOutView(_PunchView):
    action = staticmethod(services.check_out)
    done_message = 'Checked out at {time}. Worked {att.work_hours} hours.'


# ---------- QR codes ----------

class QrImageView(LoginRequiredMixin, View):
    """PNG of an employee's QR code. Staff, or the employee themselves."""

    def get(self, request, pk):
        employee = get_object_or_404(Employee, pk=pk)
        if not (request.user.is_staff or employee.user_id == request.user.id):
            raise PermissionDenied
        image = qrcode.make(ensure_qr_code(employee), box_size=8, border=2)
        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        return HttpResponse(buffer.getvalue(), content_type='image/png')


class QrBadgesView(StaffRequiredMixin, TemplateView):
    template_name = 'attendance/qr_badges.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        employees = list(
            Employee.objects.filter(is_active=True)
            .select_related('user', 'department').order_by('employee_id'))
        for employee in employees:
            ensure_qr_code(employee)
        context['employees'] = employees
        return context


class KioskView(StaffRequiredMixin, TemplateView):
    """Scanner page: reads QR codes with the webcam."""
    template_name = 'attendance/kiosk.html'


class KioskScanView(StaffRequiredMixin, View):
    """Receives a scanned code and toggles check-in / check-out."""

    def post(self, request):
        code = request.POST.get('code', '').strip()
        employee = Employee.objects.select_related('user').filter(qr_code=code).first() if code else None
        if employee is None:
            return JsonResponse({'ok': False, 'message': 'Unknown QR code.'}, status=404)

        name = employee.user.get_full_name() or employee.user.username
        try:
            if services.open_record(employee):
                att = services.check_out(employee, 'qr')
                message = f'{name} checked out at {services.fmt_time(att.check_out)} ({att.work_hours} h).'
            else:
                att = services.check_in(employee, 'qr')
                late = ' (late)' if att.status == 'late' else ''
                message = f'{name} checked in at {services.fmt_time(att.check_in)}{late}.'
        except services.AttendanceError as error:
            return JsonResponse({'ok': False, 'message': str(error)}, status=400)
        return JsonResponse({'ok': True, 'message': message})


# ---------- Staff: all records ----------

class AttendanceListView(StaffRequiredMixin, ListView):
    template_name = 'attendance/attendance_list.html'
    context_object_name = 'records'
    paginate_by = 20

    def get_queryset(self):
        params = self.request.GET
        qs = Attendance.objects.select_related('employee__user', 'employee__department', 'shift')

        q = params.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(employee__employee_id__icontains=q)
                | Q(employee__user__first_name__icontains=q)
                | Q(employee__user__last_name__icontains=q)
            )
        if params.get('department', '').isdigit():
            qs = qs.filter(employee__department_id=params['department'])
        if params.get('status') in dict(Attendance.ATTENDANCE_STATUS):
            qs = qs.filter(status=params['status'])
        date_from = safe_date(params.get('date_from'))
        date_to = safe_date(params.get('date_to'))
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        return qs.order_by('-date', 'employee__employee_id')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop('page', None)
        stats = Attendance.objects.filter(date=timezone.localdate()).aggregate(
            checked_in=Count('id', filter=Q(check_in__isnull=False)),
            late=Count('id', filter=Q(status='late')),
            leave=Count('id', filter=Q(status='leave')),
        )
        stats['total'] = Employee.objects.filter(is_active=True).count()
        context.update({
            'stats': stats,
            'departments': Department.objects.order_by('name'),
            'statuses': Attendance.ATTENDANCE_STATUS,
            'f': self.request.GET,
            'querystring': params.urlencode(),
        })
        return context


class AttendanceCreateView(CrudFormMixin, CreateView):
    model = Attendance
    form_class = AttendanceForm
    title = 'Add attendance record'
    success_url_name = 'attendance_list'
    success_message = 'Attendance record saved.'


class AttendanceUpdateView(CrudFormMixin, UpdateView):
    model = Attendance
    form_class = AttendanceForm
    title = 'Edit attendance record'
    success_url_name = 'attendance_list'
    success_message = 'Attendance record updated.'


class AttendanceDeleteView(CrudDeleteMixin, DeleteView):
    model = Attendance
    success_url_name = 'attendance_list'
    warning = 'Only this day\'s record is removed.'

    def get_label(self):
        record = self.object
        return f'the attendance of {record.employee} on {record.date:%d-%m-%Y}'