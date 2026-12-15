import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import SoftDeleteModel
from apps.students.models import DocType, Student


class Guardian(SoftDeleteModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="guardian_profile", verbose_name="Usuario del portal familiar")
    doc_type = models.CharField("Tipo de documento", max_length=5, choices=DocType.choices, default=DocType.DNI)
    doc_number = models.CharField("N.º de documento", max_length=20, blank=True)
    first_name = models.CharField("Nombres", max_length=80)
    paternal_surname = models.CharField("Apellido paterno", max_length=60)
    maternal_surname = models.CharField("Apellido materno", max_length=60, blank=True)
    phone = models.CharField("Teléfono", max_length=30, blank=True)
    address = models.CharField("Dirección", max_length=200, blank=True)
    students = models.ManyToManyField(Student, through="StudentGuardian", related_name="guardians")

    class Meta:
        ordering = ["paternal_surname", "first_name"]
        constraints = [models.UniqueConstraint(
            fields=["doc_type", "doc_number"], condition=~models.Q(doc_number=""), name="uniq_guardian_doc")]
        verbose_name = "apoderado"

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f"{self.paternal_surname} {self.maternal_surname} {self.first_name}".replace("  ", " ").strip()

    def clean(self):
        self.doc_number = (self.doc_number or "").strip().upper()
        if self.doc_number and self.doc_type == DocType.DNI and not re.fullmatch(r"\d{8}", self.doc_number):
            raise ValidationError({"doc_number": "El DNI debe tener exactamente 8 dígitos."})

    def save(self, *args, **kwargs):
        self.doc_number = (self.doc_number or "").strip().upper()
        super().save(*args, **kwargs)


class Relationship(models.TextChoices):
    FATHER = "PADRE", "Padre"
    MOTHER = "MADRE", "Madre"
    TUTOR = "TUTOR", "Tutor legal"
    GRANDPARENT = "ABUELO", "Abuelo/a"
    SIBLING = "HERMANO", "Hermano/a"
    OTHER = "OTRO", "Otro"


class StudentGuardian(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="guardian_links")
    guardian = models.ForeignKey(Guardian, on_delete=models.CASCADE, related_name="student_links")
    relationship = models.CharField("Parentesco", max_length=10, choices=Relationship.choices)
    is_primary = models.BooleanField("Responsable principal", default=False)
    is_authorized = models.BooleanField("Autorizado a ver información", default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["student", "guardian"], name="uniq_student_guardian")]
        verbose_name = "vínculo estudiante-apoderado"

    def __str__(self):
        return f"{self.guardian} → {self.student} ({self.get_relationship_display()})"
