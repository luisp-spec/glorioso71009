from django.contrib import admin

from .models import Event, ScheduleSlot

admin.site.register(ScheduleSlot)
admin.site.register(Event)
