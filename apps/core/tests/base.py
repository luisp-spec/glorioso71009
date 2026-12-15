from datetime import date

from django.test import TestCase
from django.utils import timezone

from apps.academics.models import AcademicYear, Area, Competency, Grade, Period, Section
from apps.accounts.models import User
from apps.enrollment.models import Enrollment
from apps.students.models import Student
from apps.teachers.models import Teacher, TeachingAssignment

PW = "ClaveSegura#2026x"


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.year = AcademicYear.objects.create(year=timezone.localdate().year, is_current=True)
        cls.period = Period.objects.create(academic_year=cls.year, name="Bimestre I", order=1)
        cls.grade = Grade.objects.get(number=1)
        cls.sec_a = Section.objects.create(academic_year=cls.year, grade=cls.grade, letter="A", capacity=2)
        cls.sec_b = Section.objects.create(academic_year=cls.year, grade=cls.grade, letter="B", capacity=30)
        cls.area = Area.objects.create(name="Matemática", order=1)
        cls.comp = Competency.objects.create(area=cls.area, name="Resuelve problemas de cantidad")
        cls.admin = User.objects.create_superuser("admin1", "a@example.invalid", PW)
        mk = lambda u, r: User.objects.create_user(u, password=PW, role=r, status="APROBADO")  # noqa
        cls.director = mk("dir1", "DIRECTOR")
        cls.teacher_u = mk("doc1", "DOCENTE")
        cls.other_teacher_u = mk("doc2", "DOCENTE")
        cls.staff = mk("adm1", "ADMINISTRATIVO")
        cls.evaluator = mk("eva1", "EVALUADOR")
        cls.guardian_u = mk("apo1", "APODERADO")
        cls.teacher = Teacher.objects.create(user=cls.teacher_u, doc_type="OTRO", doc_number="DEMO-T1", first_name="Ana",
                                             paternal_surname="Prueba")
        cls.other_teacher = Teacher.objects.create(user=cls.other_teacher_u, doc_type="OTRO", doc_number="DEMO-T2",
                                                   first_name="Luis", paternal_surname="Otro")
        TeachingAssignment.objects.create(teacher=cls.teacher, section=cls.sec_a, is_tutor=True)
        TeachingAssignment.objects.create(teacher=cls.other_teacher, section=cls.sec_b, is_tutor=True)

    def student(self, n=1, **kw):
        d = dict(doc_type="OTRO", doc_number=f"DEMO-{n:04d}", first_name=f"Nombre{n}", paternal_surname=f"Apellido{n}",
                 maternal_surname="Prueba", birth_date=date(2018, 5, 1), sex="M")
        d.update(kw)
        return Student.objects.create(**d)

    def enroll(self, st, section=None):
        return Enrollment.objects.create(student=st, academic_year=self.year, section=section or self.sec_a,
                                         enrolled_on=timezone.localdate())

    def login(self, user):
        self.client.logout()
        assert self.client.login(username=user.username, password=PW)
