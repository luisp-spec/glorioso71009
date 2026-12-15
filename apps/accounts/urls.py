from django.urls import path

from . import views

app_name = "accounts"
urlpatterns = [
    path("ingresar/", views.LoginView.as_view(), name="login"),
    path("salir/", views.LogoutView.as_view(), name="logout"),
    path("registro/", views.RegisterView.as_view(), name="register"),
    path("registro/enviado/", views.register_done, name="register_done"),
    path("usuarios/", views.UserListView.as_view(), name="user_list"),
    path("usuarios/nuevo/", views.UserCreateView.as_view(), name="user_create"),
    path("usuarios/<int:pk>/editar/", views.UserEditView.as_view(), name="user_edit"),
    path("usuarios/<int:pk>/decision/", views.UserDecisionView.as_view(), name="user_decision"),
]
