from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import EmployeeForm
from .mixins import StaffRequiredMixin
from .models import Department, Employee


class EmployeeListView(StaffRequiredMixin, ListView):
    """Employees with search and department filter."""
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


class EmployeeDetailView(StaffRequiredMixin, DetailView):
    """One employee's profile with shift, recent attendance and leave."""
    queryset = Employee.objects.select_related('user', 'department')
    template_name = 'attendance/employee_detail.html'
    context_object_name = 'employee'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        employee = self.object
        context['current_shift'] = (
            employee.shifts.filter(is_active=True).select_related('shift').first()
        )
        context['recent_attendance'] = employee.attendances.all()[:10]
        context['recent_leaves'] = (
            employee.leave_requests.select_related('leave_type').order_by('-created_at')[:5]
        )
        return context


class EmployeeCreateView(StaffRequiredMixin, CreateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'attendance/employee_form.html'
    extra_context = {'title': 'Add employee'}

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Employee {self.object.employee_id} was created.')
        return response

    def get_success_url(self):
        return reverse('employee_detail', args=[self.object.pk])


class EmployeeUpdateView(StaffRequiredMixin, UpdateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'attendance/employee_form.html'
    extra_context = {'title': 'Edit employee'}

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Employee {self.object.employee_id} was updated.')
        return response

    def get_success_url(self):
        return reverse('employee_detail', args=[self.object.pk])


class EmployeeDeleteView(StaffRequiredMixin, DeleteView):
    """Deletes the employee and their login account."""
    model = Employee
    template_name = 'attendance/employee_confirm_delete.html'
    context_object_name = 'employee'
    success_url = reverse_lazy('employee_list')

    def form_valid(self, form):
        employee = self.object
        if employee.user_id == self.request.user.id:
            messages.error(self.request, 'You cannot delete your own account.')
            return redirect('employee_detail', pk=employee.pk)

        label = employee.user.get_full_name() or employee.user.username
        employee.user.delete()  # also removes the employee profile
        messages.success(self.request, f'{label} was deleted.')
        return redirect(self.success_url)