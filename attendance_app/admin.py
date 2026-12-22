from django.apps import apps
from django.contrib import admin

# Register every model in this app so it appears in the admin page
for model in apps.get_app_config('attendance_app').get_models():
    admin.site.register(model)