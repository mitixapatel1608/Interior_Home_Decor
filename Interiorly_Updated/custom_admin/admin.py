from django.contrib import admin
from django.apps import apps

# Register the project's existing models in Django's built-in admin, if not already registered.
try:
    config = apps.get_app_config("myapp")
    for model in config.get_models():
        try:
            admin.site.register(model)
        except admin.sites.AlreadyRegistered:
            pass
except LookupError:
    pass

admin.site.site_header = "Interiorly Home Decor | Administration"
admin.site.site_title = "Interiorly Admin"
admin.site.index_title = "Manage your interior design platform"
