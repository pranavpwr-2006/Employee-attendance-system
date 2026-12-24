from django.urls import path

from . import attendance_views as v
from . import biometric_views as b

urlpatterns = [
    path('', v.MyAttendanceView.as_view(), name='my_attendance'),
    path('checkin/', v.CheckInView.as_view(), name='check_in'),
    path('checkout/', v.CheckOutView.as_view(), name='check_out'),

    path('records/', v.AttendanceListView.as_view(), name='attendance_list'),
    path('records/add/', v.AttendanceCreateView.as_view(), name='attendance_add'),
    path('records/<int:pk>/edit/', v.AttendanceUpdateView.as_view(), name='attendance_edit'),
    path('records/<int:pk>/delete/', v.AttendanceDeleteView.as_view(), name='attendance_delete'),

    path('kiosk/', v.KioskView.as_view(), name='kiosk'),
    path('kiosk/scan/', v.KioskScanView.as_view(), name='kiosk_scan'),
    path('qr/', v.QrBadgesView.as_view(), name='qr_badges'),
    path('qr/<int:pk>/image/', v.QrImageView.as_view(), name='qr_image'),

    path('biometric/', b.BiometricListView.as_view(), name='biometric_list'),
    path('biometric/<int:pk>/edit/', b.BiometricUpdateView.as_view(), name='biometric_edit'),
    path('biometric/<int:pk>/regenerate-qr/', b.BiometricRegenerateQrView.as_view(),
         name='biometric_regenerate_qr'),
    path('biometric/simulator/', b.BiometricSimulatorView.as_view(), name='biometric_simulator'),
    path('biometric/simulator/send/', b.BiometricSimulateView.as_view(), name='biometric_simulate'),
]