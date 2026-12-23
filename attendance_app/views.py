from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView


class DashboardView(LoginRequiredMixin, TemplateView):
    """Home page, only for logged-in users."""
    template_name = 'attendance/dashboard.html'