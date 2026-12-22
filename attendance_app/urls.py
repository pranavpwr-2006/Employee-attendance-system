from django.contrib.auth import views as auth_views
from django.urls import path
from .views import DashboardView, EmployeeListView

urlpatterns = [
    path('', DashboardView.as_view(), name='dashboard'),
    path('login/', auth_views.LoginView.as_view(
        template_name='attendance/login.html',
        redirect_authenticated_user=True), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('employees/', EmployeeListView.as_view(), name='employee_list'),
]