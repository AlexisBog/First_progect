from rest_framework import serializers

from .models import Budget, Category, Transaction


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "description", "icon", "created_at"]
        read_only_fields = ["id", "created_at"]


class TransactionSerializer(serializers.ModelSerializer):
    """Транзакція з вкладеною категорією.

    Для читання категорія повертається об'єктом (поле category),
    для запису передається її id (поле category_id).
    """

    user = serializers.PrimaryKeyRelatedField(read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source="category",
        write_only=True,
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Transaction
        fields = [
            "id",
            "user",
            "username",
            "category",
            "category_id",
            "amount",
            "transaction_type",
            "date",
            "description",
            "created_at",
        ]
        read_only_fields = ["id", "user", "username", "created_at"]


class BudgetSerializer(serializers.ModelSerializer):
    """Місячний бюджет користувача на категорію з обчисленими показниками витрат."""

    user = serializers.PrimaryKeyRelatedField(read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source="category", write_only=True
    )
    spent = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    remaining = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    is_exceeded = serializers.BooleanField(read_only=True)
    period = serializers.CharField(read_only=True)

    class Meta:
        model = Budget
        fields = [
            "id",
            "user",
            "username",
            "category",
            "category_id",
            "month",
            "year",
            "limit",
            "spent",
            "remaining",
            "is_exceeded",
            "period",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "username",
            "spent",
            "remaining",
            "is_exceeded",
            "period",
            "created_at",
        ]

    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        category = attrs.get("category") or getattr(self.instance, "category", None)
        month = attrs.get("month") or getattr(self.instance, "month", None)
        year = attrs.get("year") or getattr(self.instance, "year", None)

        if user and user.is_authenticated and category and month and year:
            qs = Budget.objects.filter(
                user=user, category=category, month=month, year=year
            )
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "Бюджет для цієї категорії на вказаний місяць уже існує."
                )
        return attrs


class StatisticsSerializer(serializers.Serializer):
    categories = serializers.IntegerField()
    transactions = serializers.IntegerField()
    budgets = serializers.IntegerField()
    income_total = serializers.DecimalField(max_digits=14, decimal_places=2)
    expense_total = serializers.DecimalField(max_digits=14, decimal_places=2)
    balance = serializers.DecimalField(max_digits=14, decimal_places=2)


class MonthlyReportCategorySerializer(serializers.Serializer):
    category = serializers.CharField(allow_null=True)
    icon = serializers.CharField(allow_null=True)
    total = serializers.DecimalField(max_digits=14, decimal_places=2)


class MonthlyReportSerializer(serializers.Serializer):
    month = serializers.IntegerField()
    year = serializers.IntegerField()
    income = serializers.DecimalField(max_digits=14, decimal_places=2)
    expense = serializers.DecimalField(max_digits=14, decimal_places=2)
    balance = serializers.DecimalField(max_digits=14, decimal_places=2)
    by_category = MonthlyReportCategorySerializer(many=True)
