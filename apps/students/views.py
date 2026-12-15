from django.contrib import messages
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView, View

from apps.accounts.roles import ENROLL, Role, VIEW_WITH_TEACHER
from apps.core.mixins import RoleRequiredMixin
from apps.core.permissions import current_year, sections_for

from .forms import StudentFilter, StudentForm
from .models import Student


def visible_students(user):
    """Docentes solo ven estudiantes matriculados en sus secciones; el resto según su rol."""
    qs = Student.objects.all()
    if user.role == Role.TEACHER:
        qs = qs.filter(enrollments__section__in=sections_for(user)).distinct()
    return qs


class StudentList(RoleRequiredMixin, ListView):
    roles = VIEW_WITH_TEACHER
    template_name = "students/list.html"
    paginate_by = 20

    def get_queryset(self):
        qs = visible_students(self.request.user)
        self.filter_form = StudentFilter(self.request.GET)
        state = self.request.GET.get("state", "")
        if state == "inactive":
            qs = qs.filter(is_active=False)
        elif state != "all":
            qs = qs.filter(is_active=True)
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(first_name__icontains=q) | Q(paternal_surname__icontains=q)
                           | Q(maternal_surname__icontains=q) | Q(doc_number__icontains=q))
        if self.filter_form.is_valid():
            qs = self.filter_form.apply(qs)
        return qs

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx.update(filter_form=self.filter_form, q=self.request.GET.get("q", ""),
                   can_write=self.request.user.role in ENROLL)
        return ctx


class StudentDetail(RoleRequiredMixin, DetailView):
    roles = VIEW_WITH_TEACHER
    template_name = "students/detail.html"
    context_object_name = "student"

    def get_queryset(self):
        return visible_students(self.request.user)

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        s = self.object
        from apps.evaluations.models import Evaluation
        ctx["enrollments"] = s.enrollments.select_related("section__grade", "academic_year").order_by("-academic_year__year")
        ctx["guardians"] = s.guardian_links.select_related("guardian")
        ctx["evaluations"] = Evaluation.objects.filter(enrollment__student=s).select_related(
            "competency__area", "period", "enrollment__academic_year").order_by(
            "-enrollment__academic_year__year", "period__order", "competency__area__order")
        from apps.attendance.models import Attendance
        att = Attendance.objects.filter(enrollment__student=s)
        ctx["att_summary"] = {k: att.filter(status=k).count() for k in ("P", "T", "F", "J")}
        ctx["can_write"] = self.request.user.role in ENROLL
        return ctx


class StudentCreate(RoleRequiredMixin, CreateView):
    roles = ENROLL
    form_class = StudentForm
    template_name = "core/form.html"
    extra_context = {"title": "Nuevo estudiante", "multipart": True, "back_url": reverse_lazy("students:student_list")}

    def get_success_url(self):
        return reverse("students:student_detail", args=[self.object.pk])

    def form_valid(self, form):
        messages.success(self.request, "Estudiante registrado.")
        return super().form_valid(form)


class StudentUpdate(RoleRequiredMixin, UpdateView):
    roles = ENROLL
    form_class = StudentForm
    queryset = Student.objects.all()
    template_name = "core/form.html"
    extra_context = {"title": "Editar estudiante", "multipart": True}

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx["back_url"] = reverse("students:student_detail", args=[self.object.pk])
        return ctx

    def get_success_url(self):
        return reverse("students:student_detail", args=[self.object.pk])

    def form_valid(self, form):
        messages.success(self.request, "Cambios guardados.")
        return super().form_valid(form)


class StudentDelete(RoleRequiredMixin, View):
    """Baja lógica. La eliminación definitiva solo la puede hacer el superadministrador."""
    roles = ENROLL

    def get(self, request, pk):
        from django.shortcuts import render
        s = get_object_or_404(Student, pk=pk)
        return render(request, "core/confirm_delete.html", {
            "object": s, "title": "Dar de baja estudiante", "soft": True,
            "back_url": reverse("students:student_detail", args=[pk])})

    def post(self, request, pk):
        s = get_object_or_404(Student, pk=pk)
        if request.POST.get("hard") == "1" and request.user.is_superadmin:
            if s.enrollments.exists():
                messages.error(request, "No se puede eliminar definitivamente: tiene matrículas. Use la baja lógica.")
                return redirect("students:student_detail", pk=pk)
            s.delete()
            messages.success(request, "Estudiante eliminado definitivamente.")
        else:
            s.soft_delete()
            messages.success(request, "Estudiante dado de baja (puede restaurarse).")
        return redirect("students:student_list")


class StudentRestore(RoleRequiredMixin, View):
    roles = ENROLL

    def post(self, request, pk):
        get_object_or_404(Student, pk=pk).restore()
        messages.success(request, "Estudiante restaurado.")
        return redirect("students:student_detail", pk=pk)
