from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils.functional import cached_property

MIN_AMOUNT = Decimal("0.01")


class Category(models.Model):
    """Категорія транзакцій: їжа, транспорт, зарплата тощо."""

    name = models.CharField("Назва", max_length=50, unique=True)
    description = models.TextField("Опис", blank=True)
    icon = models.CharField(
        "Іконка", max_length=20, blank=True, help_text="Emoji або короткий символ"
    )
    created_at = models.DateTimeField("Створено", auto_now_add=True)

    class Meta:
        verbose_name = "Категорія"
        verbose_name_plural = "Категорії"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Transaction(models.Model):
    """Дохід або видаток користувача."""

    INCOME = "income"
    EXPENSE = "expense"
    TYPE_CHOICES = [
        (INCOME, "Дохід"),
        (EXPENSE, "Видаток"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="transactions",
        verbose_name="Власник",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        related_name="transactions",
        verbose_name="Категорія",
    )
    amount = models.DecimalField(
        "Сума",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(MIN_AMOUNT, "Сума має бути більшою за нуль")],
        help_text="Сума в гривнях",
    )
    transaction_type = models.CharField("Тип", max_length=10, choices=TYPE_CHOICES)
    date = models.DateField("Дата")
    description = models.TextField("Опис", blank=True)
    created_at = models.DateTimeField("Створено", auto_now_add=True)

    class Meta:
        verbose_name = "Транзакція"
        verbose_name_plural = "Транзакції"
        ordering = ["-date", "-id"]
        indexes = [
            models.Index(fields=["user", "-date"]),
            models.Index(fields=["transaction_type"]),
        ]

    def __str__(self):
        return (
            f"{self.user.username} - {self.amount} ₴ "
            f"({self.get_transaction_type_display()})"
        )

    @classmethod
    def _sum(cls, queryset, transaction_type):
        total = queryset.filter(transaction_type=transaction_type).aggregate(
            total=Sum("amount")
        )["total"]
        return total or Decimal("0")

    @classmethod
    def _stats(cls, queryset):
        income = cls._sum(queryset, cls.INCOME)
        expense = cls._sum(queryset, cls.EXPENSE)
        return {"income": income, "expense": expense, "balance": income - expense}

    @classmethod
    def get_totals(cls, user):
        """Доходи, видатки й баланс користувача за весь час."""
        return cls._stats(cls.objects.filter(user=user))

    @classmethod
    def get_monthly_stats(cls, user, month, year):
        """Доходи, видатки й баланс користувача за місяць."""
        return cls._stats(
            cls.objects.filter(user=user, date__month=month, date__year=year)
        )

    @classmethod
    def get_expenses_by_category(cls, user):
        """Видатки користувача по категоріях, від більших до менших."""
        return (
            cls.objects.filter(user=user, transaction_type=cls.EXPENSE)
            .values("category__name", "category__icon")
            .annotate(total=Sum("amount"))
            .order_by("-total")
        )


class Budget(models.Model):
    """Бюджет: ліміт видатків на місяць за категорією."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="budgets",
        verbose_name="Власник",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="budgets",
        verbose_name="Категорія",
    )
    month = models.PositiveSmallIntegerField(
        "Місяць",
        validators=[
            MinValueValidator(1, "Місяць від 1 до 12"),
            MaxValueValidator(12, "Місяць від 1 до 12"),
        ],
    )
    year = models.PositiveSmallIntegerField(
        "Рік",
        validators=[
            MinValueValidator(2000, "Рік має бути не менше 2000"),
            MaxValueValidator(2100, "Рік має бути не більше 2100"),
        ],
    )
    limit = models.DecimalField(
        "Ліміт",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(MIN_AMOUNT, "Ліміт має бути більшим за нуль")],
        help_text="Максимальна сума видатків на місяць",
    )
    created_at = models.DateTimeField("Створено", auto_now_add=True)

    class Meta:
        verbose_name = "Бюджет"
        verbose_name_plural = "Бюджети"
        ordering = ["-year", "-month"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "category", "month", "year"],
                name="unique_budget_per_user_category_month",
            )
        ]

    def __str__(self):
        return (
            f"{self.user.username} - {self.category} "
            f"({self.month}/{self.year}): {self.limit} ₴"
        )

    def get_spent(self):
        """Скільки вже витрачено цього місяця за цією категорією."""
        total = Transaction.objects.filter(
            user_id=self.user_id,
            category_id=self.category_id,
            transaction_type=Transaction.EXPENSE,
            date__month=self.month,
            date__year=self.year,
        ).aggregate(total=Sum("amount"))["total"]
        return total or Decimal("0")

    @cached_property
    def spent(self):
        return self.get_spent()

    @property
    def remaining(self):
        return self.limit - self.spent

    def get_remaining(self):
        """Скільки ще можна витратити."""
        return self.remaining

    def is_exceeded(self):
        """Чи перевищено ліміт."""
        return self.spent > self.limit

    @property
    def percentage(self):
        if not self.limit:
            return Decimal("0")
        return self.spent / self.limit * 100

    @property
    def bar_width(self):
        """Ширина прогрес-бара в відсотках (ціле число, не більше 100)."""
        return int(min(self.percentage, 100))

    @property
    def period(self):
        return f"{self.month:02d}.{self.year}"
