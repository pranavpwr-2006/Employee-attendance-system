from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils import timezone
from django.views.generic import TemplateView

from . import report_services as rs
from . import services
from .leave_services import leave_balances
from .models import LeaveRequest


class DashboardView(LoginRequiredMixin, TemplateView):
    """Home page: company overview for staff, personal summary for employees."""
    template_name = 'attendance/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        today = timezone.localdate()
        first = today.replace(day=1)
        context['today'] = today

        if user.is_staff:
            rows = rs.summary_rows(first, today, rs.filter_employees())
            totals = rs.summary_totals(rows)
            dept_labels, dept_values = rs.department_rates(rows)
            context.update({
                'is_staff_view': True,
                'stats': rs.today_stats(),
                'pending_leaves': LeaveRequest.objects.filter(status='pending').count(),
                'recent': rs.recent_checkins(),
                'month_totals': totals,
                'charts': {
                    'trend': rs.trend_data(7),
                    'status': {
                        'labels': ['Present', 'Late', 'Half day', 'Absent', 'On leave'],
                        'values': [totals['present'], totals['late'], totals['half_day'],
                                   totals['absent'], totals['leave']],
                    },
                    'departments': {'labels': dept_labels, 'values': dept_values},
                },
            })
            return context

        employee = services.get_employee(user)
        context['employee'] = employee
        context['next_holiday'] = rs.next_holiday(today)
        if employee:
            context.update({
                'my_month': rs.summary_totals(rs.summary_rows(first, today, [employee])),
                'today_record': employee.attendances.filter(date=today).first(),
                'open_record': services.open_record(employee),
                'shift': services.get_shift(employee, today),
                'balances': leave_balances(employee, today.year),
                'notifications': employee.notifications.all()[:5],
                'pending_leaves': employee.leave_requests.filter(status='pending').count(),
            })
        return context