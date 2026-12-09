from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Employee

INPUT = {"class": "form-control"}


class EmployeeLoginForm(AuthenticationForm):
    """Форма входа, унаследованная от AuthenticationForm.

    Наследование нужно, чтобы переопределить подписи полей и классы
    Bootstrap, не меняя самой логики проверки логина и пароля.
    """

    username = forms.CharField(
        label="Имя пользователя",
        widget=forms.TextInput(attrs={**INPUT, "autofocus": True}),
    )
    password = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput(attrs=INPUT),
    )


class EmployeeRegistrationForm(UserCreationForm):
    """Регистрация нового сотрудника.

    UserCreationForm уже содержит username, password1 и password2 и выполняет
    проверку совпадения паролей и требований валидаторов. Дополнительные поля
    модели (ФИО, отдел, почта) добавляются через Meta.fields.
    """

    email = forms.EmailField(
        label="Электронная почта",
        required=True,
        widget=forms.EmailInput(attrs=INPUT),
        help_text="Нужна для восстановления пароля.",
    )

    class Meta:
        model = Employee
        fields = ("username", "full_name", "department", "email")
        widgets = {
            "username": forms.TextInput(attrs=INPUT),
            "full_name": forms.TextInput(attrs=INPUT),
            "department": forms.TextInput(attrs=INPUT),
        }
        labels = {
            "username": "Имя пользователя",
            "full_name": "ФИО",
            "department": "Отдел",
        }
        help_texts = {
            "username": "Латиница, цифры и символы @/./+/-/_ — до 150 символов.",
            "full_name": "Например: Иванов Иван Иванович.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update(INPUT)
        self.fields["password2"].widget.attrs.update(INPUT)
        self.fields["password1"].label = "Пароль"
        self.fields["password2"].label = "Повторите пароль"

    def clean_full_name(self) -> str:
        # Собственная проверка поля: ФИО состоит минимум из двух слов
        full_name = self.cleaned_data["full_name"].strip()
        if len(full_name.split()) < 2:
            raise forms.ValidationError(
                "Укажите фамилию и имя полностью."
            )
        return full_name

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        # Почта должна быть уникальной: на неё восстанавливается пароль
        if Employee.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "Сотрудник с такой почтой уже зарегистрирован."
            )
        return email


class EmployeeProfileForm(forms.ModelForm):
    """Редактирование собственного профиля.

    В форме только те поля, которые пользователь вправе менять: имя
    пользователя, пароль, права и группы здесь недоступны.
    """

    class Meta:
        model = Employee
        fields = ("full_name", "department", "email", "first_name", "last_name")
        widgets = {
            "full_name": forms.TextInput(attrs=INPUT),
            "department": forms.TextInput(attrs=INPUT),
            "email": forms.EmailInput(attrs=INPUT),
            "first_name": forms.TextInput(attrs=INPUT),
            "last_name": forms.TextInput(attrs=INPUT),
        }
        labels = {
            "full_name": "ФИО",
            "department": "Отдел",
            "email": "Электронная почта",
            "first_name": "Имя",
            "last_name": "Фамилия",
        }

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        duplicates = Employee.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk
        )
        if duplicates.exists():
            raise forms.ValidationError(
                "Сотрудник с такой почтой уже зарегистрирован."
            )
        return email
