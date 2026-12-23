from datetime import timedelta

from django import forms
from django.utils import timezone

from .leave_services import used_days, year_days
from .master_forms import BootstrapMixin
from .models import Holiday, LeaveRequest, LeaveType

MAX_BACKDATE_DAYS = 30      # leave may start at most this many days in the past
MAX_UNLIMITED_DAYS = 90     # longest single request for a leave type without a yearly limit


class LeaveRequestForm(BootstrapMixin, forms.ModelForm):
    """An employee applies for leave."""

    class Meta:
        model = LeaveRequest
        fields = ['leave_type', 'start_date', 'end_date', 'reason']
        widgets = {
            'start_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'end_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'reason': forms.Textarea(attrs={'rows': 3}),
        }
        labels = {'leave_type': 'Leave type'}

    def __init__(self, *args, employee=None, **kwargs):
        self.employee = employee
        super().__init__(*args, **kwargs)
        self.fields['leave_type'].queryset = LeaveType.objects.order_by('name')
        today = timezone.localdate()
        self.fields['start_date'].initial = today
        self.fields['end_date'].initial = today

    def clean(self):
        cleaned = super().clean()
        leave_type = cleaned.get('leave_type')
        start = cleaned.get('start_date')
        end = cleaned.get('end_date')
        if not (leave_type and start and end):
            return cleaned

        if end < start:
            self.add_error('end_date', 'End date cannot be before the start date.')
            return cleaned
        if start < timezone.localdate() - timedelta(days=MAX_BACKDATE_DAYS):
            self.add_error('start_date',
                           f'Leave cannot start more than {MAX_BACKDATE_DAYS} days in the past.')
        if self.employee is None:
            return cleaned

        overlapping = LeaveRequest.objects.filter(
            employee=self.employee, status__in=['pending', 'approved'],
            start_date__lte=end, end_date__gte=start,
        )
        if overlapping.exists():
            self.add_error(None, 'You already have a pending or approved leave that overlaps these dates.')

        if leave_type.days_per_year > 0:
            for year in range(start.year, end.year + 1):
                requested = year_days(start, end, year)
                used = used_days(self.employee, leave_type, year, ('approved', 'pending'))
                remaining = max(leave_type.days_per_year - used, 0)
                if requested > remaining:
                    self.add_error(None,
                        f'{leave_type.name}: you asked for {requested} day(s) in {year}, '
                        f'but only {remaining} remain.')
        elif (end - start).days + 1 > MAX_UNLIMITED_DAYS:
            self.add_error('end_date', f'A single request cannot be longer than {MAX_UNLIMITED_DAYS} days.')
        return cleaned

    def save(self, commit=True):
        leave = super().save(commit=False)
        leave.employee = self.employee
        leave.status = 'pending'
        if commit:
            leave.save()
        return leave


class LeaveTypeForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = LeaveType
        fields = ['name', 'code', 'days_per_year', 'is_paid']
        labels = {'days_per_year': 'Days per year', 'is_paid': 'Paid leave'}
        help_texts = {'days_per_year': 'Use 0 for no yearly limit (for example, unpaid leave).'}

    def clean_code(self):
        return self.cleaned_data['code'].strip().upper()

    def clean_days_per_year(self):
        value = self.cleaned_data['days_per_year']
        if value < 0:
            raise forms.ValidationError('Days per year cannot be negative.')
        return value


class HolidayForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Holiday
        fields = ['name', 'date', 'description', 'is_annual']
        labels = {'is_annual': 'Repeats every year'}
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 2}),
        }