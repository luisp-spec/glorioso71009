from django import template
from django.urls import reverse

register = template.Library()


@register.simple_tag
def cell(obj, spec):
    """Valor de una celda: spec es 'campo.subcampo' o una función callable(obj)."""
    try:
        if callable(spec):
            val = spec(obj)
        else:
            val = obj
            for part in spec.split("."):
                val = getattr(val, part)
                if callable(val):
                    val = val()
    except Exception:
        val = ""
    if val is None or val == "":
        return "—"
    if val is True:
        return "Sí"
    if val is False:
        return "No"
    return val


@register.simple_tag
def obj_url(prefix, action, obj):
    return reverse(f"{prefix}_{action}", args=[obj.pk])


@register.filter
def has_role(user, roles):
    return user.is_authenticated and user.role in roles.split(",")


@register.simple_tag(takes_context=True)
def qs_without_page(context):
    req = context["request"]
    q = req.GET.copy()
    q.pop("page", None)
    s = q.urlencode()
    return f"&{s}" if s else ""


@register.filter
def level_badge(level):
    return {"AD": "success", "A": "primary", "B": "warning", "C": "danger"}.get(level, "secondary")
