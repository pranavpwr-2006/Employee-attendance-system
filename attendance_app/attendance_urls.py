from django.urls import path

from . import attendance_views as v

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
]