from django.urls import path

from . import views

app_name = "enrollment"
urlpatterns = [
    path("matriculas/", views.EnrollmentList.as_view(), name="list"),
    path("matriculas/rapida/", views.QuickEnrollment.as_view(), name="quick"),
    path("matriculas/nueva/", views.EnrollmentCreate.as_view(), name="create"),
    path("matriculas/<int:pk>/editar/", views.EnrollmentUpdate.as_view(), name="edit"),
]
