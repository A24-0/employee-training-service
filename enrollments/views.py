from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Count, F, Max, Min, Q
from django.db.models.functions import Round
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from courses.models import Course
from employees.models import Employee
from enrollments.forms import EnrollmentFilterForm, EnrollmentForm
from enrollments.models import Enrollment
from homepage.views import page_not_found
from training.mixins import DataMixin

# Допустимые значения параметра sort и соответствующие поля модели:
# пользовательский ввод не передаётся в order_by() напрямую
SORT_FIELDS = {
    "deadline": "deadline",
    "-deadline": "-deadline",
    "course": "course__title",
    "employee": "employee__full_name",
}
DEFAULT_SORT = "deadline"

# Разрешение, дающее право работать с назначениями всех сотрудников
MANAGE_ALL_PERMISSION = "enrollments.cancel_any_enrollment"


def can_manage_all(user) -> bool:
    '''Проверка права менеджера обучения: видеть и менять чужие назначения.'''
    return user.is_authenticated and user.has_perm(MANAGE_ALL_PERMISSION)


class EnrollmentListView(LoginRequiredMixin, DataMixin, ListView):
    """Список назначений: фильтрация, сортировка и постраничный вывод.

    Форма фильтрации получает request.GET: параметры адреса проверяются по
    типам, после чего из cleaned_data строятся условия filter(). Постраничный
    вывод выполняет сам ListView (paginate_by из DataMixin), а ссылки навигации
    сохраняют параметры фильтрации через {% querystring %}.
    """

    model = Enrollment
    template_name = "enrollments/enrollment_list.html"
    context_object_name = "enrollments"
    page_title = "Назначения курсов"

    def get_queryset(self):
        # Форма создаётся до queryset: её данные нужны для фильтрации
        self.filter_form = EnrollmentFilterForm(self.request.GET or None)
        self.sort = DEFAULT_SORT
        queryset = Enrollment.objects.with_related()
        # Сотрудник видит только свои назначения, менеджер обучения — все
        if not can_manage_all(self.request.user):
            queryset = queryset.filter(employee=self.request.user)

        if self.filter_form.is_valid():
            cleaned = self.filter_form.cleaned_data
            query = cleaned.get("q")
            course = cleaned.get("course")
            employee = cleaned.get("employee")
            status = cleaned.get("status")
            deadline = cleaned.get("deadline")
            self.sort = cleaned.get("sort") or DEFAULT_SORT

            # Поиск по ФИО сотрудника — строковому полю связанной модели
            if query:
                queryset = queryset.filter(employee__full_name__iregex=query)
            if course:
                queryset = queryset.filter(course=course)
            if employee:
                queryset = queryset.filter(employee=employee)
            if status:
                queryset = queryset.filter(status=status)
            if deadline:
                queryset = queryset.filter(deadline__lte=deadline)

        if self.sort not in SORT_FIELDS:
            self.sort = DEFAULT_SORT

        # Названия курса и сотрудника добавляются к каждой строке выборки
        # одним запросом. F() ссылается на столбец таблицы, вычисление
        # выполняет база данных, а не Python
        return queryset.annotate(
            course_title=F("course__title"),
            employee_name=F("employee__full_name"),
        ).order_by(SORT_FIELDS[self.sort], "id")

    def get_mixin_context(self, context: dict, **kwargs) -> dict:
        return super().get_mixin_context(
            context,
            form=self.filter_form,
            sort=self.sort,
            courses=Course.objects.order_by("title"),
            employees=Employee.objects.order_by("full_name"),
            **kwargs,
        )


class EnrollmentDetailView(LoginRequiredMixin, DataMixin, DetailView):
    """Карточка назначения."""

    model = Enrollment
    template_name = "enrollments/enrollment_detail.html"
    context_object_name = "enrollment"
    pk_url_kwarg = "enrollment_id"

    def get_queryset(self):
        # Курс и сотрудник загружаются вместе с назначением одним запросом
        return Enrollment.objects.with_related()

    def get_object(self, queryset=None):
        enrollment = super().get_object(queryset)
        # Чужое назначение недоступно: 403, а не страница другого сотрудника
        if enrollment.employee_id != self.request.user.pk and not can_manage_all(
            self.request.user
        ):
            raise PermissionDenied
        return enrollment

    def get(self, request, *args, **kwargs):
        # Отсутствующее назначение показывает страницу проекта «404»
        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            return page_not_found(request)

    def get_page_title(self) -> str:
        return f"Назначение №{self.object.id}" if self.object else "Назначение"


class EnrollmentCreateView(LoginRequiredMixin, DataMixin, CreateView):
    """Создание назначения."""

    model = Enrollment
    form_class = EnrollmentForm
    template_name = "enrollments/enrollment_form.html"
    page_title = "Новое назначение"

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Владелец назначения определяется на сервере по текущему пользователю:
        # поля выбора сотрудника в форме нет
        if form.instance.employee_id is None:
            form.instance.employee = self.request.user
        return form

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Назначение №{self.object.pk} создано.")
        return response

    def get_success_url(self) -> str:
        # После сохранения открывается карточка созданного назначения
        return reverse("enrollments:detail", kwargs={"enrollment_id": self.object.pk})

    def get_mixin_context(self, context: dict, **kwargs) -> dict:
        return super().get_mixin_context(context, is_edit=False, **kwargs)


class EnrollmentUpdateView(LoginRequiredMixin, DataMixin, UpdateView):
    """Редактирование назначения."""

    model = Enrollment
    form_class = EnrollmentForm
    template_name = "enrollments/enrollment_form.html"
    pk_url_kwarg = "enrollment_id"
    context_object_name = "enrollment"

    def get_queryset(self):
        return Enrollment.objects.with_related()

    def get_object(self, queryset=None):
        enrollment = super().get_object(queryset)
        # Редактировать можно только своё назначение (или имея право менеджера)
        if enrollment.employee_id != self.request.user.pk and not can_manage_all(
            self.request.user
        ):
            raise PermissionDenied
        return enrollment

    def get(self, request, *args, **kwargs):
        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            return page_not_found(request)

    def get_page_title(self) -> str:
        if not self.object:
            return "Назначение"
        return f"Редактирование назначения №{self.object.id}"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Изменения сохранены.")
        return response

    def get_success_url(self) -> str:
        return reverse("enrollments:detail", kwargs={"enrollment_id": self.object.pk})

    def get_mixin_context(self, context: dict, **kwargs) -> dict:
        return super().get_mixin_context(context, is_edit=True, **kwargs)


@login_required
@require_POST
def enrollment_cancel(request: HttpRequest, enrollment_id: int) -> HttpResponse:
    """Отмена назначения: меняется статус, запись остаётся в базе."""
    enrollment = Enrollment.objects.filter(pk=enrollment_id).first()
    if enrollment is None:
        return page_not_found(request)
    # Отменять чужое назначение может только владелец права менеджера
    if enrollment.employee_id != request.user.pk and not can_manage_all(request.user):
        raise PermissionDenied
    if enrollment.status == Enrollment.Status.CANCELLED:
        messages.info(request, "Назначение уже отменено.")
    else:
        enrollment.cancel()
        messages.success(request, "Назначение отменено.")
    return redirect("enrollments:detail", enrollment_id=enrollment.pk)


def statistics(request: HttpRequest) -> HttpResponse:
    summary = Course.objects.aggregate(
        courses_count=Count("id"),
        min_lessons=Min("total_lessons"),
        max_lessons=Max("total_lessons"),
        avg_lessons=Round(Avg("total_lessons"), 1),
    )
    # Подсчёт по статусам через методы пользовательского менеджера
    active_count = Enrollment.objects.active().count()
    cancelled_count = Enrollment.objects.cancelled().count()
    completed_count = Enrollment.objects.completed().count()
    overdue_count = Enrollment.objects.overdue().count()

    # Запрос строится от Course, поэтому курсы без назначений тоже попадают
    # в результат (аналог LEFT JOIN); считаются назначения по статусам
    by_course = (
        Course.objects
        .annotate(
            course_title=F("title"),
            enrollments_count=Count(
                "enrollments",
                filter=Q(enrollments__status=Enrollment.Status.ACTIVE),
            ),
            completed_count=Count(
                "enrollments",
                filter=Q(enrollments__status=Enrollment.Status.COMPLETED),
            ),
        )
        .values("course_title", "enrollments_count", "completed_count")
        .order_by("-enrollments_count", "course_title")
    )
    # Группировка активных назначений по отделу сотрудника
    by_department = (
        Enrollment.objects.active()
        .values(department=F("employee__department"))
        .annotate(enrollments_count=Count("id"))
        .order_by("-enrollments_count", "department")
    )
    # Условие на результат агрегации (аналог HAVING)
    popular = by_course.filter(enrollments_count__gt=1)
    # Просроченные активные назначения
    overdue = (
        Enrollment.objects.overdue()
        .annotate(
            employee_name=F("employee__full_name"),
            course_title=F("course__title"),
        )
        .values("id", "employee_name", "course_title", "deadline")
        .order_by("deadline")
    )
    context = {
        "summary": summary,
        "active_count": active_count,
        "cancelled_count": cancelled_count,
        "completed_count": completed_count,
        "overdue_count": overdue_count,
        "by_course": by_course,
        "by_department": by_department,
        "popular": popular,
        "overdue": overdue,
    }
    return render(request, "enrollments/statistics.html", context)
