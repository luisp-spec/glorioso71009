from django import forms
from django.contrib import messages
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from apps.accounts.roles import ENROLL, VIEW_INSTITUTION
from apps.academics.models import AcademicYear, Grade, Section
from apps.core.forms import FilterForm, StyledModelForm
from apps.core.mixins import RoleRequiredMixin
from apps.core.permissions import current_year
from apps.students.models import Student

from .models import Enrollment, EnrollmentStatus, EnrollmentType


class EnrollmentForm(StyledModelForm):
    class Meta:
        model = Enrollment
        fields = ["student", "academic_year", "section", "enrollment_type", "status", "enrolled_on",
                  "origin_school", "observations"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["student"].queryset = Student.objects.active()
        self.fields["section"].queryset = Section.objects.select_related("grade", "academic_year")
        for f in ("origin_school", "observations"):
            self.fields[f].widget.attrs.pop("required", None)
        if not self.instance.pk:
            y = current_year()
            if y:
                self.fields["academic_year"].initial = y.pk
            from django.utils import timezone
            self.fields["enrolled_on"].initial = timezone.localdate()


class EnrollmentFilter(FilterForm):
    year = forms.ModelChoiceField(AcademicYear.objects.all(), label="Año", required=False)
    grade = forms.ModelChoiceField(Grade.objects.all(), label="Grado", required=False)
    status = forms.ChoiceField(label="Estado", required=False, choices=[("", "Todos")] + EnrollmentStatus.choices)

    def apply(self, qs):
        d = self.cleaned_data
        if d.get("year"):
            qs = qs.filter(academic_year=d["year"])
        if d.get("grade"):
            qs = qs.filter(section__grade=d["grade"])
        if d.get("status"):
            qs = qs.filter(status=d["status"])
        return qs


class EnrollmentList(RoleRequiredMixin, ListView):
    roles = VIEW_INSTITUTION
    template_name = "enrollment/list.html"
    paginate_by = 25

    def get_queryset(self):
        qs = Enrollment.objects.select_related("student", "section__grade", "academic_year")
        data = self.request.GET.copy()
        if "year" not in data and current_year():
            data["year"] = current_year().pk
        self.filter_form = EnrollmentFilter(data)
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(student__paternal_surname__icontains=q) | qs.filter(student__first_name__icontains=q) \
                | qs.filter(student__doc_number__icontains=q)
        if self.filter_form.is_valid():
            qs = self.filter_form.apply(qs)
        return qs

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx.update(filter_form=self.filter_form, q=self.request.GET.get("q", ""),
                   can_write=self.request.user.role in ENROLL)
        return ctx


class EnrollmentCreate(RoleRequiredMixin, CreateView):
    roles = ENROLL
    form_class = EnrollmentForm
    template_name = "core/form.html"
    success_url = reverse_lazy("enrollment:list")
    extra_context = {"title": "Nueva matrícula", "back_url": reverse_lazy("enrollment:list")}

    def get_initial(self):
        sid = self.request.GET.get("student")
        return {"student": sid} if sid else {}

    def form_valid(self, form):
        messages.success(self.request, "Matrícula registrada.")
        return super().form_valid(form)


class EnrollmentUpdate(RoleRequiredMixin, UpdateView):
    roles = ENROLL
    model = Enrollment
    form_class = EnrollmentForm
    template_name = "core/form.html"
    success_url = reverse_lazy("enrollment:list")
    extra_context = {"title": "Editar matrícula", "back_url": reverse_lazy("enrollment:list")}

    def form_valid(self, form):
        messages.success(self.request, "Matrícula actualizada.")
        return super().form_valid(form)


# ---------------- Matrícula rápida: estudiante + apoderado + matrícula en una sola operación ----------------
from django.core.exceptions import ValidationError  # noqa: E402
from django.db import transaction  # noqa: E402
from django.shortcuts import redirect, render  # noqa: E402

from apps.guardians.models import Guardian, Relationship, StudentGuardian  # noqa: E402
from apps.students.forms import StudentForm  # noqa: E402


class QuickGuardianForm(StyledModelForm):
    relationship = forms.ChoiceField(label="Parentesco", choices=Relationship.choices, required=False)

    class Meta:
        model = Guardian
        fields = ["doc_type", "doc_number", "first_name", "paternal_surname", "maternal_surname", "phone", "address"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for f in self.fields.values():
            f.required = False
            f.widget.attrs.pop("required", None)

    def has_data(self):
        return bool(self.cleaned_data.get("first_name") or self.cleaned_data.get("paternal_surname"))

    def clean(self):
        d = super().clean()
        if self.has_data():
            for f in ("first_name", "paternal_surname", "phone"):
                if not d.get(f):
                    self.add_error(f, "Obligatorio si registra apoderado.")
        return d

    def validate_unique(self):  # el apoderado puede existir: se reutiliza
        pass

    def _post_clean(self):  # no validar la restricción de documento único: el apoderado existente se reutiliza
        from django.forms.models import construct_instance
        self.instance = construct_instance(self, self.instance, self._meta.fields, self._meta.exclude)
        try:
            self.instance.full_clean(exclude=self._get_validation_exclusions(), validate_unique=False,
                                     validate_constraints=False)
        except ValidationError as e:
            self._update_errors(e)


class QuickEnrollmentForm(StyledModelForm):
    class Meta:
        model = Enrollment
        fields = ["academic_year", "section", "enrollment_type", "enrolled_on", "origin_school", "observations"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["section"].queryset = Section.objects.select_related("grade", "academic_year")
        for f in ("origin_school", "observations"):
            self.fields[f].widget.attrs.pop("required", None)
        y = current_year()
        if y and not self.is_bound:
            self.fields["academic_year"].initial = y.pk
        from django.utils import timezone
        self.fields["enrolled_on"].initial = timezone.localdate()

    def validate_unique(self):  # el estudiante aún no existe
        pass


class QuickEnrollment(RoleRequiredMixin, View):
    roles = ENROLL
    template_name = "enrollment/quick.html"

    def _prefill(self, request):
        from apps.portal.models import PreEnrollmentRequest
        pre = PreEnrollmentRequest.objects.filter(pk=request.GET.get("pre") or request.POST.get("pre")).first()
        if not pre:
            return None, {}, {}, {}
        st = {"doc_type": "DNI" if pre.child_doc else "OTRO", "doc_number": pre.child_doc, "first_name": pre.child_first_name,
              "paternal_surname": pre.child_paternal, "maternal_surname": pre.child_maternal,
              "birth_date": pre.child_birth_date, "sex": pre.child_sex}
        parts = pre.applicant_name.split()
        gd = {"doc_type": "DNI" if pre.applicant_doc else "OTRO", "doc_number": pre.applicant_doc,
              "first_name": " ".join(parts[:-2] or parts[:1]), "paternal_surname": parts[-2] if len(parts) > 2 else (parts[-1] if len(parts) > 1 else ""),
              "maternal_surname": parts[-1] if len(parts) > 2 else "", "phone": pre.phone}
        en = {}
        sec = Section.objects.filter(academic_year=current_year(), grade=pre.desired_grade).first() if current_year() else None
        if sec:
            en["section"] = sec.pk
        return pre, st, gd, en

    def get(self, request):
        pre, st, gd, en = self._prefill(request)
        return render(request, self.template_name, {"sform": StudentForm(prefix="s", initial=st), "gform": QuickGuardianForm(prefix="g", initial=gd),
                                                    "eform": QuickEnrollmentForm(prefix="e", initial=en), "pre": pre})

    def post(self, request):
        pre, *_ = self._prefill(request)
        sform, gform = StudentForm(request.POST, request.FILES, prefix="s"), QuickGuardianForm(request.POST, prefix="g")
        eform = QuickEnrollmentForm(request.POST, prefix="e")
        ok = sform.is_valid() & gform.is_valid() & eform.is_valid()
        if ok:
            enr = eform.save(commit=False)
            try:
                enr.clean()  # sección del año correcto y con cupo
            except ValidationError as e:
                for k, v in e.message_dict.items():
                    eform.add_error(k if k in eform.fields else None, v)
                ok = False
        if ok:
            with transaction.atomic():
                student = sform.save()
                if gform.has_data():
                    gd = gform.cleaned_data
                    g = None
                    if gd.get("doc_number"):
                        g = Guardian.objects.filter(doc_type=gd["doc_type"], doc_number=gd["doc_number"].upper()).first()
                    if g is None:
                        g = gform.save()
                    StudentGuardian.objects.create(student=student, guardian=g, is_primary=True,
                                                   relationship=gd.get("relationship") or Relationship.OTHER)
                enr.student = student
                enr.save()
                if pre:
                    pre.status = "ATENDIDA"
                    pre.save(update_fields=["status"])
            messages.success(request, f"Matrícula registrada: {student.full_name} en {enr.section.label}.")
            return redirect("enrollment:list")
        return render(request, self.template_name, {"sform": sform, "gform": gform, "eform": eform, "pre": pre})
