from django.urls import path

from . import leave_views as v

urlpatterns = [
    path('', v.MyLeaveView.as_view(), name='my_leave'),
    path('apply/', v.LeaveApplyView.as_view(), name='leave_apply'),
    path('<int:pk>/cancel/', v.LeaveCancelView.as_view(), name='leave_cancel'),
    path('calendar/', v.LeaveCalendarView.as_view(), name='leave_calendar'),

    path('requests/', v.LeaveRequestListView.as_view(), name='leave_requests'),
    path('requests/<int:pk>/approve/', v.LeaveDecideView.as_view(approve=True), name='leave_approve'),
    path('requests/<int:pk>/reject/', v.LeaveDecideView.as_view(approve=False), name='leave_reject'),

    path('types/', v.LeaveTypeListView.as_view(), name='leave_type_list'),
    path('types/add/', v.LeaveTypeCreateView.as_view(), name='leave_type_add'),
    path('types/<int:pk>/edit/', v.LeaveTypeUpdateView.as_view(), name='leave_type_edit'),
    path('types/<int:pk>/delete/', v.LeaveTypeDeleteView.as_view(), name='leave_type_delete'),

    path('holidays/', v.HolidayListView.as_view(), name='holiday_list'),
    path('holidays/add/', v.HolidayCreateView.as_view(), name='holiday_add'),
    path('holidays/<int:pk>/edit/', v.HolidayUpdateView.as_view(), name='holiday_edit'),
    path('holidays/<int:pk>/delete/', v.HolidayDeleteView.as_view(), name='holiday_delete'),
]