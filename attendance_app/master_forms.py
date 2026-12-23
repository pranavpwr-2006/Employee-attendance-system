from datetime import date, timedelta

from django import forms
from django.db import transaction
from django.db.models import Q

from .models import Department, EmployeeShift, Shift


class BootstrapMixin:
    """Adds Bootstrap 5 classes to every field."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs['class'] = 'form-check-input'
            elif isinstance(widget, forms.Select):
                widget.attrs['class'] = 'form-select'
            else:
                widget.attrs['class'] = 'form-control'


class DepartmentForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name', 'code', 'description']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

    def clean_code(self):
        return self.cleaned_data['code'].strip().upper()


class ShiftForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Shift
        fields = ['name', 'start_time', 'end_time', 'break_duration', 'is_active']
        labels = {'break_duration': 'Break (minutes)', 'is_active': 'Active'}
        widgets = {
            'start_time': forms.TimeInput(format='%H:%M', attrs={'type': 'time'}),
            'end_time': forms.TimeInput(format='%H:%M', attrs={'type': 'time'}),
        }
        help_texts = {'end_time': 'If this is earlier than the start time, the shift runs overnight.'}

    def clean_break_duration(self):
        value = self.cleaned_data['break_duration']
        if value < 0:
            raise forms.ValidationError('Break cannot be negative.')
        return value

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('start_time') and cleaned.get('start_time') == cleaned.get('end_time'):
            self.add_error('end_time', 'End time cannot be the same as the start time.')
        return cleaned


class EmployeeShiftForm(BootstrapMixin, forms.ModelForm):
    """Assigns a shift to an employee for a date range."""

    class Meta:
        model = EmployeeShift
        fields = ['employee', 'shift', 'start_date', 'end_date', 'is_active']
        labels = {'is_active': 'Active'}
        widgets = {
            'start_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'end_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
        }
        help_texts = {
            'end_date': 'Leave empty if the assignment is ongoing.',
            'start_date': 'Assigning an ongoing shift closes the employee\'s previous ongoing shift the day before.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['employee'].queryset = (
            self.fields['employee'].queryset.select_related('user').order_by('employee_id')
        )
        self.fields['shift'].queryset = self.fields['shift'].queryset.order_by('name')
        if not self.instance.pk:
            self.fields['start_date'].initial = date.today()

    def clean(self):
        cleaned = super().clean()
        employee = cleaned.get('employee')
        start = cleaned.get('start_date')
        end = cleaned.get('end_date')

        if start and end and end < start:
            self.add_error('end_date', 'End date cannot be before the start date.')
            return cleaned

        if employee and start and cleaned.get('is_active'):
            others = EmployeeShift.objects.filter(employee=employee, is_active=True)
            others = others.exclude(pk=self.instance.pk)
            still_running = Q(end_date__isnull=True) | Q(end_date__gte=start)
            if end:
                if others.filter(still_running, start_date__lte=end).exists():
                    self.add_error(None, 'This period overlaps another active shift for the employee.')
            elif others.filter(still_running, start_date__gte=start).exists():
                self.add_error('start_date',
                               'The employee already has an active shift starting on or after this date.')
        return cleaned

    @transaction.atomic
    def save(self, commit=True):
        assignment = super().save(commit)
        if commit and assignment.is_active and assignment.end_date is None:
            # Close the previous ongoing shift the day before this one starts
            previous = EmployeeShift.objects.filter(
                employee=assignment.employee, is_active=True,
            ).exclude(pk=assignment.pk)
            previous.filter(
                Q(end_date__isnull=True) | Q(end_date__gte=assignment.start_date)
            ).update(end_date=assignment.start_date - timedelta(days=1), is_active=False)
        return assignment