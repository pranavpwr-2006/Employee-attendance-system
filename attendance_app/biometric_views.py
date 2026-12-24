from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import ListView, TemplateView, UpdateView

from .attendance_views import ensure_qr_code
from .biometric_forms import BiometricForm
from .biometric_services import METHOD_LABELS, process_punch
from .crud import CrudFormMixin
from .mixins import StaffRequiredMixin
from .models import Employee


class BiometricListView(StaffRequiredMixin, ListView):
    template_name = 'attendance/biometric_list.html'
    context_object_name = 'employees'
    paginate_by = 15

    def get_queryset(self):
        qs = Employee.objects.select_related('user', 'department').order_by('employee_id')
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(employee_id__icontains=q)
                | Q(user__first_name__icontains=q)
                | Q(user__last_name__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        active = Employee.objects.filter(is_active=True)
        context['q'] = self.request.GET.get('q', '')
        context['stats'] = {
            'total': active.count(),
            'fingerprint': active.filter(fingerprint_id__gt='').count(),
            'face': active.filter(face_id__gt='').count(),
            'qr': active.filter(qr_code__gt='').count(),
        }
        return context


class BiometricUpdateView(CrudFormMixin, UpdateView):
    model = Employee
    form_class = BiometricForm
    title = 'Biometric enrolment'
    success_url_name = 'biometric_list'
    success_message = 'Biometric IDs saved.'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Biometric IDs: {self.object}'
        return context


class BiometricRegenerateQrView(StaffRequiredMixin, View):
    """Issues a new QR code. The old badge stops working."""

    def post(self, request, pk):
        employee = get_object_or_404(Employee, pk=pk)
        employee.qr_code = None
        employee.save(update_fields=['qr_code'])
        ensure_qr_code(employee)
        messages.success(request, f'New QR code issued for {employee}. The old badge no longer works.')
        return redirect('biometric_list')


class BiometricSimulatorView(StaffRequiredMixin, TemplateView):
    """Staff page that plays the role of a fingerprint / face / QR device."""
    template_name = 'attendance/biometric_simulator.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        people = []
        for employee in (Employee.objects.filter(is_active=True)
                         .select_related('user').order_by('employee_id')):
            name = employee.user.get_full_name() or employee.user.username
            people.append({
                'id': employee.pk,
                'label': f'{employee.employee_id} - {name}',
                'fingerprint': employee.fingerprint_id or '',
                'face': employee.face_id or '',
                'qr': ensure_qr_code(employee),
            })
        context['people'] = people
        context['methods'] = list(METHOD_LABELS.items())
        return context


class BiometricSimulateView(StaffRequiredMixin, View):
    """Receives the simulator's punch and runs it through the same logic as the real device API."""

    def post(self, request):
        payload, status = process_punch(
            request.POST.get('method', '').lower(),
            request.POST.get('identifier', ''),
            'simulator',
        )
        return JsonResponse(payload, status=status)