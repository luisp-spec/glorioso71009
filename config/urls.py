from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path

from apps.core import views as core_views

handler403 = "apps.core.views.error_403"

urlpatterns = [
    path("administracion-django/", admin.site.urls),
    path("", include("apps.virtual_tour.urls")),
    path("", include("apps.accounts.urls")),
    path("", include("apps.core.urls")),
    path("", include("apps.audit.urls")),
    path("", include("apps.configuration.urls")),
    path("", include("apps.academics.urls")),
    path("", include("apps.students.urls")),
    path("", include("apps.guardians.urls")),
    path("", include("apps.teachers.urls")),
    path("", include("apps.enrollment.urls")),
    path("", include("apps.evaluations.urls")),
    path("", include("apps.attendance.urls")),
    path("", include("apps.schedules.urls")),
    path("", include("apps.library.urls")),
    path("", include("apps.notifications.urls")),
    path("", include("apps.reports.urls")),
    path("", include("apps.portal.urls")),
    # Archivos subidos: solo para usuarios autenticados
    re_path(r"^archivos/(?P<path>.+)$", core_views.protected_media, name="media"),
]
