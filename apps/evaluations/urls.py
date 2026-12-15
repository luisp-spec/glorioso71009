from django.urls import path

from . import views

app_name = "evaluations"
urlpatterns = [path("evaluaciones/", views.EvaluationGrid.as_view(), name="grid")]
