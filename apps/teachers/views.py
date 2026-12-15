from django import forms

from apps.accounts.roles import MANAGE, Role, VIEW_INSTITUTION
from apps.core.crud import crud_urls
from apps.core.forms import FilterForm, StyledModelForm

from .models import StaffType, Teacher, TeachingAssignment

STAFF_VIEW = (Role.SUPERADMIN, Role.DIRECTOR, Role.STAFF, Role.EVALUATOR)


class TeacherForm(StyledModelForm):
    class Meta:
        model = Teacher
        fields = ["staff_type", "doc_type", "doc_number", "first_name", "paternal_surname", "maternal_surname",
                  "position", "specialty", "phone", "email", "employment_status", "start_date", "photo", "user"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        from apps.accounts.models import User
        self.fields["user"].queryset = User.objects.filter(role__in=[Role.TEACHER, Role.STAFF, Role.DIRECTOR])
        self.fields["user"].required = False
        self.fields["user"].widget.attrs.pop("required", None)


class TeacherFilter(FilterForm):
    staff_type = forms.ChoiceField(label="Tipo", required=False, choices=[("", "Todos")] + StaffType.choices)

    def apply(self, qs):
        t = self.cleaned_data.get("staff_type")
        return qs.filter(staff_type=t) if t else qs


class AssignmentForm(StyledModelForm):
    class Meta:
        model = TeachingAssignment
        fields = ["teacher", "section", "area", "is_tutor", "is_active", "start_date", "end_date"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["teacher"].queryset = Teacher.objects.active().filter(staff_type=StaffType.TEACHER)
        self.fields["area"].required = False
        self.fields["area"].widget.attrs.pop("required", None)
        for f in ("start_date", "end_date"):
            self.fields[f].required = False
            self.fields[f].widget.attrs.pop("required", None)


urlpatterns = [
    *crud_urls(
        model=Teacher, prefix="teacher", slug="docentes", title="Docentes y personal", form_class=TeacherForm,
        columns=[("Nombre", "full_name"), ("Tipo", "get_staff_type_display"), ("Documento", "doc_number"),
                 ("Cargo", "position"), ("Estado", "get_employment_status_display"), ("Teléfono", "phone")],
        search=("first_name", "paternal_surname", "maternal_surname", "doc_number"),
        view_roles=STAFF_VIEW, write_roles=MANAGE, new_label="Nuevo", filter_form=TeacherFilter,
        queryset=lambda r: Teacher.objects.active(), ordering=["paternal_surname", "first_name"]),
    *crud_urls(
        model=TeachingAssignment, prefix="assignment", slug="asignaciones", title="Asignaciones docentes",
        form_class=AssignmentForm,
        columns=[("Docente", "teacher"), ("Sección", "section"), ("Área", "area"), ("Tutor", "is_tutor"),
                 ("Vigente", "is_active")],
        view_roles=STAFF_VIEW, write_roles=MANAGE, new_label="Nueva asignación",
        search=("teacher__paternal_surname", "teacher__first_name"),
        queryset=lambda r: TeachingAssignment.objects.select_related("teacher", "section__grade", "section__academic_year", "area")),
]
