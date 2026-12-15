import re
from datetime import date

from django import forms

from apps.core.forms import StyledModelForm

from .models import Consulta, PreEnrollmentRequest


class ConsultaForm(StyledModelForm):
    class Meta:
        model = Consulta
        fields = ["subject", "message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 5, "maxlength": 1200})}


class PreEnrollmentForm(StyledModelForm):
    class Meta:
        model = PreEnrollmentRequest
        fields = ["applicant_name", "applicant_doc", "phone", "child_first_name", "child_paternal", "child_maternal",
                  "child_doc", "child_birth_date", "child_sex", "desired_grade", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for f in ("applicant_doc", "child_maternal", "child_doc", "notes"):
            self.fields[f].required = False
            self.fields[f].widget.attrs.pop("required", None)

    def clean_child_doc(self):
        v = (self.cleaned_data.get("child_doc") or "").strip()
        if v and not re.fullmatch(r"\d{8}", v):
            raise forms.ValidationError("El DNI debe tener 8 dígitos (o déjelo vacío).")
        return v

    def clean_child_birth_date(self):
        d = self.cleaned_data["child_birth_date"]
        if d > date.today():
            raise forms.ValidationError("La fecha de nacimiento no puede ser futura.")
        return d
