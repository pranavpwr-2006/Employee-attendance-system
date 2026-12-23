from django.db.models import Count, Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .crud import CrudDeleteMixin, CrudFormMixin
from .master_forms import DepartmentForm
from .mixins import StaffRequiredMixin
from .models import Department


class DepartmentListView(StaffRequiredMixin, ListView):
    template_name = 'attendance/department_list.html'
    context_object_name = 'departments'

    def get_queryset(self):
        qs = Department.objects.annotate(employee_count=Count('employees')).order_by('name')
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q))
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '')
        return context


class DepartmentCreateView(CrudFormMixin, CreateView):
    model = Department
    form_class = DepartmentForm
    title = 'Add department'
    success_url_name = 'department_list'
    success_message = 'Department created.'


class DepartmentUpdateView(CrudFormMixin, UpdateView):
    model = Department
    form_class = DepartmentForm
    title = 'Edit department'
    success_url_name = 'department_list'
    success_message = 'Department updated.'


class DepartmentDeleteView(CrudDeleteMixin, DeleteView):
    model = Department
    success_url_name = 'department_list'
    warning = 'Employees in this department are kept, but they will have no department.'