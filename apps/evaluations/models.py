from django.conf import settings
from django.db import models

from apps.academics.models import Area, Competency, Period
from apps.enrollment.models import Enrollment


class Level(models.TextChoices):
    AD = "AD", "AD · Logro destacado"
    A = "A", "A · Logro esperado"
    B = "B", "B · En proceso"
    C = "C", "C · En inicio"


class Evaluation(models.Model):
    """Calificación cualitativa por competencia (escala AD/A/B/C). No se calculan promedios numéricos."""
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="evaluations")
    competency = models.ForeignKey(Competency, on_delete=models.PROTECT, related_name="evaluations")
    period = models.ForeignKey(Period, on_delete=models.PROTECT, related_name="evaluations")
    level = models.CharField("Nivel de logro", max_length=2, choices=Level.choices)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["enrollment", "competency", "period"], name="uniq_evaluation")]
        indexes = [models.Index(fields=["period", "level"])]
        verbose_name = "evaluación"

    def __str__(self):
        return f"{self.enrollment.student} · {self.competency} · {self.level}"


class AreaConclusion(models.Model):
    """Conclusión descriptiva por área y periodo."""
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="conclusions")
    area = models.ForeignKey(Area, on_delete=models.PROTECT)
    period = models.ForeignKey(Period, on_delete=models.PROTECT)
    text = models.TextField("Conclusión descriptiva", blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["enrollment", "area", "period"], name="uniq_conclusion")]
