from django.contrib.auth.decorators import login_required
from django.urls import path

from . import views

app_name = "reports"
urlpatterns = [
    path("reportes/", views.ReportCenter.as_view(), name="center"),
    path("reportes/descargar/<str:kind>.<str:fmt>", views.ReportDownload.as_view(), name="download"),
    path("reportes/ficha-estudiante/<int:pk>/", views.StudentFicha.as_view(), name="student_ficha"),
    path("reportes/ficha-matricula/<int:pk>/", views.EnrollmentFicha.as_view(), name="enrollment_ficha"),
    path("reportes/importar/estudiantes/", views.ImportStudents.as_view(), name="import_students"),
    path("reportes/importar/plantilla/", login_required(views.import_template), name="import_template"),
]
