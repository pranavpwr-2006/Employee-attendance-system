from django.urls import path

from . import department_views as v

urlpatterns = [
    path('', v.DepartmentListView.as_view(), name='department_list'),
    path('add/', v.DepartmentCreateView.as_view(), name='department_add'),
    path('<int:pk>/edit/', v.DepartmentUpdateView.as_view(), name='department_edit'),
    path('<int:pk>/delete/', v.DepartmentDeleteView.as_view(), name='department_delete'),
]
