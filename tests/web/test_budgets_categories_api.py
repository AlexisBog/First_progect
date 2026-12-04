from datetime import date
from decimal import Decimal

import pytest

from transactions.models import Budget, Category, Transaction


@pytest.mark.django_db
def test_list_categories_authenticated(api_client, user, category_food):
    api_client.force_authenticate(user=user)
    response = api_client.get("/api/categories/")
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["name"] == "Їжа"


@pytest.mark.django_db
def test_regular_user_cannot_create_category(api_client, user):
    api_client.force_authenticate(user=user)
    response = api_client.post(
        "/api/categories/",
        {"name": "Подорожі", "icon": "✈️"},
        format="json",
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_staff_user_can_crud_category(api_client, staff_user):
    api_client.force_authenticate(user=staff_user)

    create_resp = api_client.post(
        "/api/categories/",
        {"name": "Подорожі", "icon": "✈️", "description": "Квитки та готелі"},
        format="json",
    )
    assert create_resp.status_code == 201
    cat_id = create_resp.data["id"]

    patch_resp = api_client.patch(
        f"/api/categories/{cat_id}/",
        {"icon": "🌍"},
        format="json",
    )
    assert patch_resp.status_code == 200
    assert patch_resp.data["icon"] == "🌍"

    delete_resp = api_client.delete(f"/api/categories/{cat_id}/")
    assert delete_resp.status_code == 204
    assert not Category.objects.filter(id=cat_id).exists()


@pytest.mark.django_db
def test_nested_category_transactions_endpoint(
    api_client, user, other_user, category_food, transaction
):
    Transaction.objects.create(
        user=other_user,
        category=category_food,
        amount=Decimal("300.00"),
        transaction_type=Transaction.EXPENSE,
        date=date(2026, 12, 3),
    )

    api_client.force_authenticate(user=user)
    response = api_client.get(f"/api/categories/{category_food.id}/transactions/")
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["id"] == transaction.id


@pytest.mark.django_db
def test_create_budget_sets_user(api_client, user, category_food):
    api_client.force_authenticate(user=user)
    response = api_client.post(
        "/api/budgets/",
        {
            "category_id": category_food.id,
            "month": 12,
            "year": 2026,
            "limit": "3500.00",
        },
        format="json",
    )
    assert response.status_code == 201
    assert response.data["user"] == user.id
    assert response.data["limit"] == "3500.00"


@pytest.mark.django_db
def test_duplicate_budget_returns_400(api_client, user, category_food, budget):
    api_client.force_authenticate(user=user)
    response = api_client.post(
        "/api/budgets/",
        {
            "category_id": category_food.id,
            "month": 12,
            "year": 2026,
            "limit": "4000.00",
        },
        format="json",
    )
    assert response.status_code == 400


@pytest.mark.django_db
def test_budget_exceeded_calculation_and_action(
    api_client, user, category_food, budget
):
    Transaction.objects.create(
        user=user,
        category=category_food,
        amount=Decimal("2500.00"),
        transaction_type=Transaction.EXPENSE,
        date=date(2026, 12, 5),
    )

    api_client.force_authenticate(user=user)
    detail_resp = api_client.get(f"/api/budgets/{budget.id}/")
    assert detail_resp.status_code == 200
    assert detail_resp.data["spent"] == "2500.00"
    assert detail_resp.data["remaining"] == "-500.00"
    assert detail_resp.data["is_exceeded"] is True

    exceeded_resp = api_client.get("/api/budgets/exceeded/")
    assert exceeded_resp.status_code == 200
    assert len(exceeded_resp.data) == 1


@pytest.mark.django_db
def test_cannot_access_other_users_budget(api_client, user, other_user, category_food):
    other_budget = Budget.objects.create(
        user=other_user,
        category=category_food,
        month=11,
        year=2026,
        limit=Decimal("1000.00"),
    )
    api_client.force_authenticate(user=user)
    assert api_client.get(f"/api/budgets/{other_budget.id}/").status_code == 404
    assert api_client.delete(f"/api/budgets/{other_budget.id}/").status_code == 404


@pytest.mark.django_db
def test_statistics_endpoint(api_client, user, transaction, budget):
    api_client.force_authenticate(user=user)
    response = api_client.get("/api/statistics/")
    assert response.status_code == 200
    assert response.data["transactions"] == 1
    assert response.data["budgets"] == 1
    assert response.data["expense_total"] == "450.00"
    # глобальні дані інших користувачів не розкриваються
    assert "users" not in response.data


@pytest.mark.django_db
def test_swagger_docs_and_schema_accessible(api_client):
    schema_resp = api_client.get("/api/schema/")
    assert schema_resp.status_code == 200

    docs_resp = api_client.get("/api/docs/")
    assert docs_resp.status_code == 200
