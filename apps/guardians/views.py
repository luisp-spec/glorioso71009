from django import forms
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View

from apps.accounts.roles import ENROLL, Role, VIEW_INSTITUTION
from apps.core.crud import crud_urls
from apps.core.forms import StyledModelForm
from apps.core.mixins import RoleRequiredMixin
from apps.students.models import Student

from .models import Guardian, StudentGuardian


class GuardianForm(StyledModelForm):
    class Meta:
        model = Guardian
        fields = ["doc_type", "doc_number", "first_name", "paternal_surname", "maternal_surname",
                  "phone", "address", "user"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        from apps.accounts.models import User
        self.fields["user"].queryset = User.objects.filter(role=Role.GUARDIAN)
        self.fields["user"].required = False
        self.fields["user"].widget.attrs.pop("required", None)


class LinkForm(StyledModelForm):
    class Meta:
        model = StudentGuardian
        fields = ["guardian", "relationship", "is_primary", "is_authorized"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["guardian"].queryset = Guardian.objects.active()


class LinkGuardianView(RoleRequiredMixin, View):
    """Vincula un apoderado existente a un estudiante (relación muchos a muchos)."""
    roles = ENROLL

    def get(self, request, student_id):
        s = get_object_or_404(Student, pk=student_id)
        return render(request, "core/form.html", {
            "form": LinkForm(), "title": f"Vincular apoderado a {s.full_name}",
            "back_url": reverse("students:student_detail", args=[s.pk])})

    def post(self, request, student_id):
        s = get_object_or_404(Student, pk=student_id)
        form = LinkForm(request.POST)
        if form.is_valid():
            link = form.save(commit=False)
            link.student = s
            if StudentGuardian.objects.filter(student=s, guardian=link.guardian).exists():
                form.add_error("guardian", "Este apoderado ya está vinculado.")
            else:
                link.save()
                messages.success(request, "Apoderado vinculado.")
                return redirect("students:student_detail", pk=s.pk)
        return render(request, "core/form.html", {
            "form": form, "title": f"Vincular apoderado a {s.full_name}",
            "back_url": reverse("students:student_detail", args=[s.pk])})


class UnlinkGuardianView(RoleRequiredMixin, View):
    roles = ENROLL

    def post(self, request, pk):
        link = get_object_or_404(StudentGuardian, pk=pk)
        sid = link.student_id
        link.delete()
        messages.info(request, "Vínculo eliminado.")
        return redirect("students:student_detail", pk=sid)


class PortalView(RoleRequiredMixin, View):
    """Portal familiar: SOLO los estudiantes vinculados y autorizados del apoderado."""
    roles = (Role.GUARDIAN,)

    def get(self, request):
        from apps.attendance.models import Attendance
        from apps.evaluations.models import Evaluation
        links = StudentGuardian.objects.filter(
            guardian__user=request.user, is_authorized=True, student__is_active=True).select_related("student")
        data = []
        for l in links:
            s = l.student
            att = Attendance.objects.filter(enrollment__student=s)
            data.append({
                "student": s, "relationship": l.get_relationship_display(),
                "enrollment": s.enrollments.select_related("section__grade", "academic_year").order_by("-academic_year__year").first(),
                "att": {k: att.filter(status=k).count() for k in ("P", "T", "F", "J")},
                "evaluations": Evaluation.objects.filter(enrollment__student=s).select_related(
                    "competency__area", "period").order_by("-period__order", "competency__area__order")[:30],
            })
        return render(request, "guardians/portal.html", {"items": data})


urlpatterns = crud_urls(
    model=Guardian, prefix="guardian", slug="apoderados", title="Apoderados", form_class=GuardianForm,
    columns=[("Apoderado", "full_name"), ("Documento", "doc_number"), ("Teléfono", "phone"),
             ("Estudiantes", lambda g: ", ".join(s.first_name for s in g.students.all()[:3]))],
    search=("first_name", "paternal_surname", "maternal_surname", "doc_number"),
    view_roles=VIEW_INSTITUTION, write_roles=ENROLL, new_label="Nuevo apoderado",
    queryset=lambda r: Guardian.objects.active().prefetch_related("students"), ordering=["paternal_surname"])
