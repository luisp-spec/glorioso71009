from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models

from .roles import Role


class Status(models.TextChoices):
    PENDING = "PENDIENTE", "Pendiente de aprobación"
    APPROVED = "APROBADO", "Aprobado"
    REJECTED = "RECHAZADO", "Rechazado"


class AppUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra):
        extra.setdefault("role", Role.SUPERADMIN)
        extra.setdefault("status", Status.APPROVED)
        return super().create_superuser(username, email, password, **extra)


class User(AbstractUser):
    role = models.CharField("Rol", max_length=20, choices=Role.choices, default=Role.NONE)
    status = models.CharField("Estado", max_length=12, choices=Status.choices, default=Status.PENDING)

    objects = AppUserManager()

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def save(self, *args, **kwargs):
        # Un superusuario de Django siempre es SUPERADMIN aprobado; y el rol SUPERADMIN
        # solo existe para superusuarios (se crean por línea de comandos).
        if self.is_superuser:
            self.role = Role.SUPERADMIN
            self.status = Status.APPROVED
        elif self.role == Role.SUPERADMIN:
            self.role = Role.NONE
        super().save(*args, **kwargs)

    @property
    def is_superadmin(self):
        return self.role == Role.SUPERADMIN

    @property
    def is_readonly(self):
        return self.role == Role.EVALUATOR

    @property
    def display_name(self):
        return self.get_full_name() or self.username
