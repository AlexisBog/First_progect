from django.contrib import admin

from .models import Budget, Category, Transaction

admin.site.site_header = "Expense Tracker — адміністрування"
admin.site.site_title = "Expense Tracker"
admin.site.index_title = "Керування фінансовими даними"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "icon", "transaction_count"]
    search_fields = ["name"]
    list_filter = ["created_at"]
    ordering = ["name"]

    @admin.display(description="Кількість транзакцій")
    def transaction_count(self, obj):
        return obj.transactions.count()


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ["date", "user", "category", "amount", "transaction_type"]
    search_fields = ["user__username", "description", "category__name"]
    list_filter = ["transaction_type", "date", "category"]
    ordering = ["-date"]

    # Додаткові можливості
    date_hierarchy = "date"
    list_per_page = 20
    autocomplete_fields = ["user", "category"]
    readonly_fields = ["created_at"]
    fieldsets = (
        ("Основне", {"fields": ("user", "category", "transaction_type", "amount", "date")}),
        ("Додатково", {"fields": ("description", "created_at")}),
    )


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ["user", "category", "month", "year", "limit", "spent_display"]
    search_fields = ["user__username", "category__name"]
    list_filter = ["year", "month"]
    ordering = ["-year", "-month"]

    @admin.display(description="Витрачено")
    def spent_display(self, obj):
        return f"{obj.get_spent()} ₴"
