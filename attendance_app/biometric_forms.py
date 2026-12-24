import re

from django import forms

from .master_forms import BootstrapMixin
from .models import Employee

ID_RE = re.compile(r'[A-Za-z0-9_.:-]{1,50}')


class BiometricForm(BootstrapMixin, forms.ModelForm):
    """Links an employee to the fingerprint and face templates stored on the device."""

    class Meta:
        model = Employee
        fields = ['fingerprint_id', 'face_id']
        labels = {'fingerprint_id': 'Fingerprint ID', 'face_id': 'Face ID'}
        help_texts = {
            'fingerprint_id': 'The user ID the fingerprint scanner reports. Leave empty to remove it.',
            'face_id': 'The ID the face-recognition service reports. Leave empty to remove it.',
        }

    def _clean_id(self, name):
        value = (self.cleaned_data.get(name) or '').strip()
        if value and not ID_RE.fullmatch(value):
            raise forms.ValidationError(
                'Use letters, digits and - _ . : only (up to 50 characters).')
        return value or None     # empty means "not enrolled" (stored as NULL)

    def clean_fingerprint_id(self):
        return self._clean_id('fingerprint_id')

    def clean_face_id(self):
        return self._clean_id('face_id')