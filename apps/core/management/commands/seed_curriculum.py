from django.core.management.base import BaseCommand

from apps.academics.models import Area, Competency

# Estructura base del Currículo Nacional (Educación Primaria). Es editable desde el sistema:
# VERIFIQUE contra la versión vigente del CNEB / Programa Curricular de Primaria del MINEDU.
CURRICULUM = {
    "Personal Social": [
        "Construye su identidad", "Convive y participa democráticamente en la búsqueda del bien común",
        "Construye interpretaciones históricas", "Gestiona responsablemente el espacio y el ambiente",
        "Gestiona responsablemente los recursos económicos"],
    "Educación Física": [
        "Se desenvuelve de manera autónoma a través de su motricidad", "Asume una vida saludable",
        "Interactúa a través de sus habilidades sociomotrices"],
    "Comunicación": [
        "Se comunica oralmente en su lengua materna", "Lee diversos tipos de textos escritos en su lengua materna",
        "Escribe diversos tipos de textos en su lengua materna"],
    "Arte y Cultura": [
        "Aprecia de manera crítica manifestaciones artístico-culturales", "Crea proyectos desde los lenguajes artísticos"],
    "Castellano como segunda lengua": [
        "Se comunica oralmente en castellano como segunda lengua",
        "Lee diversos tipos de textos escritos en castellano como segunda lengua",
        "Escribe diversos tipos de textos en castellano como segunda lengua"],
    "Inglés": [
        "Se comunica oralmente en inglés como lengua extranjera",
        "Lee diversos tipos de textos escritos en inglés como lengua extranjera",
        "Escribe diversos tipos de textos en inglés como lengua extranjera"],
    "Matemática": [
        "Resuelve problemas de cantidad", "Resuelve problemas de regularidad, equivalencia y cambio",
        "Resuelve problemas de forma, movimiento y localización",
        "Resuelve problemas de gestión de datos e incertidumbre"],
    "Ciencia y Tecnología": [
        "Indaga mediante métodos científicos para construir sus conocimientos",
        "Explica el mundo físico basándose en conocimientos sobre los seres vivos, materia y energía, biodiversidad, Tierra y universo",
        "Diseña y construye soluciones tecnológicas para resolver problemas de su entorno"],
    "Educación Religiosa": [
        "Construye su identidad como persona humana, amada por Dios, digna, libre y trascendente",
        "Asume la experiencia del encuentro personal y comunitario con Dios en su proyecto de vida"],
}


class Command(BaseCommand):
    help = "Carga las áreas y competencias base de Educación Primaria (idempotente)."

    def handle(self, *args, **opts):
        n = 0
        for i, (area, comps) in enumerate(CURRICULUM.items(), 1):
            a, _ = Area.objects.get_or_create(name=area, defaults={"order": i})
            for j, c in enumerate(comps, 1):
                _, created = Competency.objects.get_or_create(area=a, name=c, defaults={"order": j})
                n += created
        self.stdout.write(self.style.SUCCESS(f"Áreas: {Area.objects.count()} · competencias nuevas: {n}"))
