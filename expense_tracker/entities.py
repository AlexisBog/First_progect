from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum


class TransactionType(Enum):
    INCOME = "income"
    EXPENSE = "expense"


@dataclass
class User:
    username: str
    email: str
    currency: str = "UAH"
    id: int | None = None

    def display(self) -> str:
        return f"{self.username} <{self.email}> ({self.currency})"


@dataclass
class Transaction:
    amount: float
    transaction_type: TransactionType
    category: str
    date: date = field(default_factory=date.today)
    description: str = ""
    id: int | None = None

    def is_expense(self) -> bool:
        return self.transaction_type == TransactionType.EXPENSE

    def formatted(self) -> str:
        sign = "-" if self.is_expense() else "+"
        return f"{sign} {self.amount:.2f} UAH [{self.category}] {self.date}"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "amount": self.amount,
            "transaction_type": self.transaction_type.value,
            "category": self.category,
            "date": self.date.isoformat(),
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Transaction:
        return cls(
            id=data.get("id"),
            amount=float(data["amount"]),
            transaction_type=TransactionType(data["transaction_type"]),
            category=data["category"],
            date=date.fromisoformat(data["date"]) if data.get("date") else date.today(),
            description=data.get("description") or "",
        )


@dataclass
class Budget:
    category: str
    monthly_limit: float
    spent: float = 0.0
    id: int | None = None

    def remaining(self) -> float:
        return self.monthly_limit - self.spent

    def is_exceeded(self) -> bool:
        return self.spent > self.monthly_limit

    def utilization_pct(self) -> float:
        if self.monthly_limit == 0:
            return 0.0
        return (self.spent / self.monthly_limit) * 100

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "category": self.category,
            "monthly_limit": self.monthly_limit,
            "spent": self.spent,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Budget:
        return cls(
            id=data.get("id"),
            category=data["category"],
            monthly_limit=float(data["monthly_limit"]),
            spent=float(data.get("spent", 0.0)),
        )
