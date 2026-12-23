from django.contrib import messages
from django.urls import reverse

from .mixins import StaffRequiredMixin


class CrudFormMixin(StaffRequiredMixin):
    """Shared behaviour for add/edit pages: title, message, redirect."""
    template_name = 'attendance/crud_form.html'
    title = ''
    success_url_name = ''
    success_message = 'Saved.'

    def get_success_url(self):
        return reverse(self.success_url_name)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = self.title
        context['cancel_url'] = self.get_success_url()
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, self.success_message)
        return response


class CrudDeleteMixin(StaffRequiredMixin):
    """Shared behaviour for delete confirmation pages."""
    template_name = 'attendance/crud_confirm_delete.html'
    success_url_name = ''
    warning = ''

    def get_label(self):
        """Text shown for the object being deleted. Override for nicer wording."""
        return str(self.object)

    def get_success_url(self):
        return reverse(self.success_url_name)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['label'] = self.get_label()
        context['warning'] = self.warning
        context['cancel_url'] = self.get_success_url()
        return context

    def form_valid(self, form):
        label = self.get_label()
        response = super().form_valid(form)
        messages.success(self.request, f'{label} was deleted.')
        return response