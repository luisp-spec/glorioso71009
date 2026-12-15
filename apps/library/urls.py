from django.urls import path

from . import views

app_name = "library"
urlpatterns = views.book_urls + [
    path("biblioteca/prestamos/", views.LoanList.as_view(), name="loan_list"),
    path("biblioteca/prestamos/nuevo/", views.LoanCreate.as_view(), name="loan_create"),
    path("biblioteca/prestamos/<int:pk>/devolver/", views.LoanReturn.as_view(), name="loan_return"),
]
