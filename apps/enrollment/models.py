from django.core.exceptions import ValidationError
from django.db import models

from apps.academics.models import AcademicYear, Section
from apps.students.models import Student


class EnrollmentType(models.TextChoices):
    NEW = "NUEVO", "Nuevo ingreso"
    RATIFICATION = "RATIFICACION", "Ratificación"
    CONTINUITY = "CONTINUIDAD", "Continuidad"
    TRANSFER_IN = "TRASLADO", "Traslado de otra institución"


class EnrollmentStatus(models.TextChoices):
    ACTIVE = "ACTIVA", "Activa"
    WITHDRAWN = "RETIRADA", "Retirada"
    TRANSFERRED = "TRASLADADA", "Trasladada a otra institución"


class Enrollment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="enrollments", verbose_name="Estudiante")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT, related_name="enrollments",
                                      verbose_name="Año escolar")
    section = models.ForeignKey(Section, on_delete=models.PROTECT, related_name="enrollments", verbose_name="Sección")
    enrollment_type = models.CharField("Tipo de matrícula", max_length=15, choices=EnrollmentType.choices,
                                       default=EnrollmentType.NEW)
    status = models.CharField("Estado", max_length=12, choices=EnrollmentStatus.choices,
                              default=EnrollmentStatus.ACTIVE)
    enrolled_on = models.DateField("Fecha de matrícula")
    origin_school = models.CharField("Institución de procedencia", max_length=150, blank=True)
    observations = models.TextField("Observaciones", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-academic_year__year", "section__grade__number", "section__letter", "student__paternal_surname"]
        constraints = [models.UniqueConstraint(fields=["student", "academic_year"], name="uniq_enrollment_year")]
        indexes = [models.Index(fields=["academic_year", "status"])]
        verbose_name = "matrícula"

    def __str__(self):
        return f"{self.student} · {self.section.label} · {self.academic_year}"

    def clean(self):
        if self.section_id and self.academic_year_id and self.section.academic_year_id != self.academic_year_id:
            raise ValidationError({"section": "La sección no pertenece al año escolar seleccionado."})
        if self.section_id and self.status == EnrollmentStatus.ACTIVE:
            taken = self.section.enrollments.filter(status=EnrollmentStatus.ACTIVE).exclude(pk=self.pk).count()
            if taken >= self.section.capacity:
                raise ValidationError({"section": f"La sección {self.section.label} alcanzó su capacidad ({self.section.capacity})."})
