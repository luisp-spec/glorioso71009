from django.db import migrations

POINTS = [
    ("fachada", "Fachada principal", False,
     "Edificio de dos niveles con ventanales de retícula fina, paramento crema, franja rojiza y el rótulo institucional, "
     "tomado de la fotografía de referencia de la fachada."),
    ("acceso", "Acceso institucional", False,
     "Ingreso desde la calle a través del cerco perimetral: muro bajo de piedra, columnas amarillas y malla metálica. "
     "La posición exacta del portón es aproximada."),
    ("patio", "Patio central", False,
     "Espacio abierto rodeado por las edificaciones de techo rojizo, como se observa en la vista aérea de referencia."),
    ("cancha", "Cancha deportiva", False,
     "Losa multiusos con trazado de básquet en el interior del patio. Los colores y medidas son referenciales."),
    ("aulas", "Aulas", True,
     "Ambientes de enseñanza distribuidos en las alas del edificio. Representación conceptual: no se dispone de "
     "fotografías interiores ni de la distribución exacta."),
    ("direccion", "Dirección", True,
     "Ambiente administrativo. Su ubicación en el modelo es conceptual y no corresponde necesariamente al plano real."),
    ("biblioteca", "Biblioteca", True,
     "Espacio de lectura y préstamo de materiales. Ubicación y distribución conceptuales."),
    ("sala_profesores", "Sala de profesores", True,
     "Ambiente de trabajo docente. Ubicación y distribución conceptuales."),
    ("areas_comunes", "Áreas comunes", True,
     "Circulaciones y espacios compartidos alrededor del patio. Representación conceptual."),
]


def create_points(apps, schema_editor):
    TourPoint = apps.get_model("virtual_tour", "TourPoint")
    for i, (key, title, concept, desc) in enumerate(POINTS, 1):
        TourPoint.objects.get_or_create(key=key, defaults={
            "title": title, "description": desc, "order": i, "is_conceptual": concept})


class Migration(migrations.Migration):
    dependencies = [("virtual_tour", "0001_initial")]
    operations = [migrations.RunPython(create_points, migrations.RunPython.noop)]
