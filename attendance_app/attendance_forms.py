from django import forms
from django.utils import timezone

from .master_forms import BootstrapMixin
from .models import Attendance, Employee
from .services import apply_hours, get_shift


class AttendanceForm(BootstrapMixin, forms.ModelForm):
    """Staff can add or correct an attendance record by hand."""

    class Meta:
        model = Attendance
        fields = ['employee', 'date', 'check_in', 'check_out', 'status', 'notes']
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'check_in': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}),
            'check_out': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }
        help_texts = {
            'check_out': 'Leave empty if the employee has not checked out yet.',
            'status': 'Work hours, overtime and the shift are calculated automatically.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['employee'].queryset = (
            Employee.objects.select_related('user').order_by('employee_id'))
        for name in ('check_in', 'check_out'):
            self.fields[name].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%dT%H:%M:%S']
        if not self.instance.pk:
            self.fields['date'].initial = timezone.localdate()
            self.fields['status'].initial = 'present'

    def clean(self):
        cleaned = super().clean()
        check_in = cleaned.get('check_in')
        check_out = cleaned.get('check_out')
        day = cleaned.get('date')
        now = timezone.now()

        if check_out and not check_in:
            self.add_error('check_in', 'Enter the check-in time as well.')
        elif check_in and check_out and check_out <= check_in:
            self.add_error('check_out', 'Check-out must be after check-in.')
        elif check_in and check_out and (check_out - check_in).total_seconds() > 16 * 3600:
            self.add_error('check_out', 'That is more than 16 hours after check-in. Check the AM/PM and the date.')

        if check_in and check_in > now:
            self.add_error('check_in', 'Check-in cannot be in the future.')
        if check_out and check_out > now:
            self.add_error('check_out', 'Check-out cannot be in the future.')
        if check_in and day and timezone.localtime(check_in).date() != day:
            self.add_error('check_in', 'Check-in must be on the selected date.')
        return cleaned

    def save(self, commit=True):
        att = super().save(commit=False)
        if att.check_in and not att.check_in_method:
            att.check_in_method = 'manual'
        if att.check_out and not att.check_out_method:
            att.check_out_method = 'manual'
        att.shift = get_shift(att.employee, att.date)
        apply_hours(att)
        if commit:
            att.save()
        return att