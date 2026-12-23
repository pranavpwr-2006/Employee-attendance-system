from django.urls import path

from . import employee_views as v

urlpatterns = [
    path('', v.EmployeeListView.as_view(), name='employee_list'),
    path('add/', v.EmployeeCreateView.as_view(), name='employee_add'),
    path('<int:pk>/', v.EmployeeDetailView.as_view(), name='employee_detail'),
    path('<int:pk>/edit/', v.EmployeeUpdateView.as_view(), name='employee_edit'),
    path('<int:pk>/delete/', v.EmployeeDeleteView.as_view(), name='employee_delete'),
]