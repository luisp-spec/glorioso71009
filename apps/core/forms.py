from django import forms


class StyledFormMixin:
    """Aplica clases Bootstrap y widgets HTML5 a todos los campos."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            w = field.widget
            if isinstance(field, forms.DateField) and not isinstance(field, forms.DateTimeField):
                field.widget = w = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
            elif isinstance(field, forms.TimeField):
                field.widget = w = forms.TimeInput(attrs={"type": "time"}, format="%H:%M")
            if isinstance(w, (forms.CheckboxInput,)):
                w.attrs["class"] = "form-check-input"
            elif isinstance(w, (forms.Select, forms.SelectMultiple)):
                w.attrs["class"] = "form-select"
            elif isinstance(w, forms.FileInput):
                w.attrs["class"] = "form-control"
            else:
                w.attrs["class"] = "form-control"
            if field.required and not isinstance(w, forms.CheckboxInput):
                w.attrs.setdefault("required", "required")


class StyledModelForm(StyledFormMixin, forms.ModelForm):
    pass


class FilterForm(StyledFormMixin, forms.Form):
    """Base para formularios de filtro por GET."""
    q = forms.CharField(label="Buscar", required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.required = False
            f.widget.attrs.pop("required", None)
