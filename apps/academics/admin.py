from django.contrib import admin

from . import models

for m in (models.AcademicYear, models.Period, models.Grade, models.Section, models.Area,
          models.Competency, models.Capacity, models.Performance):
    admin.site.register(m)
