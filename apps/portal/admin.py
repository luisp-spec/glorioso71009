from django.contrib import admin

from .models import Announcement, Consulta, PreEnrollmentRequest

admin.site.register(Announcement)
admin.site.register(Consulta)
admin.site.register(PreEnrollmentRequest)
