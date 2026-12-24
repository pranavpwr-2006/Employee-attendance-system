from django.contrib.auth import views as auth_views
from django.urls import include, path

from .notification_views import NotificationListView, NotificationReadView
from .views import DashboardView

urlpatterns = [
    path('', DashboardView.as_view(), name='dashboard'),
    path('login/', auth_views.LoginView.as_view(
        template_name='attendance/login.html',
        redirect_authenticated_user=True), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    path('notifications/', NotificationListView.as_view(), name='notification_list'),
    path('notifications/read/', NotificationReadView.as_view(), name='notification_read'),

    path('api/', include('attendance_app.api_urls')),

    path('employees/', include('attendance_app.employee_urls')),
    path('departments/', include('attendance_app.department_urls')),
    path('shifts/', include('attendance_app.shift_urls')),
    path('attendance/', include('attendance_app.attendance_urls')),
    path('leave/', include('attendance_app.leave_urls')),
    path('reports/', include('attendance_app.report_urls')),
]