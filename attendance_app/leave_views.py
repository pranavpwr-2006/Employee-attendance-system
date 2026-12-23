import calendar
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

from . import leave_services as ls
from .attendance_views import parse_month
from .crud import CrudDeleteMixin, CrudFormMixin
from .leave_forms import HolidayForm, LeaveRequestForm, LeaveTypeForm
from .mixins import StaffRequiredMixin
from .models import Holiday, LeaveRequest, LeaveType
from .services import get_employee


# ---------- Employee: my leave ----------

class MyLeaveView(LoginRequiredMixin, TemplateView):
    template_name = 'attendance/my_leave.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        employee = get_employee(self.request.user)
        today = timezone.localdate()
        year = today.year
        raw = self.request.GET.get('year', '')
        if raw.isdigit() and 2000 <= int(raw) <= 2100:
            year = int(raw)
        context.update({'employee': employee, 'today': today, 'year': year})
        if employee:
            context['balances'] = ls.leave_balances(employee, year)
            context['leaves'] = (
                employee.leave_requests.select_related('leave_type', 'approver')
                .order_by('-created_at')[:50])
        return context


class LeaveApplyView(LoginRequiredMixin, CreateView):
    model = LeaveRequest
    form_class = LeaveRequestForm
    template_name = 'attendance/crud_form.html'
    success_url = reverse_lazy('my_leave')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            self.employee = get_employee(request.user)
            if self.employee is None:
                messages.error(request, 'Your account has no employee profile, so you cannot apply for leave.')
                return redirect('my_leave')
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['employee'] = self.employee
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Apply for leave'
        context['cancel_url'] = reverse('my_leave')
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Your leave request was submitted and is waiting for approval.')
        return response


class LeaveCancelView(LoginRequiredMixin, View):
    def post(self, request, pk):
        leave = get_object_or_404(LeaveRequest, pk=pk, employee__user=request.user)
        try:
            ls.cancel(leave)
        except ls.LeaveError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, 'Your leave request was cancelled.')
        return redirect('my_leave')


# ---------- Staff: review requests ----------

class LeaveRequestListView(StaffRequiredMixin, ListView):
    template_name = 'attendance/leave_requests.html'
    context_object_name = 'leaves'
    paginate_by = 20

    def get_status(self):
        status = self.request.GET.get('status', 'pending')
        if status != 'all' and status not in dict(LeaveRequest.STATUS_CHOICES):
            status = 'pending'
        return status

    def get_queryset(self):
        qs = LeaveRequest.objects.select_related(
            'employee__user', 'leave_type', 'approver').order_by('-created_at')
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(employee__employee_id__icontains=q)
                | Q(employee__user__first_name__icontains=q)
                | Q(employee__user__last_name__icontains=q)
            )
        status = self.get_status()
        if status != 'all':
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop('page', None)
        context.update({
            'q': self.request.GET.get('q', ''),
            'status': self.get_status(),
            'statuses': LeaveRequest.STATUS_CHOICES,
            'pending_count': LeaveRequest.objects.filter(status='pending').count(),
            'querystring': params.urlencode(),
        })
        return context


class LeaveDecideView(StaffRequiredMixin, View):
    approve = None   # set in the URL: True to approve, False to reject

    def post(self, request, pk):
        leave = get_object_or_404(
            LeaveRequest.objects.select_related('employee__user', 'leave_type'), pk=pk)
        try:
            ls.decide(leave, request.user, self.approve)
        except ls.LeaveError as error:
            messages.error(request, str(error))
        else:
            word = 'approved' if self.approve else 'rejected'
            messages.success(request, f'Leave request of {leave.employee} was {word}.')
        return redirect('leave_requests')


# ---------- Calendar ----------

class LeaveCalendarView(LoginRequiredMixin, TemplateView):
    template_name = 'attendance/leave_calendar.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        year, month = parse_month(self.request.GET.get('month'))
        first = date(year, month, 1)
        last = date(year, month, calendar.monthrange(year, month)[1])
        weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(year, month)
        grid_start, grid_end = weeks[0][0], weeks[-1][-1]
        is_staff = self.request.user.is_staff

        leaves = LeaveRequest.objects.filter(
            status__in=['approved', 'pending'],
            start_date__lte=grid_end, end_date__gte=grid_start,
        ).select_related('employee__user', 'leave_type')
        if not is_staff:
            leaves = leaves.filter(employee__user=self.request.user)

        by_day = {}
        for leave in leaves:
            if is_staff:
                person = leave.employee.user.get_full_name() or leave.employee.user.username
                label = f'{person} · {leave.leave_type.code}'
            else:
                label = leave.leave_type.name
            day = max(leave.start_date, grid_start)
            stop = min(leave.end_date, grid_end)
            while day <= stop:
                by_day.setdefault(day, []).append({'label': label, 'status': leave.status})
                day += timedelta(days=1)

        holidays = {}
        for holiday in Holiday.objects.filter(Q(is_annual=True) | Q(date__range=(grid_start, grid_end))):
            candidates = [holiday.date]
            if holiday.is_annual:
                candidates = []
                for y in sorted({grid_start.year, grid_end.year}):
                    try:
                        candidates.append(date(y, holiday.date.month, holiday.date.day))
                    except ValueError:      # 29 February in a non-leap year
                        continue
            for when in candidates:
                if grid_start <= when <= grid_end:
                    holidays.setdefault(when, []).append(holiday.name)

        rows = []
        for week in weeks:
            row = []
            for day in week:
                items = by_day.get(day, [])
                row.append({
                    'date': day,
                    'in_month': day.month == month,
                    'today': day == today,
                    'holidays': holidays.get(day, []),
                    'leaves': items[:4],
                    'more': max(len(items) - 4, 0),
                })
            rows.append(row)

        context.update({
            'weeks': rows,
            'month_label': first.strftime('%B %Y'),
            'month_value': first.strftime('%Y-%m'),
            'prev_month': (first - timedelta(days=1)).strftime('%Y-%m'),
            'next_month': (last + timedelta(days=1)).strftime('%Y-%m'),
        })
        return context


# ---------- Staff: leave types ----------

class LeaveTypeListView(StaffRequiredMixin, ListView):
    template_name = 'attendance/leave_type_list.html'
    context_object_name = 'leave_types'

    def get_queryset(self):
        return LeaveType.objects.annotate(request_count=Count('leaverequest')).order_by('name')


class LeaveTypeCreateView(CrudFormMixin, CreateView):
    model = LeaveType
    form_class = LeaveTypeForm
    title = 'Add leave type'
    success_url_name = 'leave_type_list'
    success_message = 'Leave type created.'


class LeaveTypeUpdateView(CrudFormMixin, UpdateView):
    model = LeaveType
    form_class = LeaveTypeForm
    title = 'Edit leave type'
    success_url_name = 'leave_type_list'
    success_message = 'Leave type updated.'


class LeaveTypeDeleteView(CrudDeleteMixin, DeleteView):
    model = LeaveType
    success_url_name = 'leave_type_list'
    warning = 'All leave requests of this type are deleted too.'


# ---------- Staff: holidays ----------

class HolidayListView(StaffRequiredMixin, ListView):
    template_name = 'attendance/holiday_list.html'
    context_object_name = 'holidays'

    def get_year(self):
        raw = self.request.GET.get('year', '')
        if raw.isdigit() and 2000 <= int(raw) <= 2100:
            return int(raw)
        return timezone.localdate().year

    def get_queryset(self):
        year = self.get_year()
        return Holiday.objects.filter(Q(date__year=year) | Q(is_annual=True)).order_by('date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['year'] = self.get_year()
        return context


class HolidayCreateView(CrudFormMixin, CreateView):
    model = Holiday
    form_class = HolidayForm
    title = 'Add holiday'
    success_url_name = 'holiday_list'
    success_message = 'Holiday added.'


class HolidayUpdateView(CrudFormMixin, UpdateView):
    model = Holiday
    form_class = HolidayForm
    title = 'Edit holiday'
    success_url_name = 'holiday_list'
    success_message = 'Holiday updated.'


class HolidayDeleteView(CrudDeleteMixin, DeleteView):
    model = Holiday
    success_url_name = 'holiday_list'

    def get_label(self):
        return f'{self.object.name} ({self.object.date:%d-%m-%Y})'