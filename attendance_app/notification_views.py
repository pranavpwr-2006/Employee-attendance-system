from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.utils import timezone
from django.views import View
from django.views.generic import ListView

from .models import Notification
from .services import get_employee


class NotificationListView(LoginRequiredMixin, ListView):
    template_name = 'attendance/notification_list.html'
    context_object_name = 'notifications'
    paginate_by = 20

    def get_queryset(self):
        return Notification.objects.filter(employee__user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['unread'] = self.get_queryset().filter(is_read=False).count()
        context['has_profile'] = get_employee(self.request.user) is not None
        return context


class NotificationReadView(LoginRequiredMixin, View):
    def post(self, request):
        Notification.objects.filter(employee__user=request.user, is_read=False).update(
            is_read=True, read_at=timezone.now())
        return redirect('notification_list')