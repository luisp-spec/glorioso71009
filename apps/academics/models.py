from django.core.exceptions import ValidationError
from django.db import models


class AcademicYear(models.Model):
    year = models.PositiveSmallIntegerField("Año escolar", unique=True)
    start_date = models.DateField("Inicio", null=True, blank=True)
    end_date = models.DateField("Fin", null=True, blank=True)
    is_current = models.BooleanField("Año vigente", default=False)

    class Meta:
        ordering = ["-year"]
        verbose_name = "año escolar"
        verbose_name_plural = "años escolares"

    def __str__(self):
        return str(self.year)

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError("La fecha de fin no puede ser anterior al inicio.")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_current:
            AcademicYear.objects.exclude(pk=self.pk).update(is_current=False)


class Period(models.Model):
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="periods",
                                      verbose_name="Año escolar")
    name = models.CharField("Nombre", max_length=40)
    order = models.PositiveSmallIntegerField("Orden", default=1)
    start_date = models.DateField("Inicio", null=True, blank=True)
    end_date = models.DateField("Fin", null=True, blank=True)

    class Meta:
        ordering = ["academic_year", "order"]
        constraints = [models.UniqueConstraint(fields=["academic_year", "order"], name="uniq_period_order")]
        verbose_name = "periodo"

    def __str__(self):
        return f"{self.name} {self.academic_year}"

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError("La fecha de fin no puede ser anterior al inicio.")


class Grade(models.Model):
    number = models.PositiveSmallIntegerField("Grado", unique=True)
    name = models.CharField("Nombre", max_length=30)

    class Meta:
        ordering = ["number"]
        verbose_name = "grado"

    def __str__(self):
        return self.name


class Section(models.Model):
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="sections",
                                      verbose_name="Año escolar")
    grade = models.ForeignKey(Grade, on_delete=models.PROTECT, related_name="sections", verbose_name="Grado")
    letter = models.CharField("Sección", max_length=2)
    capacity = models.PositiveSmallIntegerField("Capacidad", default=30)

    class Meta:
        ordering = ["academic_year", "grade__number", "letter"]
        constraints = [models.UniqueConstraint(fields=["academic_year", "grade", "letter"], name="uniq_section")]
        verbose_name = "sección"

    def __str__(self):
        return f"{self.grade.number}° {self.letter} ({self.academic_year})"

    @property
    def label(self):
        return f"{self.grade.number}° {self.letter}"

    def save(self, *args, **kwargs):
        self.letter = self.letter.strip().upper()
        super().save(*args, **kwargs)


class Area(models.Model):
    name = models.CharField("Área curricular", max_length=100, unique=True)
    order = models.PositiveSmallIntegerField("Orden", default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "área curricular"

    def __str__(self):
        return self.name


class Competency(models.Model):
    area = models.ForeignKey(Area, on_delete=models.CASCADE, related_name="competencies", verbose_name="Área")
    name = models.CharField("Competencia", max_length=250)
    order = models.PositiveSmallIntegerField("Orden", default=0)

    class Meta:
        ordering = ["area__order", "order", "id"]
        verbose_name = "competencia"
        verbose_name_plural = "competencias"

    def __str__(self):
        return self.name


class Capacity(models.Model):
    competency = models.ForeignKey(Competency, on_delete=models.CASCADE, related_name="capacities")
    name = models.CharField("Capacidad", max_length=250)

    class Meta:
        verbose_name = "capacidad"
        verbose_name_plural = "capacidades"

    def __str__(self):
        return self.name


class Performance(models.Model):
    competency = models.ForeignKey(Competency, on_delete=models.CASCADE, related_name="performances")
    grade = models.ForeignKey(Grade, on_delete=models.CASCADE, related_name="performances")
    description = models.TextField("Desempeño")

    class Meta:
        verbose_name = "desempeño"
        verbose_name_plural = "desempeños"

    def __str__(self):
        return f"{self.grade.number}° · {self.description[:60]}"
