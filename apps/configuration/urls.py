from django.urls import path

from . import views

app_name = "configuration"
urlpatterns = [
    path("configuracion/", views.InstitutionUpdateView.as_view(), name="institution"),
    path("configuracion/respaldo/", views.BackupView.as_view(), name="backup"),
]
