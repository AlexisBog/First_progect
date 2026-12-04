from datetime import date
from decimal import Decimal

import pytest

from transactions.models import Transaction


@pytest.mark.django_db
def test_create_transaction_sets_owner(api_client, user, category_salary):
    api_client.force_authenticate(user=user)
    response = api_client.post(
        "/api/transactions/",
        {
            "category_id": category_salary.id,
            "amount": "15000.00",
            "transaction_type": "income",
            "date": "2026-12-01",
            "description": "Зарплата за грудень",
        },
        format="json",
    )
    assert response.status_code == 201
    assert response.data["user"] == user.id
    assert response.data["username"] == user.username
    assert response.data["category"]["id"] == category_salary.id


@pytest.mark.django_db
def test_user_sees_only_own_transactions(
    api_client, user, other_user, category_food, transaction
):
    Transaction.objects.create(
        user=other_user,
        category=category_food,
        amount=Decimal("999.00"),
        transaction_type=Transaction.EXPENSE,
        date=date(2026, 12, 2),
        description="Чужа витрата",
    )

    api_client.force_authenticate(user=user)
    response = api_client.get("/api/transactions/")
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["id"] == transaction.id
    assert response.data[0]["user"] == user.id


@pytest.mark.django_db
def test_retrieve_own_transaction(api_client, user, transaction):
    api_client.force_authenticate(user=user)
    response = api_client.get(f"/api/transactions/{transaction.id}/")
    assert response.status_code == 200
    assert response.data["amount"] == "450.00"


@pytest.mark.django_db
def test_put_update_own_transaction(api_client, user, category_food, transaction):
    api_client.force_authenticate(user=user)
    response = api_client.put(
        f"/api/transactions/{transaction.id}/",
        {
            "category_id": category_food.id,
            "amount": "800.00",
            "transaction_type": "expense",
            "date": "2026-12-03",
            "description": "Оновлена вечеря",
        },
        format="json",
    )
    assert response.status_code == 200
    assert response.data["amount"] == "800.00"
    assert response.data["description"] == "Оновлена вечеря"


@pytest.mark.django_db
def test_patch_update_own_transaction(api_client, user, transaction):
    api_client.force_authenticate(user=user)
    response = api_client.patch(
        f"/api/transactions/{transaction.id}/",
        {"amount": "600.00"},
        format="json",
    )
    assert response.status_code == 200
    assert response.data["amount"] == "600.00"


@pytest.mark.django_db
def test_delete_own_transaction(api_client, user, transaction):
    api_client.force_authenticate(user=user)
    response = api_client.delete(f"/api/transactions/{transaction.id}/")
    assert response.status_code == 204
    assert not Transaction.objects.filter(id=transaction.id).exists()


@pytest.mark.django_db
def test_cannot_access_other_users_transaction(
    api_client, user, other_user, category_food
):
    other_tx = Transaction.objects.create(
        user=other_user,
        category=category_food,
        amount=Decimal("200.00"),
        transaction_type=Transaction.EXPENSE,
        date=date(2026, 12, 1),
    )

    api_client.force_authenticate(user=user)
    assert api_client.get(f"/api/transactions/{other_tx.id}/").status_code == 404
    assert (
        api_client.patch(
            f"/api/transactions/{other_tx.id}/", {"amount": "1.00"}, format="json"
        ).status_code
        == 404
    )
    assert api_client.delete(f"/api/transactions/{other_tx.id}/").status_code == 404


@pytest.mark.django_db
def test_filter_transactions_by_type_and_dates(
    api_client, user, category_food, category_salary, transaction
):
    Transaction.objects.create(
        user=user,
        category=category_salary,
        amount=Decimal("10000.00"),
        transaction_type=Transaction.INCOME,
        date=date(2026, 12, 10),
        description="Бонус",
    )

    api_client.force_authenticate(user=user)

    resp_income = api_client.get("/api/transactions/?type=income")
    assert resp_income.status_code == 200
    assert len(resp_income.data) == 1
    assert resp_income.data[0]["transaction_type"] == "income"

    resp_dates = api_client.get(
        "/api/transactions/?date_from=2026-12-05&date_to=2026-12-31"
    )
    assert resp_dates.status_code == 200
    assert len(resp_dates.data) == 1
    assert resp_dates.data[0]["description"] == "Бонус"


@pytest.mark.django_db
def test_search_and_ordering_transactions(
    api_client, user, category_food, transaction
):
    Transaction.objects.create(
        user=user,
        category=category_food,
        amount=Decimal("1200.00"),
        transaction_type=Transaction.EXPENSE,
        date=date(2026, 12, 2),
        description="Супермаркет",
    )

    api_client.force_authenticate(user=user)

    search_resp = api_client.get("/api/transactions/?search=Супермаркет")
    assert search_resp.status_code == 200
    assert len(search_resp.data) == 1
    assert search_resp.data[0]["amount"] == "1200.00"

    order_resp = api_client.get("/api/transactions/?ordering=-amount")
    assert order_resp.status_code == 200
    assert order_resp.data[0]["amount"] == "1200.00"
    assert order_resp.data[1]["amount"] == "450.00"


@pytest.mark.django_db
def test_pagination_transactions(api_client, user, category_food):
    for i in range(5):
        Transaction.objects.create(
            user=user,
            category=category_food,
            amount=Decimal("100.00") + i,
            transaction_type=Transaction.EXPENSE,
            date=date(2026, 12, i + 1),
        )

    api_client.force_authenticate(user=user)
    response = api_client.get("/api/transactions/?page=1&page_size=2")
    assert response.status_code == 200
    assert response.data["count"] == 5
    assert len(response.data["results"]) == 2


@pytest.mark.django_db
def test_monthly_report_action(
    api_client, user, category_food, category_salary, transaction
):
    Transaction.objects.create(
        user=user,
        category=category_salary,
        amount=Decimal("5000.00"),
        transaction_type=Transaction.INCOME,
        date=date(2026, 12, 2),
    )

    api_client.force_authenticate(user=user)
    response = api_client.get("/api/transactions/monthly-report/?month=12&year=2026")
    assert response.status_code == 200
    assert response.data["income"] == "5000.00"
    assert response.data["expense"] == "450.00"
    assert response.data["balance"] == "4550.00"
    assert len(response.data["by_category"]) == 1


@pytest.mark.django_db
def test_monthly_report_invalid_params(api_client, user):
    api_client.force_authenticate(user=user)
    response = api_client.get("/api/transactions/monthly-report/?month=15&year=2026")
    assert response.status_code == 400


@pytest.mark.django_db
def test_export_csv_action(api_client, user, transaction):
    api_client.force_authenticate(user=user)
    response = api_client.get("/api/transactions/export-csv/")
    assert response.status_code == 200
    assert "text/csv" in response["Content-Type"]
    body = response.content.decode("utf-8")
    assert "450.00" in body


@pytest.mark.django_db
def test_create_transaction_invalid_amount(api_client, user, category_food):
    api_client.force_authenticate(user=user)
    response = api_client.post(
        "/api/transactions/",
        {
            "category_id": category_food.id,
            "amount": "-50.00",
            "transaction_type": "expense",
            "date": "2026-12-01",
        },
        format="json",
    )
    assert response.status_code == 400


@pytest.mark.django_db
def test_export_csv_escapes_formula_injection(api_client, user, category_food):
    Transaction.objects.create(
        user=user,
        category=category_food,
        amount=Decimal("10.00"),
        transaction_type=Transaction.EXPENSE,
        date=date(2026, 12, 1),
        description="=HYPERLINK(\"http://evil.example\")",
    )
    api_client.force_authenticate(user=user)
    body = api_client.get("/api/transactions/export-csv/").content.decode("utf-8")
    assert "'=HYPERLINK" in body
    assert ",=HYPERLINK" not in body
