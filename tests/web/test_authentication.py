import pytest


@pytest.mark.django_db
def test_obtain_jwt_token(api_client, user):
    response = api_client.post(
        "/api/token/",
        {"username": "mykola", "password": "StrongPassword123!"},
        format="json",
    )
    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" in response.data


@pytest.mark.django_db
def test_refresh_jwt_token(api_client, user):
    token_resp = api_client.post(
        "/api/token/",
        {"username": "mykola", "password": "StrongPassword123!"},
        format="json",
    )
    refresh_token = token_resp.data["refresh"]

    response = api_client.post(
        "/api/token/refresh/",
        {"refresh": refresh_token},
        format="json",
    )
    assert response.status_code == 200
    assert "access" in response.data


@pytest.mark.django_db
def test_invalid_credentials_return_401(api_client, user):
    response = api_client.post(
        "/api/token/",
        {"username": "mykola", "password": "wrong-password"},
        format="json",
    )
    assert response.status_code == 401


@pytest.mark.django_db
@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/transactions/",
        "/api/budgets/",
        "/api/categories/",
        "/api/statistics/",
        "/api/transactions/monthly-report/",
    ],
)
def test_unauthenticated_requests_return_401(api_client, endpoint):
    response = api_client.get(endpoint)
    assert response.status_code == 401


@pytest.mark.django_db
def test_authenticated_bearer_header_access(api_client, user):
    token_resp = api_client.post(
        "/api/token/",
        {"username": "mykola", "password": "StrongPassword123!"},
        format="json",
    )
    access = token_resp.data["access"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    response = api_client.get("/api/transactions/")
    assert response.status_code == 200
    assert isinstance(response.data, list)
