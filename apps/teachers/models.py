import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.academics.models import Area, Section
from apps.core.models import SoftDeleteModel
from apps.students.models import DocType


class StaffType(models.TextChoices):
    TEACHER = "DOCENTE", "Docente"
    ADMIN = "ADMINISTRATIVO", "Personal administrativo"
    AUXILIARY = "AUXILIAR", "Auxiliar"
    DIRECTIVE = "DIRECTIVO", "Directivo"
    OTHER = "OTRO", "Otro"


class Employment(models.TextChoices):
    ACTIVE = "ACTIVO", "Activo"
    LEAVE = "LICENCIA", "Con licencia"
    ENDED = "CESADO", "Cesado"


class Teacher(SoftDeleteModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="teacher_profile", verbose_name="Usuario del sistema")
    staff_type = models.CharField("Tipo de personal", max_length=15, choices=StaffType.choices,
                                  default=StaffType.TEACHER)
    doc_type = models.CharField("Tipo de documento", max_length=5, choices=DocType.choices, default=DocType.DNI)
    doc_number = models.CharField("N.º de documento", max_length=20)
    first_name = models.CharField("Nombres", max_length=80)
    paternal_surname = models.CharField("Apellido paterno", max_length=60)
    maternal_surname = models.CharField("Apellido materno", max_length=60, blank=True)
    position = models.CharField("Cargo", max_length=80, blank=True)
    specialty = models.CharField("Especialidad", max_length=80, blank=True)
    phone = models.CharField("Teléfono", max_length=30, blank=True)
    email = models.EmailField("Correo", blank=True)
    employment_status = models.CharField("Estado laboral", max_length=10, choices=Employment.choices,
                                         default=Employment.ACTIVE)
    start_date = models.DateField("Fecha de ingreso", null=True, blank=True)
    photo = models.ImageField("Fotografía", upload_to="teachers/", blank=True)

    class Meta:
        ordering = ["paternal_surname", "first_name"]
        constraints = [models.UniqueConstraint(fields=["doc_type", "doc_number"], name="uniq_teacher_doc")]
        verbose_name = "docente / personal"
        verbose_name_plural = "docentes y personal"

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f"{self.paternal_surname} {self.maternal_surname} {self.first_name}".replace("  ", " ").strip()

    def clean(self):
        self.doc_number = (self.doc_number or "").strip().upper()
        if self.doc_type == DocType.DNI and not re.fullmatch(r"\d{8}", self.doc_number):
            raise ValidationError({"doc_number": "El DNI debe tener exactamente 8 dígitos."})

    def save(self, *args, **kwargs):
        self.doc_number = (self.doc_number or "").strip().upper()
        super().save(*args, **kwargs)


class TeachingAssignment(models.Model):
    """Asignación docente-sección(-área). Con `area` vacía se entiende que dicta todas las áreas
    (modalidad de aula única, habitual en primaria). Se conserva el historial con is_active."""
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="assignments", verbose_name="Docente")
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="assignments", verbose_name="Sección")
    area = models.ForeignKey(Area, null=True, blank=True, on_delete=models.CASCADE, verbose_name="Área (vacío = todas)")
    is_tutor = models.BooleanField("Tutor(a) de la sección", default=False)
    is_active = models.BooleanField("Vigente", default=True)
    start_date = models.DateField("Desde", null=True, blank=True)
    end_date = models.DateField("Hasta", null=True, blank=True)

    class Meta:
        ordering = ["section__grade__number", "section__letter", "teacher__paternal_surname"]
        constraints = [models.UniqueConstraint(fields=["teacher", "section", "area"], name="uniq_assignment")]
        verbose_name = "asignación docente"
        verbose_name_plural = "asignaciones docentes"

    def __str__(self):
        return f"{self.teacher} → {self.section.label} ({self.area or 'todas las áreas'})"
