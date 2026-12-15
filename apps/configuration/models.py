from django.db import models


class Institution(models.Model):
    """Datos institucionales configurables (singleton). Los campos opcionales quedan vacíos
    hasta que la institución los proporcione: el sistema no inventa información."""
    name = models.CharField("Nombre", max_length=120, default="Glorioso 71009")
    level = models.CharField("Nivel educativo", max_length=60, default="Educación Primaria")
    locality = models.CharField("Localidad", max_length=80, default="Santa Lucía")
    province = models.CharField("Provincia", max_length=80, default="Lampa")
    department = models.CharField("Departamento", max_length=80, default="Puno")
    country = models.CharField("País", max_length=60, default="Perú")
    address = models.CharField("Dirección", max_length=200, blank=True)
    phone = models.CharField("Teléfono", max_length=30, blank=True)
    email = models.EmailField("Correo", blank=True)
    modular_code = models.CharField("Código modular", max_length=20, blank=True)
    ugel = models.CharField("UGEL", max_length=80, blank=True)
    director_name = models.CharField("Director(a)", max_length=120, blank=True)
    about = models.TextField("Presentación institucional", blank=True)
    mission = models.TextField("Misión", blank=True)
    vision = models.TextField("Visión", blank=True)
    latitude = models.DecimalField("Latitud (mapa)", max_digits=9, decimal_places=6, null=True, blank=True,
                                   help_text="Opcional. Si completa latitud y longitud se muestra un mapa en la página pública.")
    longitude = models.DecimalField("Longitud (mapa)", max_digits=9, decimal_places=6, null=True, blank=True)

    class Meta:
        verbose_name = "institución"
        verbose_name_plural = "institución"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def full_name(self):
        return f"I.E.P. {self.name}"
