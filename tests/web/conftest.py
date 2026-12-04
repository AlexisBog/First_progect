from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from transactions.models import Budget, Category, Transaction


@pytest.fixture(autouse=True)
def _disable_ssl_redirect_for_tests(settings):
    """Тестовий клієнт працює по HTTP, тому вимикаємо редирект на HTTPS у тестах."""
    settings.SECURE_SSL_REDIRECT = False


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(username="mykola", password="StrongPassword123!")


@pytest.fixture
def other_user(db):
    return User.objects.create_user(username="oksana", password="StrongPassword123!")


@pytest.fixture
def staff_user(db):
    return User.objects.create_user(
        username="manager",
        password="StrongPassword123!",
        is_staff=True,
    )


@pytest.fixture
def category_food(db):
    return Category.objects.create(name="Їжа", icon="🍔", description="Продукти та кафе")


@pytest.fixture
def category_salary(db):
    return Category.objects.create(name="Зарплата", icon="💰", description="Основний дохід")


@pytest.fixture
def transaction(user, category_food):
    return Transaction.objects.create(
        user=user,
        category=category_food,
        amount=Decimal("450.00"),
        transaction_type=Transaction.EXPENSE,
        date=date(2026, 12, 1),
        description="Обід у кафе",
    )


@pytest.fixture
def budget(user, category_food):
    return Budget.objects.create(
        user=user,
        category=category_food,
        month=12,
        year=2026,
        limit=Decimal("2000.00"),
    )
