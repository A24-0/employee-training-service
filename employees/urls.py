from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views
from .forms import EmployeeLoginForm

app_name = "employees"

urlpatterns = [
    # Вход и выход: стандартные представления Django с собственными шаблонами
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="employees/login.html",
            authentication_form=EmployeeLoginForm,
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),
    # Регистрация и страница успешной регистрации
    path("register/", views.RegisterView.as_view(), name="register"),
    path("register/done/", views.RegisterDoneView.as_view(), name="register_done"),
    # Профиль: просмотр и редактирование только своего профиля
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("profile/edit/", views.ProfileUpdateView.as_view(), name="profile_edit"),
    # Смена пароля авторизованным пользователем
    path(
        "password/change/",
        auth_views.PasswordChangeView.as_view(
            template_name="employees/password_change_form.html",
            success_url=reverse_lazy("employees:password_change_done"),
        ),
        name="password_change",
    ),
    path(
        "password/change/done/",
        auth_views.PasswordChangeDoneView.as_view(
            template_name="employees/password_change_done.html",
        ),
        name="password_change_done",
    ),
    # Восстановление пароля по электронной почте
    path(
        "password/reset/",
        auth_views.PasswordResetView.as_view(
            template_name="employees/password_reset_form.html",
            email_template_name="employees/password_reset_email.html",
            subject_template_name="employees/password_reset_subject.txt",
            success_url=reverse_lazy("employees:password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password/reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="employees/password_reset_done.html",
        ),
        name="password_reset_done",
    ),
    path(
        "password/reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="employees/password_reset_confirm.html",
            success_url=reverse_lazy("employees:password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "password/reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="employees/password_reset_complete.html",
        ),
        name="password_reset_complete",
    ),
]
