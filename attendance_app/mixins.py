from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Only logged-in staff (admins) may open these pages."""

    def test_func(self):
        return self.request.user.is_staff