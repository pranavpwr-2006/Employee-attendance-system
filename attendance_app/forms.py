from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from .models import Employee


class EmployeeForm(forms.ModelForm):
    """Creates or edits an employee together with their login account."""

    username = forms.CharField(max_length=150, label='Username')
    password = forms.CharField(
        label='Password', required=False,
        widget=forms.PasswordInput(render_value=False),
    )
    first_name = forms.CharField(max_length=150, label='First name')
    last_name = forms.CharField(max_length=150, label='Last name')
    email = forms.EmailField(required=False, label='Email')

    field_order = [
        'username', 'password', 'first_name', 'last_name', 'email',
        'employee_id', 'department', 'phone', 'hire_date', 'address', 'is_active',
    ]

    class Meta:
        model = Employee
        fields = ['employee_id', 'department', 'phone', 'address', 'hire_date', 'is_active']
        labels = {'employee_id': 'Employee ID', 'hire_date': 'Hire date', 'is_active': 'Active'}
        widgets = {
            'hire_date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance.pk:  # editing: fill the login fields from the user
            user = self.instance.user
            self.initial.update({
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email,
            })
            self.fields['password'].help_text = 'Leave blank to keep the current password.'
        else:  # adding: a password is needed
            self.fields['password'].required = True
            self.fields['password'].help_text = 'At least 8 characters, not too common.'

        # Bootstrap styling for every field
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs['class'] = 'form-check-input'
            elif isinstance(widget, forms.Select):
                widget.attrs['class'] = 'form-select'
            else:
                widget.attrs['class'] = 'form-control'

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        taken = User.objects.filter(username__iexact=username)
        if self.instance.pk:
            taken = taken.exclude(pk=self.instance.user_id)
        if taken.exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_password(self):
        password = self.cleaned_data.get('password')
        if password:
            validate_password(password)
        return password

    @transaction.atomic
    def save(self, commit=True):
        employee = super().save(commit=False)
        user = employee.user if employee.pk else User()
        data = self.cleaned_data

        user.username = data['username']
        user.first_name = data['first_name']
        user.last_name = data['last_name']
        user.email = data.get('email', '')
        user.is_active = data['is_active']  # inactive employees cannot log in
        if data.get('password'):
            user.set_password(data['password'])
        user.save()

        employee.user = user
        employee.save()
        return employee