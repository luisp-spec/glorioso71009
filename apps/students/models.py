import re
from datetime import date

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Upper

from apps.core.models import SoftDeleteModel


class DocType(models.TextChoices):
    DNI = "DNI", "DNI"
    CE = "CE", "Carné de extranjería"
    OTHER = "OTRO", "Otro documento"


class Student(SoftDeleteModel):
    doc_type = models.CharField("Tipo de documento", max_length=5, choices=DocType.choices, default=DocType.DNI)
    doc_number = models.CharField("N.º de documento", max_length=20)
    first_name = models.CharField("Nombres", max_length=80)
    paternal_surname = models.CharField("Apellido paterno", max_length=60)
    maternal_surname = models.CharField("Apellido materno", max_length=60, blank=True)
    birth_date = models.DateField("Fecha de nacimiento")
    sex = models.CharField("Sexo", max_length=1, choices=[("M", "Masculino"), ("F", "Femenino")])
    address = models.CharField("Dirección", max_length=200, blank=True)
    phone = models.CharField("Teléfono de contacto", max_length=30, blank=True)
    photo = models.ImageField("Fotografía", upload_to="students/", blank=True)

    class Meta:
        ordering = ["paternal_surname", "maternal_surname", "first_name"]
        constraints = [models.UniqueConstraint(fields=["doc_type", "doc_number"], name="uniq_student_doc")]
        indexes = [models.Index(fields=["paternal_surname", "maternal_surname", "first_name"])]
        verbose_name = "estudiante"

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f"{self.paternal_surname} {self.maternal_surname} {self.first_name}".replace("  ", " ").strip()

    @property
    def age(self):
        t = date.today()
        b = self.birth_date
        return t.year - b.year - ((t.month, t.day) < (b.month, b.day))

    def clean(self):
        self.doc_number = (self.doc_number or "").strip().upper()
        if self.doc_type == DocType.DNI and not re.fullmatch(r"\d{8}", self.doc_number):
            raise ValidationError({"doc_number": "El DNI debe tener exactamente 8 dígitos."})
        if self.birth_date and self.birth_date > date.today():
            raise ValidationError({"birth_date": "La fecha de nacimiento no puede ser futura."})

    def save(self, *args, **kwargs):
        self.doc_number = (self.doc_number or "").strip().upper()
        for f in ("first_name", "paternal_surname", "maternal_surname"):
            setattr(self, f, (getattr(self, f) or "").strip())
        super().save(*args, **kwargs)
