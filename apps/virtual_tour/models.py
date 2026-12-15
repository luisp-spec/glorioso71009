from django.db import models


class TourPoint(models.Model):
    """Texto de cada punto del recorrido (editable). La posición 3D de cada punto está en school3d.js."""
    key = models.SlugField("Clave", unique=True)
    title = models.CharField("Título", max_length=80)
    description = models.TextField("Descripción")
    order = models.PositiveSmallIntegerField("Orden", default=0)
    is_conceptual = models.BooleanField(
        "Representación conceptual", default=False,
        help_text="Marque si el ambiente no está reconstruido a partir de fotografías reales.")

    class Meta:
        ordering = ["order"]
        verbose_name = "punto del recorrido"
        verbose_name_plural = "puntos del recorrido"

    def __str__(self):
        return self.title
