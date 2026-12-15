from django.urls import path

from . import views

app_name = "audit"
urlpatterns = [path("auditoria/", views.AuditListView.as_view(), name="list")]
