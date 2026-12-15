from django import forms

from apps.academics.models import AcademicYear, Grade, Section
from apps.core.forms import FilterForm, StyledModelForm

from .models import Student


class StudentForm(StyledModelForm):
    class Meta:
        model = Student
        fields = ["doc_type", "doc_number", "first_name", "paternal_surname", "maternal_surname",
                  "birth_date", "sex", "address", "phone", "photo"]

    def clean_photo(self):
        f = self.cleaned_data.get("photo")
        if f and hasattr(f, "size") and f.size > 2 * 1024 * 1024:
            raise forms.ValidationError("La fotografía no debe superar 2 MB.")
        return f

    def clean(self):
        data = super().clean()
        fn, ps, ms, bd = (data.get(k) for k in ("first_name", "paternal_surname", "maternal_surname", "birth_date"))
        if fn and ps and bd:
            dup = Student.objects.filter(first_name__iexact=fn.strip(), paternal_surname__iexact=ps.strip(),
                                         maternal_surname__iexact=(ms or "").strip(), birth_date=bd)
            if self.instance.pk:
                dup = dup.exclude(pk=self.instance.pk)
            if dup.exists():
                raise forms.ValidationError(
                    "Posible duplicado: ya existe un estudiante con los mismos nombres y fecha de nacimiento.")
        return data


class StudentFilter(FilterForm):
    grade = forms.ModelChoiceField(Grade.objects.all(), label="Grado", required=False)
    section = forms.CharField(label="Sección", required=False, max_length=2)
    state = forms.ChoiceField(label="Estado", required=False,
                              choices=[("", "Activos"), ("inactive", "Dados de baja"), ("all", "Todos")])

    def apply(self, qs):
        d = self.cleaned_data
        from apps.core.permissions import current_year
        year = current_year()
        if d.get("grade"):
            qs = qs.filter(enrollments__academic_year=year, enrollments__section__grade=d["grade"])
        if d.get("section"):
            qs = qs.filter(enrollments__academic_year=year, enrollments__section__letter=d["section"].upper())
        return qs.distinct()
