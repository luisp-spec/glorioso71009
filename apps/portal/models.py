from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.academics.models import Grade


class Announcement(models.Model):
    """Anuncios y noticias públicas. Solo se muestran los publicados; el contenido lo redacta la institución."""
    title = models.CharField("Título", max_length=150)
    body = models.TextField("Contenido")
    published_on = models.DateField("Fecha", default=timezone.localdate)
    is_published = models.BooleanField("Publicado", default=True)

    class Meta:
        ordering = ["-published_on", "-id"]
        verbose_name = "anuncio"

    def __str__(self):
        return self.title


class Consulta(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDIENTE", "Pendiente"
        ANSWERED = "RESPONDIDA", "Respondida"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="consultas")
    subject = models.CharField("Asunto", max_length=120)
    message = models.TextField("Consulta", max_length=1200)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    response = models.TextField("Respuesta", blank=True)
    responded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="+", editable=False)
    responded_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "consulta"

    def __str__(self):
        return f"{self.subject} ({self.user})"


class PreEnrollmentRequest(models.Model):
    """Solicitud de pre-inscripción hecha desde la página web. No es una matrícula: el personal la revisa."""
    class Status(models.TextChoices):
        PENDING = "PENDIENTE", "Pendiente"
        DONE = "ATENDIDA", "Atendida (matriculado)"
        REJECTED = "RECHAZADA", "Rechazada"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="preinscripciones")
    applicant_name = models.CharField("Nombre del apoderado", max_length=150)
    applicant_doc = models.CharField("Documento del apoderado", max_length=20, blank=True)
    phone = models.CharField("Teléfono de contacto", max_length=30)
    child_first_name = models.CharField("Nombres del estudiante", max_length=80)
    child_paternal = models.CharField("Apellido paterno", max_length=60)
    child_maternal = models.CharField("Apellido materno", max_length=60, blank=True)
    child_doc = models.CharField("Documento del estudiante (DNI)", max_length=20, blank=True)
    child_birth_date = models.DateField("Fecha de nacimiento")
    child_sex = models.CharField("Sexo", max_length=1, choices=[("M", "Masculino"), ("F", "Femenino")])
    desired_grade = models.ForeignKey(Grade, on_delete=models.PROTECT, verbose_name="Grado al que postula")
    notes = models.TextField("Comentarios", blank=True, max_length=600)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "solicitud de pre-inscripción"
        verbose_name_plural = "solicitudes de pre-inscripción"

    def __str__(self):
        return f"{self.child_paternal} {self.child_first_name} → {self.desired_grade}"
