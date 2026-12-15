from django import forms
from django.shortcuts import render
from django.views import View

from apps.accounts.roles import MANAGE, Role, VIEW_WITH_TEACHER
from apps.core.crud import crud_urls
from apps.core.forms import FilterForm, StyledModelForm
from apps.core.mixins import RoleRequiredMixin
from apps.core.permissions import sections_for

from .models import Event, ScheduleSlot, Weekday

EVENT_WRITE = (Role.SUPERADMIN, Role.DIRECTOR, Role.STAFF)


class SlotForm(StyledModelForm):
    class Meta:
        model = ScheduleSlot
        fields = ["section", "weekday", "start_time", "end_time", "area", "teacher", "note"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for f in ("area", "teacher", "note"):
            self.fields[f].required = False
            self.fields[f].widget.attrs.pop("required", None)


class EventForm(StyledModelForm):
    class Meta:
        model = Event
        fields = ["title", "event_type", "date", "end_date", "description"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for f in ("end_date", "description"):
            self.fields[f].widget.attrs.pop("required", None)


class WeeklySchedule(RoleRequiredMixin, View):
    roles = VIEW_WITH_TEACHER

    def get(self, request):
        sections = sections_for(request.user)
        sid = request.GET.get("section")
        section = sections.filter(pk=sid).first() if sid else sections.first()
        grid = {}
        if section:
            for s in ScheduleSlot.objects.filter(section=section).select_related("area", "teacher"):
                grid.setdefault((s.start_time, s.end_time), {})[s.weekday] = s
        rows = [{"start": k[0], "end": k[1], "days": [v.get(d) for d, _ in Weekday.choices]}
                for k, v in sorted(grid.items())]
        return render(request, "schedules/weekly.html", {
            "sections": sections, "section": section, "rows": rows, "weekdays": Weekday.choices,
            "can_write": request.user.role in MANAGE})


urlpatterns = [
    *crud_urls(model=ScheduleSlot, prefix="slot", slug="horarios/bloques", title="Bloques horarios", form_class=SlotForm,
               columns=[("Sección", "section"), ("Día", "get_weekday_display"), ("Inicio", "start_time"),
                        ("Fin", "end_time"), ("Área", "area"), ("Docente", "teacher"), ("Nota", "note")],
               view_roles=VIEW_WITH_TEACHER, write_roles=MANAGE, new_label="Nuevo bloque",
               queryset=lambda r: ScheduleSlot.objects.select_related("section__grade", "section__academic_year", "area", "teacher")),
    *crud_urls(model=Event, prefix="event", slug="calendario", title="Calendario escolar", form_class=EventForm,
               columns=[("Fecha", "date"), ("Hasta", "end_date"), ("Evento", "title"), ("Tipo", "get_event_type_display")],
               view_roles=(Role.SUPERADMIN, Role.DIRECTOR, Role.STAFF, Role.TEACHER, Role.EVALUATOR),
               write_roles=EVENT_WRITE, new_label="Nuevo evento", search=("title",), ordering=["date"]),
]
