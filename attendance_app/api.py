import hmac

from django.conf import settings
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from . import report_services as rs
from . import services
from .biometric_services import process_punch
from .models import Attendance, Employee, LeaveRequest


# ---------- serializers (biometric IDs and QR codes are never exposed) ----------

class EmployeeSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    username = serializers.CharField(source='user.username', read_only=True)
    department_name = serializers.SerializerMethodField()
    has_fingerprint = serializers.SerializerMethodField()
    has_face = serializers.SerializerMethodField()
    has_qr = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = ['id', 'employee_id', 'name', 'username', 'department', 'department_name',
                  'phone', 'hire_date', 'is_active', 'has_fingerprint', 'has_face', 'has_qr']
        read_only_fields = fields

    def get_name(self, obj):
        return rs.full_name(obj)

    def get_department_name(self, obj):
        return obj.department.name if obj.department else None

    def get_has_fingerprint(self, obj):
        return bool(obj.fingerprint_id)

    def get_has_face(self, obj):
        return bool(obj.face_id)

    def get_has_qr(self, obj):
        return bool(obj.qr_code)


class AttendanceSerializer(serializers.ModelSerializer):
    employee_code = serializers.CharField(source='employee.employee_id', read_only=True)
    employee_name = serializers.SerializerMethodField()
    shift = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Attendance
        fields = ['id', 'employee_code', 'employee_name', 'date', 'shift', 'check_in', 'check_out',
                  'status', 'status_display', 'work_hours', 'overtime_hours',
                  'check_in_method', 'check_out_method']
        read_only_fields = fields

    def get_employee_name(self, obj):
        return rs.full_name(obj.employee)

    def get_shift(self, obj):
        return obj.shift.name if obj.shift else None


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_code = serializers.CharField(source='employee.employee_id', read_only=True)
    employee_name = serializers.SerializerMethodField()
    leave_type = serializers.CharField(source='leave_type.name', read_only=True)
    days = serializers.SerializerMethodField()

    class Meta:
        model = LeaveRequest
        fields = ['id', 'employee_code', 'employee_name', 'leave_type', 'start_date', 'end_date',
                  'days', 'reason', 'status']
        read_only_fields = fields

    def get_employee_name(self, obj):
        return rs.full_name(obj.employee)

    def get_days(self, obj):
        return obj.get_days()


# ---------- read-only endpoints ----------

class EmployeeViewSet(viewsets.ReadOnlyModelViewSet):
    """Staff only. Filters: q, department (id), is_active (true/false)."""
    permission_classes = [IsAdminUser]
    serializer_class = EmployeeSerializer

    def get_queryset(self):
        qs = Employee.objects.select_related('user', 'department').order_by('employee_id')
        params = self.request.query_params
        q = params.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(employee_id__icontains=q)
                | Q(user__first_name__icontains=q)
                | Q(user__last_name__icontains=q)
                | Q(phone__icontains=q)
            )
        if params.get('department', '').isdigit():
            qs = qs.filter(department_id=params['department'])
        if params.get('is_active') in ('true', 'false'):
            qs = qs.filter(is_active=params['is_active'] == 'true')
        return qs


class AttendanceViewSet(viewsets.ReadOnlyModelViewSet):
    """Staff see everyone, employees only their own.
    Filters: employee (staff only, e.g. EMP001), status, date_from, date_to."""
    serializer_class = AttendanceSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Attendance.objects.select_related('employee__user', 'shift')
        if not user.is_staff:
            qs = qs.filter(employee__user=user)
        params = self.request.query_params

        code = params.get('employee', '').strip()
        if code and user.is_staff:
            qs = qs.filter(employee__employee_id=code)
        if params.get('status') in dict(Attendance.ATTENDANCE_STATUS):
            qs = qs.filter(status=params['status'])
        date_from = rs.safe_date(params.get('date_from'))
        date_to = rs.safe_date(params.get('date_to'))
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        return qs.order_by('-date', 'employee__employee_id')


class LeaveRequestViewSet(viewsets.ReadOnlyModelViewSet):
    """Staff see everyone, employees only their own. Filters: employee (staff only), status."""
    serializer_class = LeaveRequestSerializer

    def get_queryset(self):
        user = self.request.user
        qs = LeaveRequest.objects.select_related('employee__user', 'leave_type')
        if not user.is_staff:
            qs = qs.filter(employee__user=user)
        params = self.request.query_params

        code = params.get('employee', '').strip()
        if code and user.is_staff:
            qs = qs.filter(employee__employee_id=code)
        if params.get('status') in dict(LeaveRequest.STATUS_CHOICES):
            qs = qs.filter(status=params['status'])
        return qs.order_by('-created_at')


class MeView(APIView):
    """The logged-in user's profile and today's attendance."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = {'username': request.user.username, 'is_staff': request.user.is_staff}
        employee = services.get_employee(request.user)
        if employee is None:
            data['employee'] = None
            return Response(data)

        record = employee.attendances.filter(date=timezone.localdate()).select_related('shift').first()
        data.update({
            'employee': EmployeeSerializer(employee).data,
            'checked_in': services.open_record(employee) is not None,
            'today': AttendanceSerializer(record).data if record else None,
        })
        return Response(data)


class TodaySummaryView(APIView):
    """Staff only: how many people checked in, are late or on leave today."""
    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response({'date': timezone.localdate().isoformat(), **rs.today_stats()})


# ---------- biometric device endpoint ----------

class DeviceThrottle(AnonRateThrottle):
    """Limits how fast one address may call the device endpoint (also slows key guessing)."""
    rate = '120/min'


class DevicePunchView(APIView):
    """A biometric device reports a scan.

    Header:  X-Device-Key: <shared secret>
    Body:    {"method": "fingerprint|face|qr", "identifier": "...", "device_id": "gate-1"}
    """
    authentication_classes = []          # devices use the key, not a login session
    permission_classes = [AllowAny]
    throttle_classes = [DeviceThrottle]

    def post(self, request):
        configured = getattr(settings, 'BIOMETRIC_DEVICE_KEY', '')
        if not configured:
            return Response({'ok': False, 'code': 'not_configured',
                             'message': 'The server has no device key configured.'}, status=503)

        supplied = request.headers.get('X-Device-Key', '')
        if not hmac.compare_digest(supplied.encode(), configured.encode()):
            return Response({'ok': False, 'code': 'unauthorized',
                             'message': 'Invalid device key.'}, status=401)

        data = request.data
        if not isinstance(data, dict):
            return Response({'ok': False, 'code': 'bad_request',
                             'message': 'Send a JSON object.'}, status=400)

        payload, status = process_punch(
            str(data.get('method', '')).lower(),
            str(data.get('identifier', '')),
            str(data.get('device_id', '')),
        )
        return Response(payload, status=status)