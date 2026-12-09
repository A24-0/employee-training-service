from django import forms
from django.utils import timezone

from courses.models import Course
from employees.models import Employee

from .models import Enrollment


# =====================================================================
# ДЕМОНСТРАЦИЯ 3. ФОРМА ФИЛЬТРАЦИИ НА ОСНОВЕ forms.Form
# =====================================================================
# Вопрос: зачем forms.Form и чем она отличается от ModelForm?
#   forms.Form — форма «без модели»: поля объявляются вручную, Django
#   использует её как ВАЛИДАТОР входных данных (GET-параметров), ничего
#   не сохраняет в базу. У неё нет save(), нет Meta.model, нет привязки
#   к таблице.
#   forms.ModelForm (см. EnrollmentForm ниже) строится из модели через
#   Meta.model/Meta.fields: поля, типы и подписи берутся из модели
#   автоматически, а save() создаёт или обновляет строку в таблице.
# Вывод: для фильтрации нужна проверка параметров, а не запись в БД,
# поэтому forms.Form; для создания/редактирования назначения — ModelForm.
#
# Типы полей и их роль в фильтре:
#   CharField        — q, свободный текст (поиск по ФИО сотрудника);
#   ModelChoiceField — course/employee: значение проверяется по базе
#                      (существующий pk), в cleaned_data попадает объект;
#   ChoiceField      — status/sort: допустимы только коды из списков,
#                      произвольная строка из URL отклоняется;
#   DateField        — deadline: строку "2026-12-31" из адреса Django
#                      сам приводит к date или сообщает об ошибке;
#   required=False у всех — пустой GET (страница без параметров) валиден,
#   фильтр просто не применяется; ошибки при этом не 500, а сообщения
#   в шаблоне.
# Параметры полей: label — подпись в HTML, initial — значение по
# умолчанию, widget — как отрисовать (type="date", class="form-control"),
# empty_label — пункт «Все курсы», choices — список допустимых значений.
# =====================================================================
class EnrollmentFilterForm(forms.Form):
    """Форма фильтрации списка назначений на основе forms.Form."""

    STATUS_CHOICES = [
        ("", "Все"),
        (Enrollment.Status.ACTIVE, "Активные"),
        (Enrollment.Status.CANCELLED, "Отменённые"),
        (Enrollment.Status.COMPLETED, "Завершённые"),
    ]
    SORT_CHOICES = [
        ("deadline", "Сроку (сначала ближайшие)"),
        ("-deadline", "Сроку (сначала поздние)"),
        ("course", "Курсу"),
        ("employee", "Сотруднику"),
    ]

    # Поиск по ФИО сотрудника связанной модели
    q = forms.CharField(
        label="ФИО сотрудника :)",
        required=False,
        widget=forms.TextInput(
            attrs={
                "type": "search",
                "class": "form-control",
                "placeholder": "Например, Иванов",
            }
        ),
    )
    # Django проверит, что выбранный курс существует в базе
    course = forms.ModelChoiceField(
        queryset=Course.objects.order_by("title"),
        required=False,
        label="Курс",
        empty_label="Все курсы",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    employee = forms.ModelChoiceField(
        queryset=Employee.objects.order_by("full_name"),
        required=False,
        label="Сотрудник",
        empty_label="Все сотрудники",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    # Допустимы только коды статусов из перечисления модели
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        label="Статус",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    deadline = forms.DateField(
        required=False,
        label="Срок сдачи до",
        widget=forms.DateInput(
            attrs={"type": "date", "class": "form-control"},
            format="%Y-%m-%d",
        ),
    )
    sort = forms.ChoiceField(
        choices=SORT_CHOICES,
        required=False,
        # initial — только значение, отрисованное в <select> по умолчанию
        # (при пустом GET). Порядок списка задаёт представление: если форма
        # не связана с данными, оно берёт DEFAULT_SORT, а не initial формы.
        initial="deadline",
        label="Сортировать по",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def clean_q(self):
        # Пользовательская проверка: поиск по одному символу слишком широкий
        query = self.cleaned_data["q"].strip()
        if query and len(query) < 2:
            raise forms.ValidationError(
                "Введите не менее двух символов для поиска."
            )
        return query


class EnrollmentForm(forms.ModelForm):
    """Форма создания и редактирования назначения на основе ModelForm."""

    class Meta:
        model = Enrollment
        # Поля выбора сотрудника нет: владелец назначается на сервере
        # по текущему авторизованному пользователю
        fields = [
            "course",
            "deadline",
            "total_questions",
            "lessons_completed",
            "correct_answers",
        ]
        labels = {
            "course": "Курс",
            "deadline": "Срок сдачи",
            "total_questions": "Вопросов в тесте",
            "lessons_completed": "Пройдено уроков",
            "correct_answers": "Правильных ответов",
        }
        help_texts = {
            "deadline": "Дата, до которой сотрудник должен пройти курс.",
            "total_questions": "Число вопросов в итоговом тесте курса.",
        }
        widgets = {
            "deadline": forms.DateInput(
                attrs={"type": "date", "class": "form-control"},
                format="%Y-%m-%d",
            ),
            "employee": forms.Select(attrs={"class": "form-select"}),
            "course": forms.Select(attrs={"class": "form-select"}),
            "total_questions": forms.NumberInput(
                attrs={"class": "form-control", "min": 1}
            ),
            "lessons_completed": forms.NumberInput(
                attrs={"class": "form-control", "min": 0}
            ),
            "correct_answers": forms.NumberInput(
                attrs={"class": "form-control", "min": 0}
            ),
        }

    def clean_deadline(self):
        deadline = self.cleaned_data["deadline"]
        if deadline < timezone.localdate():
            raise forms.ValidationError(
                "Нельзя назначить курс на прошедшую дату."
            )
        return deadline

    def clean(self):
        cleaned = super().clean()
        # Сотрудник берётся из связанной с формой записи: представление
        # подставляет туда текущего пользователя до проверки
        employee = self.instance.employee if self.instance.employee_id else None
        course = cleaned.get("course")
        lessons_completed = cleaned.get("lessons_completed")
        correct_answers = cleaned.get("correct_answers")
        total_questions = cleaned.get("total_questions")

        # Правило модели: у сотрудника не может быть двух активных назначений
        # на один курс. Проверка перенесена из представления в форму, поэтому
        # работает одинаково для создания (CreateView) и правки (UpdateView)
        if employee and course:
            conflicts = Enrollment.objects.active().filter(
                employee=employee,
                course=course,
            )
            if self.instance.pk:
                # При редактировании запись не должна конфликтовать сама с собой
                conflicts = conflicts.exclude(pk=self.instance.pk)
            if conflicts.exists():
                self.add_error(
                    None,
                    "У сотрудника уже есть активное назначение на этот курс.",
                )

        if course and lessons_completed is not None:
            if lessons_completed > course.total_lessons:
                self.add_error(
                    "lessons_completed",
                    f"В курсе «{course.title}» всего "
                    f"{course.total_lessons} уроков.",
                )
        if total_questions and correct_answers is not None:
            if correct_answers > total_questions:
                self.add_error(
                    "correct_answers",
                    "Правильных ответов не может быть больше, "
                    "чем вопросов в тесте.",
                )
        return cleaned
