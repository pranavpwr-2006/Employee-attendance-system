from django.urls import path

from . import shift_views as v

urlpatterns = [
    path('', v.ShiftListView.as_view(), name='shift_list'),
    path('add/', v.ShiftCreateView.as_view(), name='shift_add'),
    path('<int:pk>/edit/', v.ShiftUpdateView.as_view(), name='shift_edit'),
    path('<int:pk>/delete/', v.ShiftDeleteView.as_view(), name='shift_delete'),

    path('assignments/', v.AssignmentListView.as_view(), name='assignment_list'),
    path('assignments/add/', v.AssignmentCreateView.as_view(), name='assignment_add'),
    path('assignments/<int:pk>/edit/', v.AssignmentUpdateView.as_view(), name='assignment_edit'),
    path('assignments/<int:pk>/delete/', v.AssignmentDeleteView.as_view(), name='assignment_delete'),
]
