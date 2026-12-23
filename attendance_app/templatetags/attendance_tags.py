from django import template

from ..models import Notification

register = template.Library()


@register.simple_tag
def unread_notifications(user):
    """Number of unread notifications for the navbar badge."""
    if not user.is_authenticated:
        return 0
    return Notification.objects.filter(employee__user=user, is_read=False).count()