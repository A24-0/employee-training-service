from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.generic import TemplateView

from training.mixins import DataMixin


class IndexView(DataMixin, TemplateView):
    """Главная страница: статический шаблон и общий контекст."""

    template_name = "homepage/index.html"
    page_title = "Главная"
    extra_context = {
        "welcome": "Сервис обучения сотрудников",
        "purpose": "учёт курсов, назначений и результатов обучения",
    }

    def get_mixin_context(self, context: dict, **kwargs) -> dict:
        # extra_context примешивается ListView/TemplateView до вызова метода,
        # поэтому здесь добавляем только вычисляемые значения
        return super().get_mixin_context(context, **kwargs)


index = IndexView.as_view()


def page_not_found(request: HttpRequest, exception=None) -> HttpResponse:
    # Страница проекта для отсутствующих объектов и неизвестных адресов
    return render(request, "404.html", status=404)
