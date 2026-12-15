from django.urls import path

from . import views

app_name = "students"
urlpatterns = [
    path("estudiantes/", views.StudentList.as_view(), name="student_list"),
    path("estudiantes/nuevo/", views.StudentCreate.as_view(), name="student_create"),
    path("estudiantes/<int:pk>/", views.StudentDetail.as_view(), name="student_detail"),
    path("estudiantes/<int:pk>/editar/", views.StudentUpdate.as_view(), name="student_edit"),
    path("estudiantes/<int:pk>/baja/", views.StudentDelete.as_view(), name="student_delete"),
    path("estudiantes/<int:pk>/restaurar/", views.StudentRestore.as_view(), name="student_restore"),
]
