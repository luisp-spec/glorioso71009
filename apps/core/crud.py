"""Fábrica de vistas CRUD (listado + crear + editar + eliminar) para reducir repetición.

Cada módulo declara sus parámetros y recibe una lista de URLs. Las vistas heredan de
RoleRequiredMixin, por lo que el control de permisos es uniforme.
"""
from django.contrib import messages
from django.db.models import ProtectedError, Q
from django.forms import modelform_factory
from django.shortcuts import redirect
from django.urls import path, reverse
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import StyledModelForm
from .mixins import RoleRequiredMixin


class _Fn:
    """Envuelve funciones de columna para que las plantillas no intenten llamarlas."""
    do_not_call_in_templates = True

    def __init__(self, f):
        self.f = f

    def __call__(self, obj):
        return self.f(obj)


def crud_urls(*, model, prefix, title, columns, fields=None, form_class=None, search=(),
              view_roles, write_roles, delete_roles=None, queryset=None, ordering=None,
              filter_form=None, slug=None, new_label="Nuevo", success_name=None, paginate=20,
              detail_name=None, extra_actions=None, can_create=True):
    slug = slug or prefix
    full = f"{model._meta.app_label}:{prefix}"  # nombre con espacio de nombres de la app
    delete_roles = write_roles if delete_roles is None else delete_roles
    Form = form_class or modelform_factory(model, form=StyledModelForm, fields=fields)
    list_name = success_name or f"{full}_list"
    base_qs = queryset or (lambda request: model.objects.all())

    class List(RoleRequiredMixin, ListView):
        roles = view_roles
        template_name = "core/list.html"
        paginate_by = paginate

        def get_queryset(self):
            qs = base_qs(self.request)
            if ordering:
                qs = qs.order_by(*ordering)
            q = self.request.GET.get("q", "").strip()
            self.filter_form = filter_form(self.request.GET) if filter_form else None
            if q and search:
                cond = Q()
                for f in search:
                    cond |= Q(**{f"{f}__icontains": q})
                qs = qs.filter(cond)
            if self.filter_form is not None and self.filter_form.is_valid():
                qs = self.filter_form.apply(qs)
            return qs

        def get_context_data(self, **kw):
            ctx = super().get_context_data(**kw)
            user = self.request.user
            ctx.update(
                title=title, columns=[(h, _Fn(c) if callable(c) else c) for h, c in columns], prefix=full, has_search=bool(search),
                q=self.request.GET.get("q", ""), filter_form=self.filter_form,
                can_write=user.role in write_roles, can_delete=user.role in delete_roles,
                can_create=can_create and user.role in write_roles, new_label=new_label,
                create_url=reverse(f"{full}_create"), detail_name=detail_name,
                extra_actions=extra_actions or [],
            )
            return ctx

    class Create(RoleRequiredMixin, CreateView):
        roles = write_roles
        form_class = Form
        template_name = "core/form.html"

        def get_success_url(self):
            return reverse(list_name)

        def get_context_data(self, **kw):
            ctx = super().get_context_data(**kw)
            ctx.update(title=f"{new_label} · {title}", back_url=reverse(list_name))
            return ctx

        def form_valid(self, form):
            if hasattr(form, "set_user"):
                form.set_user(self.request.user)
            messages.success(self.request, "Registro creado correctamente.")
            return super().form_valid(form)

    class Update(RoleRequiredMixin, UpdateView):
        roles = write_roles
        form_class = Form
        template_name = "core/form.html"

        def get_queryset(self):
            return model.objects.all()

        def get_success_url(self):
            return reverse(list_name)

        def get_context_data(self, **kw):
            ctx = super().get_context_data(**kw)
            ctx.update(title=f"Editar · {title}", back_url=reverse(list_name))
            return ctx

        def form_valid(self, form):
            messages.success(self.request, "Cambios guardados.")
            return super().form_valid(form)

    class Delete(RoleRequiredMixin, DeleteView):
        roles = delete_roles
        template_name = "core/confirm_delete.html"

        def get_queryset(self):
            return model.objects.all()

        def get_success_url(self):
            return reverse(list_name)

        def get_context_data(self, **kw):
            ctx = super().get_context_data(**kw)
            ctx.update(title=f"Eliminar · {title}", back_url=reverse(list_name),
                       soft=hasattr(model, "soft_delete"))
            return ctx

        def form_valid(self, form):
            obj = self.get_object()
            try:
                if hasattr(obj, "soft_delete"):
                    obj.soft_delete()
                    messages.success(self.request, "Registro dado de baja (baja lógica).")
                else:
                    obj.delete()
                    messages.success(self.request, "Registro eliminado.")
            except ProtectedError:
                messages.error(self.request, "No se puede eliminar: tiene registros relacionados.")
            return redirect(self.get_success_url())

    return [
        path(f"{slug}/", List.as_view(), name=f"{prefix}_list"),
        path(f"{slug}/nuevo/", Create.as_view(), name=f"{prefix}_create"),
        path(f"{slug}/<int:pk>/editar/", Update.as_view(), name=f"{prefix}_edit"),
        path(f"{slug}/<int:pk>/eliminar/", Delete.as_view(), name=f"{prefix}_delete"),
    ]
