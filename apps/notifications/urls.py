from django.urls import path

from . import views

app_name = "notifications"
urlpatterns = [path("notificaciones/", views.notification_list, name="list")]
