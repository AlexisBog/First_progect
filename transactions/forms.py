from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Budget, Transaction


class TransactionForm(forms.ModelForm):
    """Форма створення й редагування транзакції."""

    class Meta:
        model = Transaction
        fields = ["category", "transaction_type", "amount", "date", "description"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 3}),
        }


class BudgetForm(forms.ModelForm):
    """Форма створення й редагування бюджету."""

    class Meta:
        model = Budget
        fields = ["category", "month", "year", "limit"]

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean(self):
        cleaned_data = super().clean()
        category = cleaned_data.get("category")
        month = cleaned_data.get("month")
        year = cleaned_data.get("year")

        if self.user and category and month and year:
            duplicate = (
                Budget.objects.filter(
                    user=self.user, category=category, month=month, year=year
                )
                .exclude(pk=self.instance.pk)
                .exists()
            )
            if duplicate:
                raise forms.ValidationError(
                    "Бюджет для цієї категорії на вказаний місяць уже існує"
                )
        return cleaned_data


class RegisterForm(UserCreationForm):
    """Реєстрація: логін, email (необов'язково), пароль і підтвердження."""

    email = forms.EmailField(required=False, label="Email")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")
