from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, TemplateView, UpdateView

from .forms import EmployeeProfileForm, EmployeeRegistrationForm
from .models import Employee


class RegisterView(SuccessMessageMixin, CreateView):
    """Регистрация сотрудника: создаётся учётная запись пользователя."""

    model = Employee
    form_class = EmployeeRegistrationForm
    template_name = "employees/register.html"
    success_url = reverse_lazy("employees:register_done")
    success_message = "Учётная запись создана. Войдите под своим именем пользователя."

    def form_valid(self, form):
        response = super().form_valid(form)
        # Пароль в UserCreationForm хранится как хеш: save() формы уже
        # вызвал set_password(), поэтому открытый пароль в базу не попадает
        return response


class RegisterDoneView(TemplateView):
    """Страница успешной регистрации."""

    template_name = "employees/register_done.html"


class ProfileView(LoginRequiredMixin, DetailView):
    """Профиль текущего пользователя.

    Объект не берётся по идентификатору из адреса: страница всегда показывает
    владельца сессии, поэтому чужой профиль открыть нельзя.
    """

    model = Employee
    template_name = "employees/profile.html"
    context_object_name = "employee"

    def get_object(self, queryset=None) -> Employee:
        return self.request.user


class ProfileUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    """Редактирование собственного профиля."""

    model = Employee
    form_class = EmployeeProfileForm
    template_name = "employees/profile_form.html"
    context_object_name = "employee"
    success_url = reverse_lazy("employees:profile")
    success_message = "Профиль обновлён."

    def get_object(self, queryset=None) -> Employee:
        # Пользователь редактирует только свою запись
        return self.request.user
