from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.views.generic import ListView, TemplateView

from .models import Department, Employee


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Only logged-in staff (admins) may open these pages."""

    def test_func(self):
        return self.request.user.is_staff


class DashboardView(LoginRequiredMixin, TemplateView):
    """Home page, only for logged-in users."""
    template_name = 'attendance/dashboard.html'


class EmployeeListView(StaffRequiredMixin, ListView):
    """List of employees with search and department filter."""
    model = Employee
    template_name = 'attendance/employee_list.html'
    context_object_name = 'employees'
    paginate_by = 10

    def get_queryset(self):
        qs = Employee.objects.select_related('user', 'department').order_by('employee_id')
        q = self.request.GET.get('q', '').strip()
        dept = self.request.GET.get('department', '')
        if q:
            qs = qs.filter(
                Q(employee_id__icontains=q)
                | Q(user__first_name__icontains=q)
                | Q(user__last_name__icontains=q)
                | Q(phone__icontains=q)
            )
        if dept:
            qs = qs.filter(department_id=dept)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['departments'] = Department.objects.all()
        context['q'] = self.request.GET.get('q', '')
        context['selected_dept'] = self.request.GET.get('department', '')
        return context