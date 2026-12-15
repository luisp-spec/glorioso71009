from django.core.exceptions import ValidationError
from django.db import models

from apps.academics.models import AcademicYear, Area, Section
from apps.teachers.models import Teacher


class Weekday(models.IntegerChoices):
    MON = 1, "Lunes"
    TUE = 2, "Martes"
    WED = 3, "Miércoles"
    THU = 4, "Jueves"
    FRI = 5, "Viernes"


class ScheduleSlot(models.Model):
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="slots", verbose_name="Sección")
    weekday = models.PositiveSmallIntegerField("Día", choices=Weekday.choices)
    start_time = models.TimeField("Inicio")
    end_time = models.TimeField("Fin")
    area = models.ForeignKey(Area, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Área")
    teacher = models.ForeignKey(Teacher, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Docente")
    note = models.CharField("Nota (recreo, taller, etc.)", max_length=80, blank=True)

    class Meta:
        ordering = ["section", "weekday", "start_time"]
        verbose_name = "bloque horario"

    def __str__(self):
        return f"{self.section.label} {self.get_weekday_display()} {self.start_time:%H:%M}"

    def clean(self):
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError("La hora de fin debe ser posterior al inicio.")
        if self.section_id and self.start_time and self.end_time:
            clash = ScheduleSlot.objects.filter(
                section=self.section, weekday=self.weekday, start_time__lt=self.end_time,
                end_time__gt=self.start_time).exclude(pk=self.pk)
            if clash.exists():
                raise ValidationError("El bloque se cruza con otro de la misma sección.")


class EventType(models.TextChoices):
    ACTIVITY = "ACTIVIDAD", "Actividad"
    MEETING = "REUNION", "Reunión"
    INSTITUTIONAL = "INSTITUCIONAL", "Evento institucional"
    DATE = "FECHA", "Fecha importante"


class Event(models.Model):
    title = models.CharField("Título", max_length=150)
    event_type = models.CharField("Tipo", max_length=15, choices=EventType.choices, default=EventType.ACTIVITY)
    date = models.DateField("Fecha")
    end_date = models.DateField("Fecha de fin", null=True, blank=True)
    description = models.TextField("Descripción", blank=True)

    class Meta:
        ordering = ["date"]
        verbose_name = "evento"

    def __str__(self):
        return self.title

    def clean(self):
        if self.end_date and self.end_date < self.date:
            raise ValidationError("La fecha de fin no puede ser anterior a la de inicio.")
