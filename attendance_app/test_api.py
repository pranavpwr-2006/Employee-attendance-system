from datetime import timedelta

from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from . import services
from .models import Attendance, Employee, LeaveRequest
from .tests import BaseTestCase, FUTURE

KEY = 'test-device-key'
PUNCH = '/api/device/punch/'


@override_settings(BIOMETRIC_DEVICE_KEY=KEY)
class ApiBase(BaseTestCase):
    def setUp(self):
        cache.clear()      # the device endpoint is rate-limited through the cache
        Employee.objects.filter(pk=self.emp.pk).update(
            fingerprint_id='FP-1', face_id='FACE-1', qr_code='ATT-EMP001-test')
        Employee.objects.filter(pk=self.emp2.pk).update(
            fingerprint_id='FP-2', qr_code='ATT-EMP002-test')
        self.emp.refresh_from_db()
        self.emp2.refresh_from_db()
        self.device = APIClient()

    def punch(self, method='fingerprint', identifier='FP-1', key=KEY, **extra):
        headers = {'HTTP_X_DEVICE_KEY': key} if key is not None else {}
        body = {'method': method, 'identifier': identifier}
        body.update(extra)
        return self.device.post(PUNCH, body, format='json', **headers)

    def as_user(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client


class DevicePunchTests(ApiBase):
    def test_refuses_when_no_key_is_configured(self):
        with self.settings(BIOMETRIC_DEVICE_KEY=''):
            self.assertEqual(self.punch().status_code, 503)

    def test_wrong_or_missing_key(self):
        self.assertEqual(self.punch(key='nope').status_code, 401)
        self.assertEqual(self.punch(key=None).status_code, 401)
        self.assertEqual(Attendance.objects.count(), 0)

    def test_check_in(self):
        response = self.punch(device_id='gate-1')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['action'], 'check_in')
        self.assertEqual(data['employee']['employee_id'], 'EMP001')
        record = Attendance.objects.get(employee=self.emp, date=timezone.localdate())
        self.assertEqual(record.check_in_method, 'fingerprint')
        self.assertEqual(record.check_in_location, 'device:gate-1')

    def test_duplicate_scan_is_ignored(self):
        self.punch()
        second = self.punch()
        self.assertEqual(second.status_code, 409)
        self.assertEqual(second.json()['code'], 'duplicate')
        record = Attendance.objects.get(employee=self.emp)
        self.assertIsNone(record.check_out)

    def test_second_scan_later_checks_out(self):
        self.punch()
        Attendance.objects.filter(employee=self.emp).update(
            check_in=timezone.now() - timedelta(minutes=5))
        response = self.punch()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['action'], 'check_out')
        record = Attendance.objects.get(employee=self.emp)
        self.assertIsNotNone(record.check_out)
        self.assertEqual(record.check_out_method, 'fingerprint')

    def test_day_is_complete_after_check_out(self):
        self.punch()
        Attendance.objects.filter(employee=self.emp).update(
            check_in=timezone.now() - timedelta(minutes=5))
        self.punch()
        third = self.punch()
        self.assertEqual(third.status_code, 409)
        self.assertEqual(third.json()['code'], 'rejected')

    def test_unknown_identifier(self):
        response = self.punch(identifier='FP-999')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()['code'], 'unknown')

    def test_bad_requests(self):
        self.assertEqual(self.punch(method='retina').json()['code'], 'bad_method')
        self.assertEqual(self.punch(method='retina').status_code, 400)
        for bad in ['', 'FP 1', 'FP-1; DROP TABLE', 'x' * 101]:
            with self.subTest(identifier=bad):
                response = self.punch(identifier=bad)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()['code'], 'bad_identifier')

    def test_body_must_be_a_json_object(self):
        response = self.device.post(PUNCH, [1, 2], format='json', HTTP_X_DEVICE_KEY=KEY)
        self.assertEqual(response.status_code, 400)

    def test_face_and_qr_methods(self):
        self.assertEqual(self.punch(method='FACE', identifier='FACE-1').status_code, 200)
        self.assertEqual(Attendance.objects.get(employee=self.emp).check_in_method, 'face')
        self.assertEqual(self.punch(method='qr', identifier='ATT-EMP002-test').status_code, 200)
        self.assertEqual(Attendance.objects.get(employee=self.emp2).check_in_method, 'qr')

    def test_a_method_only_matches_its_own_field(self):
        self.assertEqual(self.punch(method='face', identifier='FP-1').status_code, 404)

    def test_inactive_employee_is_refused(self):
        Employee.objects.filter(pk=self.emp.pk).update(is_active=False)
        response = self.punch()
        self.assertEqual(response.status_code, 409)
        self.assertIn('inactive', response.json()['message'].lower())

    def test_get_is_not_allowed(self):
        self.assertEqual(self.device.get(PUNCH, HTTP_X_DEVICE_KEY=KEY).status_code, 405)


class RestApiTests(ApiBase):
    def make_records(self):
        today = timezone.localdate()
        Attendance.objects.create(employee=self.emp, date=today - timedelta(days=3),
                                  status='present', shift=self.morning)
        Attendance.objects.create(employee=self.emp2, date=today - timedelta(days=2), status='late')

    def make_leaves(self):
        LeaveRequest.objects.create(employee=self.emp, leave_type=self.casual, reason='a',
                                    status='approved', start_date=FUTURE, end_date=FUTURE)
        LeaveRequest.objects.create(employee=self.emp2, leave_type=self.casual, reason='b',
                                    status='pending', start_date=FUTURE, end_date=FUTURE)

    def test_login_is_required(self):
        for url in ['/api/employees/', '/api/attendance/', '/api/leave-requests/',
                    '/api/me/', '/api/summary/today/']:
            with self.subTest(url=url):
                self.assertEqual(APIClient().get(url).status_code, 403)

    def test_employee_list_is_staff_only(self):
        self.assertEqual(self.as_user(self.emp.user).get('/api/employees/').status_code, 403)
        response = self.as_user(self.admin).get('/api/employees/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['count'], 2)

    def test_biometric_data_is_never_exposed(self):
        response = self.as_user(self.admin).get('/api/employees/')
        text = response.content.decode()
        for secret in ('FP-1', 'FACE-1', 'ATT-EMP001-test', 'ATT-EMP002-test'):
            self.assertNotIn(secret, text)
        first, second = response.json()['results']
        self.assertTrue(first['has_fingerprint'] and first['has_face'] and first['has_qr'])
        self.assertTrue(second['has_fingerprint'])
        self.assertFalse(second['has_face'])

    def test_employee_filters(self):
        client = self.as_user(self.admin)
        self.assertEqual(client.get('/api/employees/?q=priya').json()['count'], 1)
        self.assertEqual(client.get('/api/employees/?department=abc').json()['count'], 2)
        self.assertEqual(client.get('/api/employees/?is_active=false').json()['count'], 0)

    def test_api_is_read_only(self):
        response = self.as_user(self.admin).post('/api/employees/', {}, format='json')
        self.assertEqual(response.status_code, 405)

    def test_attendance_is_scoped_to_the_user(self):
        self.make_records()
        own = self.as_user(self.emp.user).get('/api/attendance/').json()
        self.assertEqual(own['count'], 1)
        self.assertEqual(own['results'][0]['employee_code'], 'EMP001')
        self.assertEqual(self.as_user(self.admin).get('/api/attendance/').json()['count'], 2)

    def test_employees_cannot_look_at_other_people(self):
        self.make_records()
        client = self.as_user(self.emp.user)
        data = client.get('/api/attendance/?employee=EMP002').json()
        self.assertEqual(data['count'], 1)
        self.assertEqual(data['results'][0]['employee_code'], 'EMP001')
        other = Attendance.objects.get(employee=self.emp2)
        self.assertEqual(client.get(f'/api/attendance/{other.pk}/').status_code, 404)

    def test_attendance_filters(self):
        self.make_records()
        client = self.as_user(self.admin)
        self.assertEqual(client.get('/api/attendance/?employee=EMP002').json()['count'], 1)
        self.assertEqual(client.get('/api/attendance/?status=late').json()['count'], 1)
        since = (timezone.localdate() - timedelta(days=2)).isoformat()
        self.assertEqual(client.get(f'/api/attendance/?date_from={since}').json()['count'], 1)
        self.assertEqual(client.get('/api/attendance/?date_from=garbage').json()['count'], 2)

    def test_leave_requests_are_scoped(self):
        self.make_leaves()
        self.assertEqual(self.as_user(self.emp.user).get('/api/leave-requests/').json()['count'], 1)
        staff = self.as_user(self.admin)
        self.assertEqual(staff.get('/api/leave-requests/').json()['count'], 2)
        approved = staff.get('/api/leave-requests/?status=approved').json()
        self.assertEqual(approved['count'], 1)
        self.assertEqual(approved['results'][0]['days'], 1)

    def test_me(self):
        client = self.as_user(self.emp.user)
        data = client.get('/api/me/').json()
        self.assertEqual(data['employee']['employee_id'], 'EMP001')
        self.assertFalse(data['checked_in'])
        self.assertIsNone(data['today'])

        services.check_in(self.emp)
        data = client.get('/api/me/').json()
        self.assertTrue(data['checked_in'])
        self.assertEqual(data['today']['status'], data['today']['status_display'].lower())

        self.assertIsNone(self.as_user(self.admin).get('/api/me/').json()['employee'])

    def test_today_summary(self):
        self.assertEqual(self.as_user(self.emp.user).get('/api/summary/today/').status_code, 403)
        data = self.as_user(self.admin).get('/api/summary/today/').json()
        self.assertEqual(data['active'], 2)
        self.assertEqual(data['checked_in'], 0)


class BiometricPageTests(ApiBase):
    def test_access(self):
        urls = [reverse('biometric_list'), reverse('biometric_simulator'),
                reverse('biometric_edit', args=[self.emp.pk])]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 302)
        self.login(self.emp.user)
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
        self.login(self.admin)
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_list_and_search(self):
        self.login(self.admin)
        page = self.client.get(reverse('biometric_list'))
        self.assertContains(page, 'EMP001')
        found = self.client.get(reverse('biometric_list') + '?q=priya')
        self.assertContains(found, 'EMP002')
        self.assertNotContains(found, 'EMP001')

    def test_edit_ids(self):
        self.login(self.admin)
        response = self.client.post(reverse('biometric_edit', args=[self.emp.pk]),
                                    {'fingerprint_id': 'FP-NEW', 'face_id': ''})
        self.assertRedirects(response, reverse('biometric_list'))
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.fingerprint_id, 'FP-NEW')
        self.assertIsNone(self.emp.face_id)       # empty means not enrolled

    def test_an_id_cannot_belong_to_two_people(self):
        self.login(self.admin)
        response = self.client.post(reverse('biometric_edit', args=[self.emp.pk]),
                                    {'fingerprint_id': 'FP-2', 'face_id': 'FACE-1'})
        self.assertEqual(response.status_code, 200)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.fingerprint_id, 'FP-1')

    def test_ids_with_odd_characters_are_refused(self):
        self.login(self.admin)
        response = self.client.post(reverse('biometric_edit', args=[self.emp.pk]),
                                    {'fingerprint_id': 'a b<script>', 'face_id': ''})
        self.assertEqual(response.status_code, 200)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.fingerprint_id, 'FP-1')

    def test_regenerate_qr(self):
        old = self.emp.qr_code
        self.login(self.emp.user)
        self.assertEqual(
            self.client.post(reverse('biometric_regenerate_qr', args=[self.emp.pk])).status_code, 403)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.qr_code, old)

        self.login(self.admin)
        self.client.post(reverse('biometric_regenerate_qr', args=[self.emp.pk]))
        self.emp.refresh_from_db()
        self.assertNotEqual(self.emp.qr_code, old)
        self.assertTrue(self.emp.qr_code.startswith('ATT-EMP001-'))
        self.assertEqual(self.punch(method='qr', identifier=old).status_code, 404)   # old badge is dead

    def test_simulator_page_shows_the_enrolled_ids(self):
        self.login(self.admin)
        page = self.client.get(reverse('biometric_simulator'))
        self.assertContains(page, 'people-data')
        self.assertContains(page, 'X-Device-Key')

    def test_simulator_send(self):
        self.login(self.admin)
        url = reverse('biometric_simulate')
        first = self.client.post(url, {'method': 'fingerprint', 'identifier': 'FP-1'})
        self.assertEqual(first.status_code, 200)
        self.assertTrue(first.json()['ok'])
        record = Attendance.objects.get(employee=self.emp)
        self.assertEqual(record.check_in_location, 'device:simulator')
        again = self.client.post(url, {'method': 'fingerprint', 'identifier': 'FP-1'})
        self.assertEqual(again.status_code, 409)

    def test_simulator_send_is_staff_only(self):
        self.login(self.emp.user)
        response = self.client.post(reverse('biometric_simulate'),
                                    {'method': 'fingerprint', 'identifier': 'FP-1'})
        self.assertEqual(response.status_code, 403)