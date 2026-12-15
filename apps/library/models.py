from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.students.models import Student


class Book(models.Model):
    inventory_code = models.CharField("Código de inventario", max_length=30, unique=True)
    title = models.CharField("Título", max_length=200)
    author = models.CharField("Autor", max_length=150, blank=True)
    category = models.CharField("Clasificación", max_length=80, blank=True)
    publisher = models.CharField("Editorial", max_length=100, blank=True)
    year = models.PositiveSmallIntegerField("Año de edición", null=True, blank=True)
    copies = models.PositiveSmallIntegerField("Ejemplares", default=1)
    location = models.CharField("Ubicación", max_length=60, blank=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "libro"

    def __str__(self):
        return f"{self.title} [{self.inventory_code}]"

    @property
    def on_loan(self):
        return self.loans.filter(returned_at__isnull=True).count()

    @property
    def available(self):
        return max(self.copies - self.on_loan, 0)


class Loan(models.Model):
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name="loans", verbose_name="Libro")
    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="loans", verbose_name="Estudiante")
    loaned_at = models.DateField("Fecha de préstamo", default=timezone.localdate)
    due_date = models.DateField("Fecha de devolución prevista")
    returned_at = models.DateField("Devuelto el", null=True, blank=True)
    notes = models.CharField("Observaciones", max_length=200, blank=True)
    registered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, editable=False)

    class Meta:
        ordering = ["-loaned_at", "-id"]
        verbose_name = "préstamo"

    def __str__(self):
        return f"{self.book.title} → {self.student}"

    @property
    def is_overdue(self):
        return self.returned_at is None and self.due_date < timezone.localdate()

    def clean(self):
        if self.due_date and self.loaned_at and self.due_date < self.loaned_at:
            raise ValidationError("La devolución prevista no puede ser anterior al préstamo.")
        if not self.pk and self.book_id and self.book.available < 1:
            raise ValidationError("No hay ejemplares disponibles de este libro.")
