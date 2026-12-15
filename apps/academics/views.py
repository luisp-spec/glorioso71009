from django import forms
from django.db.models import Count
from django.views.generic import TemplateView

from apps.accounts.roles import ADMIN_ONLY, Role, VIEW_WITH_TEACHER
from apps.core.crud import crud_urls
from apps.core.forms import FilterForm, StyledModelForm
from apps.core.mixins import RoleRequiredMixin

from . import models as m

VIEW = (Role.SUPERADMIN, Role.DIRECTOR, Role.STAFF, Role.EVALUATOR)
WRITE = ADMIN_ONLY


class SectionFilter(FilterForm):
    year = forms.ModelChoiceField(m.AcademicYear.objects.all(), label="Año", required=False)

    def apply(self, qs):
        y = self.cleaned_data.get("year")
        return qs.filter(academic_year=y) if y else qs


class SectionForm(StyledModelForm):
    class Meta:
        model = m.Section
        fields = ["academic_year", "grade", "letter", "capacity"]


class PeriodForm(StyledModelForm):
    class Meta:
        model = m.Period
        fields = ["academic_year", "name", "order", "start_date", "end_date"]


class YearForm(StyledModelForm):
    class Meta:
        model = m.AcademicYear
        fields = ["year", "start_date", "end_date", "is_current"]


class CompetencyForm(StyledModelForm):
    class Meta:
        model = m.Competency
        fields = ["area", "name", "order"]


class AcademicsHome(RoleRequiredMixin, TemplateView):
    roles = VIEW
    template_name = "academics/home.html"

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx["years"] = m.AcademicYear.objects.annotate(n_sections=Count("sections"))
        ctx["areas"] = m.Area.objects.prefetch_related("competencies")
        ctx["can_write"] = self.request.user.role in WRITE
        return ctx


urlpatterns = [
    *crud_urls(model=m.AcademicYear, prefix="year", slug="anios", title="Años escolares", form_class=YearForm,
               columns=[("Año", "year"), ("Inicio", "start_date"), ("Fin", "end_date"), ("Vigente", "is_current")],
               view_roles=VIEW, write_roles=WRITE, new_label="Nuevo año", ordering=["-year"]),
    *crud_urls(model=m.Period, prefix="period", slug="periodos", title="Periodos académicos", form_class=PeriodForm,
               columns=[("Año", "academic_year"), ("Periodo", "name"), ("Orden", "order"),
                        ("Inicio", "start_date"), ("Fin", "end_date")],
               view_roles=VIEW, write_roles=WRITE, queryset=lambda r: m.Period.objects.select_related("academic_year"),
               new_label="Nuevo periodo"),
    *crud_urls(model=m.Section, prefix="section", slug="secciones", title="Secciones", form_class=SectionForm,
               columns=[("Año", "academic_year"), ("Grado", "grade"), ("Sección", "letter"), ("Capacidad", "capacity")],
               view_roles=VIEW, write_roles=WRITE, filter_form=SectionFilter,
               queryset=lambda r: m.Section.objects.select_related("academic_year", "grade"), new_label="Nueva sección"),
    *crud_urls(model=m.Area, prefix="area", slug="areas", title="Áreas curriculares", fields=["name", "order"],
               columns=[("Área", "name"), ("Orden", "order"),
                        ("Competencias", lambda o: o.competencies.count())],
               view_roles=VIEW, write_roles=WRITE, new_label="Nueva área", search=("name",)),
    *crud_urls(model=m.Competency, prefix="competency", slug="competencias", title="Competencias",
               form_class=CompetencyForm, columns=[("Área", "area"), ("Competencia", "name"), ("Orden", "order")],
               view_roles=VIEW, write_roles=WRITE, search=("name", "area__name"),
               queryset=lambda r: m.Competency.objects.select_related("area"), new_label="Nueva competencia"),
]
