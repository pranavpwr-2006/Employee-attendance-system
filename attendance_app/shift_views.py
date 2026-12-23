from django.db.models import Count, Q
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .crud import CrudDeleteMixin, CrudFormMixin
from .master_forms import EmployeeShiftForm, ShiftForm
from .mixins import StaffRequiredMixin
from .models import EmployeeShift, Shift


# ---------- Shifts ----------

class ShiftListView(StaffRequiredMixin, ListView):
    template_name = 'attendance/shift_list.html'
    context_object_name = 'shifts'

    def get_queryset(self):
        return Shift.objects.annotate(
            assigned=Count('employeeshift', filter=Q(employeeshift__is_active=True))
        ).order_by('start_time', 'name')


class ShiftCreateView(CrudFormMixin, CreateView):
    model = Shift
    form_class = ShiftForm
    title = 'Add shift'
    success_url_name = 'shift_list'
    success_message = 'Shift created.'


class ShiftUpdateView(CrudFormMixin, UpdateView):
    model = Shift
    form_class = ShiftForm
    title = 'Edit shift'
    success_url_name = 'shift_list'
    success_message = 'Shift updated.'


class ShiftDeleteView(CrudDeleteMixin, DeleteView):
    model = Shift
    success_url_name = 'shift_list'
    warning = ('All employee assignments to this shift are deleted too. '
               'Past attendance records are kept but will show no shift.')


# ---------- Employee shift assignments ----------

class AssignmentListView(StaffRequiredMixin, ListView):
    template_name = 'attendance/assignment_list.html'
    context_object_name = 'assignments'
    paginate_by = 15

    def get_queryset(self):
        qs = EmployeeShift.objects.select_related('employee__user', 'shift').order_by(
            '-is_active', 'employee__employee_id', '-start_date')
        q = self.request.GET.get('q', '').strip()
        shift = self.request.GET.get('shift', '')
        if q:
            qs = qs.filter(
                Q(employee__employee_id__icontains=q)
                | Q(employee__user__first_name__icontains=q)
                | Q(employee__user__last_name__icontains=q)
            )
        if shift:
            qs = qs.filter(shift_id=shift)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['shifts'] = Shift.objects.order_by('name')
        context['q'] = self.request.GET.get('q', '')
        context['selected_shift'] = self.request.GET.get('shift', '')
        return context


class AssignmentCreateView(CrudFormMixin, CreateView):
    model = EmployeeShift
    form_class = EmployeeShiftForm
    title = 'Assign shift'
    success_url_name = 'assignment_list'
    success_message = 'Shift assigned.'


class AssignmentUpdateView(CrudFormMixin, UpdateView):
    model = EmployeeShift
    form_class = EmployeeShiftForm
    title = 'Edit shift assignment'
    success_url_name = 'assignment_list'
    success_message = 'Assignment updated.'


class AssignmentDeleteView(CrudDeleteMixin, DeleteView):
    model = EmployeeShift
    success_url_name = 'assignment_list'
    warning = 'The employee will no longer be assigned to this shift for that period.'