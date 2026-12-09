"""Тесты форм: фильтрация списка и создание назначения."""

from datetime import timedelta

import pytest
from django.utils import timezone

from enrollments.forms import EnrollmentFilterForm, EnrollmentForm

# Тесты обращаются к базе: контекстные процессоры и формы читают данные
pytestmark = pytest.mark.django_db


def _payload(course, **overrides):
    data = {
        "course": course.pk,
        "deadline": (timezone.localdate() + timedelta(days=7)).isoformat(),
        "total_questions": 10,
        "lessons_completed": 0,
        "correct_answers": 0,
    }
    data.update(overrides)
    return data


def test_filter_form_is_unbound_and_has_no_errors():
    # Несвязанная форма не проверяется: страница списка открывается без параметров
    form = EnrollmentFilterForm()
    assert not form.is_bound
    assert not form.errors


def test_filter_form_rejects_short_query():
    form = EnrollmentFilterForm({"q": "И"})
    assert not form.is_valid()
    assert "q" in form.errors


def test_filter_form_rejects_broken_date():
    form = EnrollmentFilterForm({"deadline": "abc"})
    assert not form.is_valid()
    assert "deadline" in form.errors


def test_filter_form_rejects_unknown_sort():
    form = EnrollmentFilterForm({"sort": "../../etc"})
    assert not form.is_valid()
    assert "sort" in form.errors


def test_filter_form_accepts_existing_course(python_course):
    form = EnrollmentFilterForm({"course": python_course.pk})
    assert form.is_valid()
    assert form.cleaned_data["course"] == python_course


def test_enrollment_form_has_no_employee_field():
    # Владелец назначения определяется на сервере, а не в форме
    assert "employee" not in EnrollmentForm().fields


def test_enrollment_form_rejects_past_deadline(python_course):
    form = EnrollmentForm(
        data=_payload(
            python_course,
            deadline=(timezone.localdate() - timedelta(days=1)).isoformat(),
        )
    )
    assert not form.is_valid()
    assert "прошедшую дату" in form.errors["deadline"][0]


def test_enrollment_form_rejects_lessons_above_total(python_course):
    form = EnrollmentForm(data=_payload(python_course, lessons_completed=50))
    assert not form.is_valid()
    assert "всего 10 уроков" in form.errors["lessons_completed"][0]


def test_enrollment_form_rejects_answers_above_questions(python_course):
    form = EnrollmentForm(
        data=_payload(python_course, correct_answers=50, total_questions=10)
    )
    assert not form.is_valid()
    assert "correct_answers" in form.errors


def test_enrollment_form_detects_active_conflict(user, enrollment, qa_course):
    form = EnrollmentForm(data=_payload(qa_course))
    form.instance.employee = user
    # существующее активное назначение на другой курс не мешает
    assert form.is_valid()

    form = EnrollmentForm(data=_payload(enrollment.course))
    form.instance.employee = user
    assert not form.is_valid()
    assert "уже есть активное назначение" in form.errors["__all__"][0]


def test_enrollment_form_allows_same_course_for_another_employee(
    other_user, enrollment
):
    form = EnrollmentForm(data=_payload(enrollment.course))
    form.instance.employee = other_user
    assert form.is_valid()


def test_enrollment_form_ignores_itself_when_editing(enrollment):
    form = EnrollmentForm(data=_payload(enrollment.course), instance=enrollment)
    assert form.is_valid()
