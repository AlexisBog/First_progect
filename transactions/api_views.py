import csv
from decimal import Decimal

from django.db.models import Sum
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Budget, Category, Transaction
from .permissions import IsOwner, IsStaffOrReadOnly
from .serializers import (
    BudgetSerializer,
    CategorySerializer,
    MonthlyReportSerializer,
    StatisticsSerializer,
    TransactionSerializer,
)


CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def csv_safe(value):
    """Захист від CSV/formula injection: екранує значення, що починаються з =, +, -, @."""
    value = "" if value is None else str(value)
    if value.startswith(CSV_FORMULA_PREFIXES):
        return "'" + value
    return value


class OptionalPageNumberPagination(PageNumberPagination):
    """Пагінація активується, коли в запиті передано ?page= або ?page_size=."""

    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100

    def paginate_queryset(self, queryset, request, view=None):
        if (
            "page" not in request.query_params
            and self.page_size_query_param not in request.query_params
        ):
            return None
        return super().paginate_queryset(queryset, request, view=view)


class CategoryViewSet(viewsets.ModelViewSet):
    """CRUD API для категорій транзакцій."""

    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated, IsStaffOrReadOnly]
    pagination_class = OptionalPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at", "id"]
    ordering = ["name"]

    @extend_schema(
        summary="Транзакції користувача у вказаній категорії",
        responses=TransactionSerializer(many=True),
    )
    @action(detail=True, methods=["get"], url_path="transactions")
    def transactions(self, request, pk=None):
        """Вкладений endpoint: повертає транзакції поточного користувача в категорії."""
        category = self.get_object()
        qs = Transaction.objects.filter(
            user=request.user, category=category
        ).select_related("category", "user")
        serializer = TransactionSerializer(qs, many=True)
        return Response(serializer.data)


class TransactionViewSet(viewsets.ModelViewSet):
    """CRUD API для доходів та видатків поточного користувача."""

    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated, IsOwner]
    pagination_class = OptionalPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["transaction_type", "category", "date"]
    search_fields = ["description", "category__name"]
    ordering_fields = ["date", "amount", "created_at", "id"]
    ordering = ["-date", "-id"]

    def get_queryset(self):
        qs = Transaction.objects.filter(user=self.request.user).select_related(
            "category", "user"
        )

        tx_type = self.request.query_params.get("type")
        if tx_type in (Transaction.INCOME, Transaction.EXPENSE):
            qs = qs.filter(transaction_type=tx_type)

        date_from = parse_date(self.request.query_params.get("date_from", ""))
        date_to = parse_date(self.request.query_params.get("date_to", ""))
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)

        month = self.request.query_params.get("month")
        year = self.request.query_params.get("year")
        if month and month.isdigit():
            qs = qs.filter(date__month=int(month))
        if year and year.isdigit():
            qs = qs.filter(date__year=int(year))

        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @extend_schema(
        summary="Місячний фінансовий звіт",
        parameters=[
            OpenApiParameter(name="month", type=int, required=False),
            OpenApiParameter(name="year", type=int, required=False),
        ],
        responses={200: MonthlyReportSerializer},
    )
    @action(detail=False, methods=["get"], url_path="monthly-report")
    def monthly_report(self, request):
        """Повертає доходи, видатки, баланс та розбивку за категоріями за місяць."""
        today = timezone.localdate()
        try:
            month = int(request.query_params.get("month", today.month))
            year = int(request.query_params.get("year", today.year))
        except ValueError:
            return Response(
                {"detail": "Параметри month і year мають бути цілими числами."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not (1 <= month <= 12) or not (2000 <= year <= 2100):
            return Response(
                {"detail": "Некоректний місяць (1-12) або рік (2000-2100)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        stats = Transaction.get_monthly_stats(request.user, month, year)
        by_category_qs = (
            Transaction.objects.filter(
                user=request.user,
                transaction_type=Transaction.EXPENSE,
                date__month=month,
                date__year=year,
            )
            .values("category__name", "category__icon")
            .annotate(total=Sum("amount"))
            .order_by("-total")
        )
        by_category = [
            {
                "category": row["category__name"] or "Без категорії",
                "icon": row["category__icon"] or "",
                "total": row["total"] or Decimal("0.00"),
            }
            for row in by_category_qs
        ]
        payload = {
            "month": month,
            "year": year,
            "income": stats["income"],
            "expense": stats["expense"],
            "balance": stats["balance"],
            "by_category": by_category,
        }
        return Response(MonthlyReportSerializer(payload).data)

    @extend_schema(summary="Експорт транзакцій у CSV")
    @action(detail=False, methods=["get"], url_path="export-csv")
    def export_csv(self, request):
        """Експортує відфільтровані транзакції поточного користувача у CSV."""
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="transactions.csv"'
        response.write("\ufeff")

        writer = csv.writer(response)
        writer.writerow(["ID", "Date", "Type", "Category", "Amount", "Description"])
        for tx in self.filter_queryset(self.get_queryset()):
            writer.writerow(
                [
                    tx.id,
                    tx.date.isoformat(),
                    tx.transaction_type,
                    csv_safe(tx.category.name if tx.category else ""),
                    str(tx.amount),
                    csv_safe(tx.description),
                ]
            )
        return response


class BudgetViewSet(viewsets.ModelViewSet):
    """CRUD API для місячних бюджетів поточного користувача."""

    queryset = Budget.objects.all()
    serializer_class = BudgetSerializer
    permission_classes = [IsAuthenticated, IsOwner]
    pagination_class = OptionalPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["month", "year", "category"]
    search_fields = ["category__name"]
    ordering_fields = ["year", "month", "limit", "id"]
    ordering = ["-year", "-month"]

    def get_queryset(self):
        return Budget.objects.filter(user=self.request.user).select_related(
            "category", "user"
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @extend_schema(
        summary="Перевищені бюджети",
        responses=BudgetSerializer(many=True),
    )
    @action(detail=False, methods=["get"], url_path="exceeded")
    def exceeded(self, request):
        """Повертає лише бюджети поточного користувача, де витрати перевищили ліміт."""
        exceeded_budgets = [
            budget for budget in self.get_queryset() if budget.is_exceeded()
        ]
        serializer = self.get_serializer(exceeded_budgets, many=True)
        return Response(serializer.data)


class StatisticsAPIView(APIView):
    """Загальна статистика поточного користувача у форматі JSON."""

    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Статистика", responses=StatisticsSerializer)
    def get(self, request):
        totals = Transaction.get_totals(request.user)
        data = {
            "categories": Category.objects.count(),
            "transactions": Transaction.objects.filter(user=request.user).count(),
            "budgets": Budget.objects.filter(user=request.user).count(),
            "income_total": totals["income"],
            "expense_total": totals["expense"],
            "balance": totals["balance"],
        }
        return Response(StatisticsSerializer(data).data)
