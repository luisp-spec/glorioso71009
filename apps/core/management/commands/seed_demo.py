import random
from datetime import date, timedelta

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.academics.models import AcademicYear, Area, Competency, Grade, Period, Section
from apps.accounts.models import User
from apps.accounts.roles import Role
from apps.attendance.models import Attendance
from apps.enrollment.models import Enrollment
from apps.evaluations.models import AreaConclusion, Evaluation
from apps.guardians.models import Guardian, StudentGuardian
from apps.library.models import Book, Loan
from apps.schedules.models import Event, ScheduleSlot
from apps.students.models import Student
from apps.teachers.models import Teacher, TeachingAssignment

FIRST_M = ["Luis", "Marco", "Diego", "Joel", "Kevin", "Brayan", "Rodrigo", "Elías", "Mateo", "Santiago", "Adrián", "Nelson"]
FIRST_F = ["Ana", "Lucía", "Rosa", "Camila", "Valeria", "Milagros", "Sofía", "Yesenia", "Daniela", "Noemí", "Brenda", "Lidia"]
SURNAMES = ["Quispe", "Mamani", "Condori", "Huanca", "Apaza", "Flores", "Choque", "Ccori", "Cutipa", "Layme",
            "Paredes", "Machaca", "Ramos", "Coaquira", "Pari", "Ticona", "Yucra", "Calsin", "Vilca", "Salas"]


class Command(BaseCommand):
    help = ("Carga DATOS COMPLETAMENTE FICTICIOS para probar el sistema y crea cuentas de demostración. "
            "La contraseña se indica con --password (no hay contraseñas predeterminadas).")

    def add_arguments(self, p):
        p.add_argument("--password", required=True, help="Contraseña para las cuentas demo (mín. 10 caracteres)")
        p.add_argument("--per-section", type=int, default=10)

    @transaction.atomic
    def handle(self, *a, **o):
        pw = o["password"]
        if len(pw) < 10:
            raise CommandError("Use una contraseña de al menos 10 caracteres.")
        if Student.objects.filter(doc_number__startswith="DEMO-").exists():
            self.stdout.write("Los datos de demostración ya existen. No se hace nada.")
            return
        rnd = random.Random(71009)
        call_command("seed_curriculum", verbosity=0)
        today = timezone.localdate()
        year, _ = AcademicYear.objects.get_or_create(year=today.year, defaults={
            "start_date": date(today.year, 3, 16), "end_date": date(today.year, 12, 19), "is_current": True})
        if not year.is_current:
            year.is_current = True
            year.save()
        bounds = [(3, 16, 5, 22), (5, 26, 8, 1), (8, 11, 10, 17), (10, 20, 12, 19)]
        for i, b in enumerate(bounds, 1):
            Period.objects.get_or_create(academic_year=year, order=i, defaults={
                "name": f"Bimestre {'I' * i if i < 4 else 'IV'}", "start_date": date(today.year, b[0], b[1]),
                "end_date": date(today.year, b[2], b[3])})
        periods = list(year.periods.order_by("order"))
        sections = []
        for g in Grade.objects.all():
            for letter in ("A", "B"):
                sections.append(Section.objects.get_or_create(academic_year=year, grade=g, letter=letter,
                                                              defaults={"capacity": 30})[0])
        # personal
        teachers = []
        for i, s in enumerate(sections):
            t = Teacher.objects.create(
                doc_type="OTRO", doc_number=f"DEMO-D{i + 1:03d}", first_name=rnd.choice(FIRST_F + FIRST_M),
                paternal_surname=rnd.choice(SURNAMES), maternal_surname=rnd.choice(SURNAMES),
                staff_type="DOCENTE", position="Docente de aula", phone=f"999-000-{100 + i}")
            TeachingAssignment.objects.create(teacher=t, section=s, area=None, is_tutor=True)
            teachers.append(t)
        for j, (stype, pos) in enumerate([("DIRECTIVO", "Director (demo)"), ("ADMINISTRATIVO", "Secretaría (demo)"),
                                          ("AUXILIAR", "Auxiliar de educación (demo)")]):
            Teacher.objects.create(doc_type="OTRO", doc_number=f"DEMO-P{j + 1:03d}", first_name=rnd.choice(FIRST_F),
                                   paternal_surname=rnd.choice(SURNAMES), maternal_surname=rnd.choice(SURNAMES),
                                   staff_type=stype, position=pos)
        # estudiantes, apoderados y matrículas
        n = 0
        enrs = []
        guardians = []
        for s in sections:
            for _ in range(o["per_section"]):
                n += 1
                sex = rnd.choice("MF")
                age = 5 + s.grade.number
                bd = date(today.year - age, rnd.randint(1, 12), rnd.randint(1, 28))
                st = Student.objects.create(
                    doc_type="OTRO", doc_number=f"DEMO-{n:04d}", first_name=rnd.choice(FIRST_M if sex == "M" else FIRST_F),
                    paternal_surname=rnd.choice(SURNAMES), maternal_surname=rnd.choice(SURNAMES), birth_date=bd, sex=sex)
                g = Guardian.objects.create(doc_type="OTRO", doc_number=f"DEMO-A{n:04d}", first_name=rnd.choice(FIRST_F + FIRST_M),
                                            paternal_surname=st.paternal_surname, maternal_surname=rnd.choice(SURNAMES),
                                            phone=f"999-111-{n:04d}")
                StudentGuardian.objects.create(student=st, guardian=g, relationship=rnd.choice(["MADRE", "PADRE"]),
                                               is_primary=True)
                guardians.append(g)
                enrs.append(Enrollment.objects.create(
                    student=st, academic_year=year, section=s, enrollment_type=rnd.choice(["NUEVO", "RATIFICACION", "CONTINUIDAD"]),
                    enrolled_on=date(today.year, 3, 1)))
        # asistencia de los últimos días hábiles
        days, d = [], today
        while len(days) < 20:
            if d.weekday() < 5 and d >= date(today.year, 3, 16):
                days.append(d)
            d -= timedelta(days=1)
            if d.year < today.year:
                break
        att = [Attendance(enrollment=e, date=day, status=rnd.choices("PTFJ", [88, 4, 5, 3])[0]) for e in enrs for day in days]
        Attendance.objects.bulk_create(att)
        # evaluaciones (primeros dos periodos)
        comps = list(Competency.objects.all())
        ev = [Evaluation(enrollment=e, competency=c, period=p, level=rnd.choices(["AD", "A", "B", "C"], [10, 50, 30, 10])[0])
              for e in enrs for c in comps for p in periods[:2]]
        Evaluation.objects.bulk_create(ev, batch_size=2000)
        # horarios y eventos
        areas = list(Area.objects.all())
        blocks = [("08:00", "09:30"), ("09:45", "11:15"), ("11:30", "13:00")]
        slots = []
        for si, s in enumerate(sections):
            for wd in range(1, 6):
                for bi, (a, b) in enumerate(blocks):
                    slots.append(ScheduleSlot(section=s, weekday=wd, start_time=a, end_time=b,
                                              area=areas[(wd + bi + si) % len(areas)], teacher=teachers[si]))
        ScheduleSlot.objects.bulk_create(slots)
        for i, (title, kind) in enumerate([("Reunión de docentes (demo)", "REUNION"), ("Día del logro (demo)", "INSTITUCIONAL"),
                                           ("Entrega de informes (demo)", "FECHA"), ("Actividad deportiva (demo)", "ACTIVIDAD")]):
            Event.objects.create(title=title, event_type=kind, date=today + timedelta(days=7 * (i + 1)))
        # biblioteca
        books = [Book.objects.create(inventory_code=f"DEMO-L{i:03d}", title=t, author="Autor ficticio", category=c, copies=3)
                 for i, (t, c) in enumerate([("Cuentos para leer en clase (demo)", "Literatura infantil"),
                                             ("Atlas escolar (demo)", "Consulta"), ("Matemática divertida (demo)", "Matemática"),
                                             ("El huerto escolar (demo)", "Ciencias"), ("Diccionario escolar (demo)", "Consulta")], 1)]
        for i in range(4):
            Loan.objects.create(book=books[i], student=enrs[i * 7].student, due_date=today + timedelta(days=7 - i * 5))
        # portal público (anuncios ficticios)
        from apps.portal.models import Announcement
        for t, b in [("Reunión de padres de familia (demo)", "Anuncio ficticio de demostración para probar la página pública."),
                     ("Inicio del año escolar (demo)", "Texto ficticio de demostración. La institución debe redactar sus propios anuncios."),
                     ("Día del logro (demo)", "Contenido de prueba.")]:
            Announcement.objects.create(title=t, body=b)
        # cuentas de demostración
        demo = [("visitante_demo", Role.VISITOR), ("evaluador", Role.EVALUATOR), ("director_demo", Role.DIRECTOR), ("docente_demo", Role.TEACHER),
                ("administrativo_demo", Role.STAFF), ("apoderado_demo", Role.GUARDIAN)]
        for username, role in demo:
            u = User.objects.create_user(username, f"{username}@example.invalid", pw, first_name="Demo",
                                         last_name=role.label, role=role, status="APROBADO")
            if role == Role.TEACHER:
                teachers[0].user = u
                teachers[0].save()
            if role == Role.GUARDIAN:
                guardians[0].user = u
                guardians[0].save()
        self.stdout.write(self.style.SUCCESS(
            f"Datos ficticios creados: {n} estudiantes, {len(teachers)} docentes, {len(sections)} secciones.\n"
            "Cuentas demo: " + ", ".join(u for u, _ in demo) + "  (contraseña: la indicada en --password)"))
