from django.urls import path

from . import views

app_name = "core"
urlpatterns = [
    path("panel/", views.dashboard, name="dashboard"),
    path("panel/datos/", views.dashboard_data, name="dashboard_data"),
    path("api/buscar/", views.GlobalSearchAPI.as_view(), name="search"),
]
