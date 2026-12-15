from django.db import migrations

GRADES = [(1, "Primero"), (2, "Segundo"), (3, "Tercero"), (4, "Cuarto"), (5, "Quinto"), (6, "Sexto")]


def create_grades(apps, schema_editor):
    Grade = apps.get_model("academics", "Grade")
    for n, name in GRADES:
        Grade.objects.get_or_create(number=n, defaults={"name": f"{name} grado"})


class Migration(migrations.Migration):
    dependencies = [("academics", "0001_initial")]
    operations = [migrations.RunPython(create_grades, migrations.RunPython.noop)]
