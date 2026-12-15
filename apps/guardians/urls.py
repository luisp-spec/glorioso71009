from django.urls import path

from . import views

app_name = "guardians"
urlpatterns = views.urlpatterns + [
    path("estudiantes/<int:student_id>/vincular-apoderado/", views.LinkGuardianView.as_view(), name="link"),
    path("vinculos/<int:pk>/quitar/", views.UnlinkGuardianView.as_view(), name="unlink"),
    path("familia/", views.PortalView.as_view(), name="portal"),
]
