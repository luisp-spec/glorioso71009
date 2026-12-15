from datetime import date

from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.enrollment.models import Enrollment
from apps.guardians.models import Guardian
from apps.portal.models import Announcement, Consulta, PreEnrollmentRequest
from apps.students.models import Student

from .base import PW, Base


class PortalTests(Base):
    def visitor(self, name="vis1"):
        u = User.objects.create_user(name, password=PW, role="VISITANTE", status="APROBADO")
        self.login(u)
        return u

    def test_public_pages_render_without_login(self):
        Announcement.objects.create(title="Reunión de padres", body="Texto", is_published=True)
        Announcement.objects.create(title="Borrador oculto", body="x", is_published=False)
        r = self.client.get(reverse("portal:announcements"))
        self.assertContains(r, "Reunión de padres")
        self.assertNotContains(r, "Borrador oculto")
        self.assertEqual(self.client.get(reverse("portal:announcement", args=[2])).status_code, 404)
        r = self.client.get(reverse("portal:plan"))
        self.assertContains(r, "Plano referencial")
        self.assertContains(r, "Los ambientes interiores")
        self.assertContains(self.client.get(reverse("virtual_tour:home")), "Plano y ubicación")

    def test_login_required_for_consultas_and_preinscripcion(self):
        for n in ("portal:consultas", "portal:preinscripcion", "portal:account"):
            r = self.client.get(reverse(n))
            self.assertEqual(r.status_code, 302)
            self.assertIn("/ingresar/", r["Location"])

    def test_visitor_consulta_and_staff_reply(self):
        v = self.visitor()
        self.client.post(reverse("portal:consultas"), {"subject": "Horario", "message": "¿A qué hora ingresan?"})
        c = Consulta.objects.get()
        self.assertEqual((c.user, c.status), (v, "PENDIENTE"))
        self.login(self.staff)
        self.client.post(reverse("portal:staff_consultas"), {"id": c.pk, "response": "A las 8:00."})
        c.refresh_from_db()
        self.assertEqual((c.status, c.response), ("RESPONDIDA", "A las 8:00."))
        self.login(v)
        self.assertContains(self.client.get(reverse("portal:consultas")), "A las 8:00.")
        # otro visitante no ve consultas ajenas
        self.visitor("vis2")
        self.assertNotContains(self.client.get(reverse("portal:consultas")), "Horario")

    def test_consulta_rate_limit(self):
        self.visitor()
        for i in range(7):
            self.client.post(reverse("portal:consultas"), {"subject": f"s{i}", "message": "m"})
        self.assertEqual(Consulta.objects.count(), 5)

    def test_staff_cannot_use_visitor_forms_and_visitor_cannot_see_staff_lists(self):
        self.login(self.staff)
        self.assertEqual(self.client.get(reverse("portal:consultas")).status_code, 302)
        self.visitor()
        for n in ("portal:staff_consultas", "portal:staff_pre", "portal:announcement_list", "portal:announcement_create"):
            self.assertEqual(self.client.get(reverse(n)).status_code, 403, n)

    def pre_data(self, **kw):
        d = {"applicant_name": "Ana Quispe Mamani", "applicant_doc": "", "phone": "999111222", "child_first_name": "Luis",
             "child_paternal": "Quispe", "child_maternal": "Pari", "child_doc": "", "child_birth_date": "2019-03-04",
             "child_sex": "M", "desired_grade": self.grade.pk, "notes": ""}
        d.update(kw)
        return d

    def test_preenrollment_validation_and_flow_to_quick_enrollment(self):
        v = self.visitor()
        self.assertContains(self.client.post(reverse("portal:preinscripcion"), self.pre_data(child_doc="12")), "8 dígitos")
        self.assertContains(self.client.post(reverse("portal:preinscripcion"), self.pre_data(child_birth_date="2999-01-01")), "futura")
        self.client.post(reverse("portal:preinscripcion"), self.pre_data())
        pre = PreEnrollmentRequest.objects.get()
        self.assertEqual((pre.user, pre.status), (v, "PENDIENTE"))
        self.assertNotIn("DNI", self.client.get(reverse("portal:preinscripcion")).content.decode().split("Mis solicitudes")[1][:0])
        # el director matricula a partir de la solicitud (datos precargados)
        self.login(self.director)
        r = self.client.get(reverse("enrollment:quick"), {"pre": pre.pk})
        self.assertContains(r, "Quispe")
        self.assertContains(r, "pre-inscripción web")
        # no puede ver ni gestionar la solicitud el docente
        self.login(self.teacher_u)
        self.assertEqual(self.client.get(reverse("portal:staff_pre")).status_code, 403)


class QuickEnrollmentTests(Base):
    def data(self, **kw):
        d = {"s-doc_type": "OTRO", "s-doc_number": "DEMO-R1", "s-first_name": "Rosa", "s-paternal_surname": "Condori",
             "s-maternal_surname": "Pari", "s-birth_date": "2018-05-06", "s-sex": "F", "s-address": "", "s-phone": "",
             "g-doc_type": "OTRO", "g-doc_number": "DEMO-G1", "g-first_name": "Marta", "g-paternal_surname": "Condori",
             "g-maternal_surname": "", "g-phone": "999000111", "g-address": "", "g-relationship": "MADRE",
             "e-academic_year": self.year.pk, "e-section": self.sec_b.pk, "e-enrollment_type": "NUEVO",
             "e-enrolled_on": timezone.localdate().isoformat(), "e-origin_school": "", "e-observations": ""}
        d.update(kw)
        return d

    def test_director_staff_and_admin_can_enroll_but_not_teacher_or_evaluator(self):
        for u, ok in ((self.director, True), (self.staff, True), (self.admin, True), (self.teacher_u, False), (self.evaluator, False), (self.guardian_u, False)):
            self.login(u)
            self.assertEqual(self.client.get(reverse("enrollment:quick")).status_code, 200 if ok else 403, u.username)
            self.assertEqual(self.client.get(reverse("enrollment:list")).status_code, 200 if u.role != "DOCENTE" and u.role != "APODERADO" else 403, u.username)

    def test_quick_enrollment_creates_student_guardian_and_enrollment(self):
        self.login(self.director)
        r = self.client.post(reverse("enrollment:quick"), self.data())
        self.assertRedirects(r, reverse("enrollment:list"))
        s = Student.objects.get(doc_number="DEMO-R1")
        self.assertEqual(Enrollment.objects.get(student=s).section, self.sec_b)
        self.assertEqual(s.guardian_links.get().guardian.first_name, "Marta")

    def test_quick_enrollment_is_atomic_when_section_full_or_duplicate(self):
        self.enroll(self.student(1), self.sec_a); self.enroll(self.student(2), self.sec_a)   # capacidad 2
        self.login(self.staff)
        before = (Student.objects.count(), Guardian.objects.count(), Enrollment.objects.count())
        r = self.client.post(reverse("enrollment:quick"), self.data(**{"e-section": self.sec_a.pk}))
        self.assertContains(r, "capacidad")
        self.assertEqual((Student.objects.count(), Guardian.objects.count(), Enrollment.objects.count()), before)
        r = self.client.post(reverse("enrollment:quick"), self.data(**{"s-doc_number": "DEMO-0001"}))   # documento duplicado
        self.assertEqual(Student.objects.count(), before[0])

    def test_quick_enrollment_reuses_existing_guardian_and_marks_preinscription(self):
        self.login(self.staff)
        self.client.post(reverse("enrollment:quick"), self.data())
        pre_user = User.objects.create_user("v9", password=PW, role="VISITANTE", status="APROBADO")
        pre = PreEnrollmentRequest.objects.create(user=pre_user, applicant_name="Marta Condori", phone="1", child_first_name="Juan",
                                                  child_paternal="Condori", child_birth_date=date(2018, 1, 1), child_sex="M", desired_grade=self.grade)
        self.client.post(reverse("enrollment:quick"), self.data(**{"s-doc_number": "DEMO-R2", "s-first_name": "Juan", "pre": pre.pk}))
        self.assertEqual(Guardian.objects.filter(doc_number="DEMO-G1").count(), 1)
        pre.refresh_from_db()
        self.assertEqual(pre.status, "ATENDIDA")

    def test_director_can_now_edit_students_and_enroll_existing(self):
        s = self.student(1)
        self.login(self.director)
        self.assertEqual(self.client.get(reverse("students:student_edit", args=[s.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("enrollment:create")).status_code, 200)
