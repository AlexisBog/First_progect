import pytest
from django.conf import settings
from django.test import Client


@pytest.mark.django_db
def test_csrf_required_on_html_post():
    """POST-запит до HTML-форми без CSRF-токена повертає 403 Forbidden."""
    csrf_client = Client(enforce_csrf_checks=True)
    response = csrf_client.post(
        "/login/",
        {"username": "mykola", "password": "StrongPassword123!"},
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_security_middleware_and_headers_present():
    assert "django.middleware.security.SecurityMiddleware" in settings.MIDDLEWARE
    assert "django.middleware.csrf.CsrfViewMiddleware" in settings.MIDDLEWARE
    assert "django.middleware.clickjacking.XFrameOptionsMiddleware" in settings.MIDDLEWARE
    assert "csp.middleware.CSPMiddleware" in settings.MIDDLEWARE

    client = Client()
    response = client.get("/about/")
    assert response.status_code == 200
    assert response["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in response


@pytest.mark.django_db
def test_html_views_user_isolation(user, other_user, category_food, transaction):
    client = Client()
    client.force_login(other_user)
    response = client.get(f"/transactions/{transaction.id}/")
    assert response.status_code == 403
