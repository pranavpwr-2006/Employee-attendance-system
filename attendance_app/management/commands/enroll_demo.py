"""Gives every active employee a demo fingerprint ID, face ID and QR code.

Run with:  python manage.py enroll_demo
Safe to run again: it only fills in what is missing.
"""
from django.core.management.base import BaseCommand

from attendance_app.attendance_views import ensure_qr_code
from attendance_app.models import Employee


class Command(BaseCommand):
    help = 'Enrol demo biometric IDs (FP-<id>, FACE-<id>) for the device simulator.'

    def handle(self, *args, **options):
        updated = 0
        for employee in Employee.objects.filter(is_active=True).order_by('employee_id'):
            changed = []
            if not employee.fingerprint_id:
                employee.fingerprint_id = f'FP-{employee.employee_id}'
                changed.append('fingerprint_id')
            if not employee.face_id:
                employee.face_id = f'FACE-{employee.employee_id}'
                changed.append('face_id')
            if changed:
                employee.save(update_fields=changed)
                updated += 1
            ensure_qr_code(employee)
        self.stdout.write(self.style.SUCCESS(
            f'Done. {updated} employee(s) enrolled. IDs look like FP-EMP001 and FACE-EMP001.'))