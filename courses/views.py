import re

from django.db.models import Count, Q
from django.http import HttpRequest, HttpResponse, Http404
from django.shortcuts import render
from django.views.generic import CreateView, DetailView, ListView

from courses.forms import CourseForm
from courses.models import Course
from employees.models import Employee
from enrollments.models import Enrollment
from homepage.views import page_not_found
from training.mixins import DataMixin


class CourseListView(DataMixin, ListView):
    """Список курсов с поиском по названию и категории."""

    model = Course
    template_name = "courses/course_list.html"
    context_object_name = "courses"
    page_title = "Курсы"
    paginate_by = 12

    def get_queryset(self):
        # Поисковый запрос приходит через GET и проверяется здесь же
        self.query = self.request.GET.get("q", "").strip()
        queryset = Course.objects.annotate(
            active_count=Count(
                "enrollments",
                filter=Q(enrollments__status=Enrollment.Status.ACTIVE),
            )
        ).order_by("title")
        if self.query:
            # SQLite не приводит регистр кириллицы для icontains,
            # поэтому используется iregex с экранированным вводом
            pattern = re.escape(self.query)
            queryset = queryset.filter(
                Q(title__iregex=pattern) | Q(category__iregex=pattern)
            )
        return queryset

    def get_mixin_context(self, context: dict, **kwargs) -> dict:
        return super().get_mixin_context(
            context,
            query=self.query,
            found_count=context["page_obj"].paginator.count if context.get("page_obj")
            else len(context["courses"]),
            **kwargs,
        )


class CourseDetailView(DataMixin, DetailView):
    """Страница курса: открывается по слагу, а не по числовому id."""

    model = Course
    slug_field = "slug"
    slug_url_kwarg = "slug"
    template_name = "courses/course_detail.html"
    context_object_name = "course"

    def get(self, request, *args, **kwargs):
        # Отсутствующий курс показывает страницу проекта, а не техническую 404
        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            return page_not_found(request)

    def get_page_title(self) -> str:
        return self.object.title if self.object else "Курс"

    def get_mixin_context(self, context: dict, **kwargs) -> dict:
        # Обратная связь related_name="enrollments": активные назначения курса
        active_enrollments = (
            self.object.enrollments.active().select_related("employee").order_by("deadline")
        )
        return super().get_mixin_context(
            context,
            active_enrollments=active_enrollments,
            **kwargs,
        )


class CourseCreateView(DataMixin, CreateView):
    """Создание курса с загрузкой обложки."""

    model = Course
    form_class = CourseForm
    template_name = "courses/course_form.html"
    page_title = "Новый курс"

    def get_success_url(self) -> str:
        return self.object.get_absolute_url()


def available_courses(request: HttpRequest) -> HttpResponse:
    """Подбор курса сотруднику.

    Осталось функциональным представлением: результат зависит от параметра
    запроса и не является списком модели Course (условие «ещё не назначен»),
    поэтому переопределение get_queryset() в ListView не дало бы выигрыша.
    """
    employees = Employee.objects.order_by("full_name")
    employee_id = request.GET.get("employee", "").strip()
    courses_list = Course.objects.none()
    error = None
    if employee_id:
        if employee_id.isdigit() and Employee.objects.filter(pk=int(employee_id)).exists():
            # Курсы, на которые у сотрудника есть активное назначение
            assigned_course_ids = (
                Enrollment.objects.active()
                .filter(employee_id=int(employee_id))
                .values_list("course_id", flat=True)
            )
            courses_list = (
                Course.objects.exclude(pk__in=assigned_course_ids)
                .annotate(
                    active_count=Count(
                        "enrollments",
                        filter=Q(enrollments__status=Enrollment.Status.ACTIVE),
                    )
                )
                .order_by("title")
            )
        else:
            error = "Выберите сотрудника из списка."
    context = {
        "employees": employees,
        "employee_id": employee_id,
        "courses": courses_list,
        "error": error,
    }
    return render(request, "courses/available.html", context)
