from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date

from .forms import BudgetForm, RegisterForm, TransactionForm
from .models import Budget, Transaction

PAGE_SIZE = 10


def _parse_date(value):
    """Повертає дату з рядка YYYY-MM-DD або None, якщо рядок некоректний."""
    try:
        return parse_date(value) if value else None
    except ValueError:
        return None


def _get_own_transaction(request, transaction_id):
    transaction = get_object_or_404(
        Transaction.objects.select_related("category", "user"), pk=transaction_id
    )
    if transaction.user_id != request.user.id:
        raise PermissionDenied("Доступ заборонено.")
    return transaction


def _get_own_budget(request, budget_id):
    budget = get_object_or_404(
        Budget.objects.select_related("category", "user"), pk=budget_id
    )
    if budget.user_id != request.user.id:
        raise PermissionDenied("Доступ заборонено.")
    return budget


# ---------- Головна ----------

def dashboard(request):
    if not request.user.is_authenticated:
        return render(request, "welcome.html", {"title": "Головна"})

    today = timezone.localdate()
    context = {
        "title": "Панель керування",
        "stats": Transaction.get_monthly_stats(request.user, today.month, today.year),
        "totals": Transaction.get_totals(request.user),
        "recent_transactions": Transaction.objects.filter(user=request.user)
        .select_related("category")[:5],
    }
    return render(request, "dashboard.html", context)


# ---------- Транзакції ----------

@login_required
def transactions_list(request):
    transactions = Transaction.objects.filter(user=request.user).select_related(
        "category"
    )

    filter_type = request.GET.get("type", "")
    if filter_type in (Transaction.INCOME, Transaction.EXPENSE):
        transactions = transactions.filter(transaction_type=filter_type)
    else:
        filter_type = ""

    date_from = _parse_date(request.GET.get("date_from"))
    date_to = _parse_date(request.GET.get("date_to"))
    if date_from:
        transactions = transactions.filter(date__gte=date_from)
    if date_to:
        transactions = transactions.filter(date__lte=date_to)

    params = {
        "type": filter_type,
        "date_from": date_from.isoformat() if date_from else "",
        "date_to": date_to.isoformat() if date_to else "",
    }
    querystring = urlencode({key: value for key, value in params.items() if value})

    page_obj = Paginator(transactions, PAGE_SIZE).get_page(request.GET.get("page"))

    context = {
        "title": "Мої транзакції",
        "page_obj": page_obj,
        "filter_type": filter_type,
        "date_from": params["date_from"],
        "date_to": params["date_to"],
        "querystring": querystring,
    }
    return render(request, "transactions.html", context)


@login_required
def transaction_detail(request, transaction_id):
    transaction = _get_own_transaction(request, transaction_id)
    context = {"title": "Деталі транзакції", "transaction": transaction}
    return render(request, "transaction_detail.html", context)


@login_required
def transaction_create(request):
    if request.method == "POST":
        form = TransactionForm(request.POST)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.user = request.user
            transaction.save()
            messages.success(request, "Транзакцію створено.")
            return redirect("transaction-detail", transaction_id=transaction.id)
    else:
        form = TransactionForm(initial={"date": timezone.localdate()})

    return render(
        request,
        "transaction_form.html",
        {"title": "Нова транзакція", "form": form, "cancel_url": "transactions"},
    )


@login_required
def transaction_update(request, transaction_id):
    transaction = _get_own_transaction(request, transaction_id)

    if request.method == "POST":
        form = TransactionForm(request.POST, instance=transaction)
        if form.is_valid():
            form.save()
            messages.success(request, "Транзакцію оновлено.")
            return redirect("transaction-detail", transaction_id=transaction.id)
    else:
        form = TransactionForm(instance=transaction)

    return render(
        request,
        "transaction_form.html",
        {"title": "Редагування транзакції", "form": form, "cancel_url": "transactions"},
    )


@login_required
def transaction_delete(request, transaction_id):
    transaction = _get_own_transaction(request, transaction_id)

    if request.method == "POST":
        transaction.delete()
        messages.success(request, "Транзакцію видалено.")
        return redirect("transactions")

    return render(
        request,
        "transaction_confirm_delete.html",
        {"title": "Видалення транзакції", "transaction": transaction},
    )


# ---------- Бюджети ----------

@login_required
def budgets_list(request):
    budgets = Budget.objects.filter(user=request.user).select_related(
        "category", "user"
    )
    return render(request, "budgets.html", {"title": "Бюджети", "budgets": budgets})


@login_required
def budget_create(request):
    if request.method == "POST":
        form = BudgetForm(request.POST, user=request.user)
        if form.is_valid():
            budget = form.save(commit=False)
            budget.user = request.user
            budget.save()
            messages.success(request, "Бюджет створено.")
            return redirect("budgets")
    else:
        today = timezone.localdate()
        form = BudgetForm(
            initial={"month": today.month, "year": today.year}, user=request.user
        )

    return render(
        request,
        "budget_form.html",
        {"title": "Новий бюджет", "form": form, "cancel_url": "budgets"},
    )


@login_required
def budget_update(request, budget_id):
    budget = _get_own_budget(request, budget_id)

    if request.method == "POST":
        form = BudgetForm(request.POST, instance=budget, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Бюджет оновлено.")
            return redirect("budgets")
    else:
        form = BudgetForm(instance=budget, user=request.user)

    return render(
        request,
        "budget_form.html",
        {"title": "Редагування бюджету", "form": form, "cancel_url": "budgets"},
    )


@login_required
def budget_delete(request, budget_id):
    budget = _get_own_budget(request, budget_id)

    if request.method == "POST":
        budget.delete()
        messages.success(request, "Бюджет видалено.")
        return redirect("budgets")

    return render(
        request,
        "budget_confirm_delete.html",
        {"title": "Видалення бюджету", "budget": budget},
    )


# ---------- Звіти та сторінки ----------

@login_required
def reports(request):
    totals = Transaction.get_totals(request.user)
    total_spent = totals["expense"]

    by_category = list(Transaction.get_expenses_by_category(request.user))
    for row in by_category:
        share = row["total"] / total_spent * 100 if total_spent else 0
        row["percent"] = round(share, 1)
        row["bar_width"] = int(min(share, 100))

    context = {
        "title": "Звіти",
        "by_category": by_category,
        "total_income": totals["income"],
        "total_spent": total_spent,
        "balance": totals["balance"],
    }
    return render(request, "reports.html", context)


def about(request):
    return render(request, "about.html", {"title": "Про застосунок"})


# ---------- Користувачі ----------

def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Обліковий запис створено. Тепер увійдіть.")
            return redirect("login")
    else:
        form = RegisterForm()

    return render(
        request, "registration/register.html", {"title": "Реєстрація", "form": form}
    )


@login_required
def profile(request):
    context = {
        "title": "Профіль",
        "transactions_count": Transaction.objects.filter(user=request.user).count(),
        "budgets_count": Budget.objects.filter(user=request.user).count(),
    }
    return render(request, "profile.html", context)
