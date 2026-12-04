from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, Permission, User
from django.core.management.base import BaseCommand
from django.utils import timezone

from transactions.models import Budget, Category, Transaction

MODEL_NAMES = ["category", "transaction", "budget"]

CATEGORIES = [
    ("Зарплата", "💰", "Основний дохід"),
    ("Фріланс", "💻", "Додатковий дохід"),
    ("Їжа", "🍔", "Продукти та кафе"),
    ("Транспорт", "🚗", "Проїзд і пальне"),
    ("Розваги", "🎬", "Кіно, ігри, відпочинок"),
    ("Комунальні послуги", "💡", "Світло, вода, інтернет"),
]

# (днів тому, категорія, тип, сума, опис)
USER1_TRANSACTIONS = [
    (0, "Зарплата", "income", "30000", "Зарплата"),
    (1, "Їжа", "expense", "450", "Обід у кафе"),
    (2, "Транспорт", "expense", "150", "Проїзд"),
    (3, "Розваги", "expense", "300", "Кіно"),
    (4, "Фріланс", "income", "5000", "Невеликий проєкт"),
    (5, "Їжа", "expense", "1200", "Продукти на тиждень"),
    (6, "Комунальні послуги", "expense", "1800", "Комунальні платежі"),
    (7, "Транспорт", "expense", "600", "Пальне"),
    (8, "Їжа", "expense", "350", "Піца"),
    (9, "Розваги", "expense", "500", "Підписка та ігри"),
    (10, "Їжа", "expense", "280", "Кава й сніданки"),
    (12, "Фріланс", "income", "2500", "Консультація"),
]

USER2_TRANSACTIONS = [
    (0, "Зарплата", "income", "20000", "Зарплата"),
    (2, "Їжа", "expense", "700", "Продукти"),
    (3, "Транспорт", "expense", "200", "Таксі"),
    (5, "Розваги", "expense", "400", "Концерт"),
]


class Command(BaseCommand):
    help = "Створює демо-користувачів, групи з дозволами та тестові дані"

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="Demo12345!",
            help="Пароль для демо-користувачів (лише для локальної розробки)",
        )

    def handle(self, *args, **options):
        password = options["password"]

        managers, editors = self.create_groups()
        users = self.create_users(password, managers, editors)
        categories = self.create_categories()
        self.create_transactions(users["user1"], users["user2"], categories)
        self.create_budgets(users["user1"], categories)

        self.stdout.write(self.style.SUCCESS("\nГотово. Демо-користувачі:"))
        for username in ("admin", "manager", "editor", "user1", "user2"):
            self.stdout.write(f"  {username} / {password}")

    def get_permissions(self, actions):
        codenames = [f"{action}_{model}" for action in actions for model in MODEL_NAMES]
        return Permission.objects.filter(
            content_type__app_label="transactions", codename__in=codenames
        )

    def create_groups(self):
        managers, _ = Group.objects.get_or_create(name="Managers")
        editors, _ = Group.objects.get_or_create(name="Editors")

        managers.permissions.set(self.get_permissions(["view", "add", "change", "delete"]))
        editors.permissions.set(self.get_permissions(["view", "add", "change"]))

        if not managers.permissions.exists():
            self.stdout.write(
                self.style.WARNING("Дозволи не знайдено. Спочатку виконайте migrate.")
            )
        self.stdout.write("Групи Managers і Editors налаштовано")
        return managers, editors

    def get_or_create_user(self, username, password, is_staff=False, is_superuser=False):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": f"{username}@example.com",
                "is_staff": is_staff,
                "is_superuser": is_superuser,
            },
        )
        if created:
            user.set_password(password)
            user.save()
            self.stdout.write(f"Створено користувача {username}")
        else:
            self.stdout.write(f"Користувач {username} уже існує")
        return user

    def create_users(self, password, managers, editors):
        admin_user = self.get_or_create_user(
            "admin", password, is_staff=True, is_superuser=True
        )
        manager = self.get_or_create_user("manager", password, is_staff=True)
        editor = self.get_or_create_user("editor", password, is_staff=True)
        user1 = self.get_or_create_user("user1", password)
        user2 = self.get_or_create_user("user2", password)

        manager.groups.add(managers)
        editor.groups.add(editors)

        return {
            "admin": admin_user,
            "manager": manager,
            "editor": editor,
            "user1": user1,
            "user2": user2,
        }

    def create_categories(self):
        categories = {}
        for name, icon, description in CATEGORIES:
            category, _ = Category.objects.get_or_create(
                name=name, defaults={"icon": icon, "description": description}
            )
            categories[name] = category
        self.stdout.write(f"Категорій: {len(categories)}")
        return categories

    def create_transactions(self, user1, user2, categories):
        today = timezone.localdate()
        for user, rows in ((user1, USER1_TRANSACTIONS), (user2, USER2_TRANSACTIONS)):
            if Transaction.objects.filter(user=user).exists():
                self.stdout.write(f"У {user.username} уже є транзакції, пропускаю")
                continue
            for days_ago, category_name, tx_type, amount, description in rows:
                Transaction.objects.create(
                    user=user,
                    category=categories[category_name],
                    transaction_type=tx_type,
                    amount=Decimal(amount),
                    date=today - timedelta(days=days_ago),
                    description=description,
                )
            self.stdout.write(f"Додано {len(rows)} транзакцій для {user.username}")

    def create_budgets(self, user, categories):
        today = timezone.localdate()
        limits = {"Їжа": "5000", "Транспорт": "1500", "Розваги": "1000"}
        for category_name, limit in limits.items():
            Budget.objects.get_or_create(
                user=user,
                category=categories[category_name],
                month=today.month,
                year=today.year,
                defaults={"limit": Decimal(limit)},
            )
        self.stdout.write(f"Бюджетів для {user.username}: {len(limits)}")
