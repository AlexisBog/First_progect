from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    # Транзакції
    path("transactions/", views.transactions_list, name="transactions"),
    path("transactions/add/", views.transaction_create, name="add-transaction"),
    path(
        "transactions/<int:transaction_id>/",
        views.transaction_detail,
        name="transaction-detail",
    ),
    path(
        "transactions/<int:transaction_id>/edit/",
        views.transaction_update,
        name="edit-transaction",
    ),
    path(
        "transactions/<int:transaction_id>/delete/",
        views.transaction_delete,
        name="delete-transaction",
    ),
    # Бюджети
    path("budgets/", views.budgets_list, name="budgets"),
    path("budgets/add/", views.budget_create, name="add-budget"),
    path("budgets/<int:budget_id>/edit/", views.budget_update, name="edit-budget"),
    path("budgets/<int:budget_id>/delete/", views.budget_delete, name="delete-budget"),
    # Звіти та сторінки
    path("reports/", views.reports, name="reports"),
    path("about/", views.about, name="about"),
    # Автентифікація
    path("register/", views.register, name="register"),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
]
