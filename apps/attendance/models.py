from django.conf import settings
from django.db import models

from apps.enrollment.models import Enrollment


class AttStatus(models.TextChoices):
    PRESENT = "P", "Asistió"
    LATE = "T", "Tardanza"
    ABSENT = "F", "Faltó"
    JUSTIFIED = "J", "Falta justificada"


class Attendance(models.Model):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="attendances")
    date = models.DateField("Fecha", db_index=True)
    status = models.CharField("Estado", max_length=1, choices=AttStatus.choices)
    observation = models.CharField("Observación / justificación", max_length=200, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["enrollment", "date"], name="uniq_attendance_day")]
        indexes = [models.Index(fields=["date", "status"])]
        verbose_name = "asistencia"

    def __str__(self):
        return f"{self.enrollment.student} {self.date} {self.status}"
