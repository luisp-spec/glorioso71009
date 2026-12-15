from django.urls import path

from . import views

app_name = "academics"
urlpatterns = [path("academico/", views.AcademicsHome.as_view(), name="home")] + views.urlpatterns
