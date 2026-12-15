from datetime import timedelta

from django import forms
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView

from apps.accounts.roles import MANAGE, Role
from apps.core.crud import crud_urls
from apps.core.forms import StyledModelForm
from apps.core.mixins import RoleRequiredMixin
from apps.students.models import Student

from .models import Book, Loan

LIB_VIEW = (Role.SUPERADMIN, Role.DIRECTOR, Role.STAFF, Role.TEACHER, Role.EVALUATOR)


class LoanForm(StyledModelForm):
    class Meta:
        model = Loan
        fields = ["book", "student", "loaned_at", "due_date", "notes"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["student"].queryset = Student.objects.active()
        self.fields["notes"].widget.attrs.pop("required", None)
        self.fields["due_date"].initial = timezone.localdate() + timedelta(days=7)


class LoanList(RoleRequiredMixin, ListView):
    roles = LIB_VIEW
    template_name = "library/loans.html"
    paginate_by = 25

    def get_queryset(self):
        qs = Loan.objects.select_related("book", "student")
        st = self.request.GET.get("state")
        if st == "open":
            qs = qs.filter(returned_at__isnull=True)
        elif st == "overdue":
            qs = qs.filter(returned_at__isnull=True, due_date__lt=timezone.localdate())
        elif st == "returned":
            qs = qs.filter(returned_at__isnull=False)
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(book__title__icontains=q) | Q(student__paternal_surname__icontains=q)
                           | Q(student__first_name__icontains=q))
        return qs

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx.update(state=self.request.GET.get("state", ""), q=self.request.GET.get("q", ""),
                   can_write=self.request.user.role in MANAGE)
        return ctx


class LoanCreate(RoleRequiredMixin, CreateView):
    roles = MANAGE
    form_class = LoanForm
    template_name = "core/form.html"
    success_url = reverse_lazy("library:loan_list")
    extra_context = {"title": "Registrar préstamo", "back_url": reverse_lazy("library:loan_list")}

    def form_valid(self, form):
        form.instance.registered_by = self.request.user
        messages.success(self.request, "Préstamo registrado.")
        return super().form_valid(form)


class LoanReturn(RoleRequiredMixin, View):
    roles = MANAGE

    def post(self, request, pk):
        loan = get_object_or_404(Loan, pk=pk, returned_at__isnull=True)
        loan.returned_at = timezone.localdate()
        loan.save(update_fields=["returned_at"])
        messages.success(request, "Devolución registrada.")
        return redirect("library:loan_list")


class BookForm(StyledModelForm):
    class Meta:
        model = Book
        fields = ["inventory_code", "title", "author", "category", "publisher", "year", "copies", "location"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for f in ("author", "category", "publisher", "year", "location"):
            self.fields[f].widget.attrs.pop("required", None)


book_urls = crud_urls(
    model=Book, prefix="book", slug="biblioteca/libros", title="Biblioteca · Libros", form_class=BookForm,
    columns=[("Código", "inventory_code"), ("Título", "title"), ("Autor", "author"), ("Clasificación", "category"),
             ("Ejemplares", "copies"), ("Disponibles", "available")],
    search=("title", "author", "inventory_code", "category"), view_roles=LIB_VIEW, write_roles=MANAGE,
    new_label="Nuevo libro")
