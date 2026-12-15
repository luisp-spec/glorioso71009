import os

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User


class Command(BaseCommand):
    help = ("Crea el superadministrador a partir de DJANGO_SUPERUSER_USERNAME / _EMAIL / _PASSWORD "
            "(variables de entorno). No hace nada si ya existe. No hay contraseñas predeterminadas.")

    def handle(self, *args, **opts):
        u, e, p = (os.environ.get(k) for k in ("DJANGO_SUPERUSER_USERNAME", "DJANGO_SUPERUSER_EMAIL",
                                               "DJANGO_SUPERUSER_PASSWORD"))
        if not (u and p):
            self.stdout.write("Variables DJANGO_SUPERUSER_* no definidas: se omite la creación del superadministrador.")
            return
        if len(p) < 12:
            raise CommandError("La contraseña del superadministrador debe tener al menos 12 caracteres.")
        if User.objects.filter(username=u).exists():
            self.stdout.write(f"El usuario {u} ya existe.")
            return
        User.objects.create_superuser(u, e or "", p)
        self.stdout.write(self.style.SUCCESS(f"Superadministrador '{u}' creado."))
