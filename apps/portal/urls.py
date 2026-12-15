from django.urls import path

from . import views

app_name = "portal"
urlpatterns = [
    path("anuncios/", views.AnnouncementList.as_view(), name="announcements"),
    path("anuncios/<int:pk>/", views.AnnouncementDetail.as_view(), name="announcement"),
    path("plano/", views.plan, name="plan"),
    path("mi-cuenta/", views.AccountView.as_view(), name="account"),
    path("mi-cuenta/solicitar-acceso/", views.RequestAccess.as_view(), name="request_access"),
    path("consultas/", views.ConsultaView.as_view(), name="consultas"),
    path("preinscripcion/", views.PreEnrollmentView.as_view(), name="preinscripcion"),
    path("panel/consultas/", views.StaffConsultas.as_view(), name="staff_consultas"),
    path("panel/preinscripciones/", views.StaffPreEnrollments.as_view(), name="staff_pre"),
] + views.announcement_urls
