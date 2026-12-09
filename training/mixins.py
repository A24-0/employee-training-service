"""Примеси представлений проекта.

DataMixin выносит рутинные операции, повторявшиеся в каждом представлении:
заголовок вкладки браузера, заголовок страницы, размер страницы списка и
формирование общего контекста.
"""


class DataMixin:
    """Общие данные и заголовки для классовых представлений."""

    # Название сервиса: подставляется в <title> после заголовка страницы
    site_title = "Сервис обучения сотрудников"
    # Заголовок конкретной страницы (h1 и вкладка браузера)
    page_title = ""
    # Количество объектов на странице для ListView
    paginate_by = 5

    def get_page_title(self) -> str:
        """Заголовок страницы. Переопределяется в дочерних представлениях."""
        return self.page_title

    def get_mixin_context(self, context: dict, **kwargs) -> dict:
        """Дополняет контекст общими данными и произвольными значениями."""
        page_title = self.get_page_title()
        context["page_title"] = page_title
        context["title"] = (
            f"{page_title} – {self.site_title}" if page_title else self.site_title
        )
        context["site_title"] = self.site_title
        context.update(kwargs)
        return context

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(context)
