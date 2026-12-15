from django.urls import path

from . import views

app_name = "schedules"
urlpatterns = [path("horarios/", views.WeeklySchedule.as_view(), name="weekly")] + views.urlpatterns
