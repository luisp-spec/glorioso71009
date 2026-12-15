from django.urls import path

from . import views

app_name = "attendance"
urlpatterns = [
    path("asistencia/", views.DailyAttendance.as_view(), name="daily"),
    path("asistencia/mensual/", views.MonthlyAttendance.as_view(), name="monthly"),
]
