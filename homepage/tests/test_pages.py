"""Тесты главной страницы и страницы 404."""

import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_index_uses_template_view(api_client):
    response = api_client.get(reverse("homepage:index"))
    assert response.status_code == 200
    assert "homepage/index.html" in [t.name for t in response.templates]


@pytest.mark.django_db
def test_index_has_title_from_mixin(api_client):
    response = api_client.get(reverse("homepage:index"))
    assert response.context["page_title"] == "Главная"
    assert "Главная" in response.context["title"]


@pytest.mark.django_db
def test_unknown_url_returns_site_404(api_client):
    response = api_client.get("/net-takoy-stranicy/")
    assert response.status_code == 404
    assert "404 – страница не найдена" in response.content.decode()
