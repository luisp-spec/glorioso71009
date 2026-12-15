from django.urls import path

from . import views

app_name = "virtual_tour"
urlpatterns = [
    path("", views.home, name="home"),
    path("recorrido/", views.tour, name="tour"),
    path("recorrido/puntos.json", views.points_api, name="points"),
]
