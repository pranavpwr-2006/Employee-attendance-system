from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api

router = DefaultRouter()
router.register('employees', api.EmployeeViewSet, basename='api_employee')
router.register('attendance', api.AttendanceViewSet, basename='api_attendance')
router.register('leave-requests', api.LeaveRequestViewSet, basename='api_leave')

urlpatterns = [
    path('device/punch/', api.DevicePunchView.as_view(), name='api_device_punch'),
    path('me/', api.MeView.as_view(), name='api_me'),
    path('summary/today/', api.TodaySummaryView.as_view(), name='api_summary_today'),
    path('', include(router.urls)),
]