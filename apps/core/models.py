from django.db import models
from django.utils import timezone


class TimeStamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SoftQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class SoftDeleteModel(TimeStamped):
    """Baja lógica: los registros no se borran, se marcan como inactivos."""
    is_active = models.BooleanField("Activo", default=True)
    deleted_at = models.DateTimeField(null=True, blank=True, editable=False)

    objects = SoftQuerySet.as_manager()

    class Meta:
        abstract = True

    def soft_delete(self):
        self.is_active = False
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_active", "deleted_at", "updated_at"])

    def restore(self):
        self.is_active = True
        self.deleted_at = None
        self.save(update_fields=["is_active", "deleted_at", "updated_at"])
